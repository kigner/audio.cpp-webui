"""Exercise real pack manifests with temporary model roots and no downloads."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import model_manager_webui as manager
from workbench_models import deletion_plan
from workbench_metadata import MODEL_INFO

try:
    from webui import webui as app
except ImportError:
    import webui as app


class TinyASRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        records = manager.flatten_packages(manager.load_specs(manager.DEFAULT_SPECS_DIR))
        cls.packages = {p.id: p for p in records if p.family == "tinyasr"}

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.models = [m for m in app.CATALOG["models"] if m["family"] in {"tinyasr", "zonos3_small"}]
        for mock in (patch.object(app, "MODEL_SEARCH_ROOTS", (str(self.root),)),
                     patch.object(app, "CATALOG", {"models": self.models})):
            mock.start()
            self.addCleanup(mock.stop)

    def install(self, ident, data=b"model", overwrite=False):
        args = SimpleNamespace(models_root=self.root, overwrite=overwrite, check=False, dry_run=False)
        with patch.object(manager, "download_file", lambda package, remote, path: path.write_bytes(data)):
            manager.install_package(self.packages[ident], args)

    def test_catalog_matches_the_twelve_published_packs(self):
        packs = [m for m in self.models if m["family"] == "tinyasr"]
        self.assertEqual(len(packs), 12)
        self.assertEqual(len({lang for m in packs for lang in m["languages"]}), 23)
        for m in packs:
            package = self.packages[m["download_id"]]
            self.assertEqual([Path(v).name for v in package.files], [Path(m["path"]).name])
            self.assertEqual(m["backend"], "cpu")
            self.assertEqual(set(m["profile"]["lang_map"]), set(m["languages"]))
            info = MODEL_INFO["models"][m["id"]]
            self.assertEqual(info["package_ids"], [package.id])
            self.assertEqual(info["sources"][0]["revision"], package.download["revision"])
            self.assertEqual(info["original_sources"], ["https://huggingface.co/TelegramMessenger/TinyASR"])
            self.assertGreater(info["size_bytes"], 0)
        self.assertEqual(MODEL_INFO["models"]["tinyasr-zh"]["size_bytes"], 54968032)

    def test_two_packs_install_replace_load_and_delete_independently(self):
        self.install("tinyasr_zh_q4_0")
        self.assertFalse(app.catalog_by_id("tinyasr-en-ru-uk")["installed"])
        self.install("tinyasr_en_ru_uk_q4_0", b"en")
        with self.assertRaises(manager.ManagerError):
            self.install("tinyasr_zh_q4_0")
        self.install("tinyasr_zh_q4_0", b"zh", overwrite=True)
        for identifier, content in (("tinyasr-zh", b"zh"), ("tinyasr-en-ru-uk", b"en")):
            entry = app.catalog_by_id(identifier)
            self.assertTrue(entry["installed"])
            self.assertEqual(Path(app._server_model_path(entry)).read_bytes(), content)
            plan = deletion_plan(app, entry)
            self.assertEqual(plan["files"], 1)
            self.assertEqual([m["id"] for m in plan["affected"]], [identifier])
            self.assertEqual(Path(plan["path"]), Path(entry["abs_path"]))

    def test_sibling_pack_has_independent_resume_data_and_lock(self):
        zh, en = self.packages["tinyasr_zh_q4_0"], self.packages["tinyasr_en_ru_uk_q4_0"]
        staging, lock = manager.package_staging_paths(zh, self.root)
        staging.mkdir(parents=True)
        (staging / "partial.gguf").write_bytes(b"partial")
        with manager.package_install_lock(lock, zh.id), patch.object(app, "MODELS_ROOT", str(self.root)):
            self.install(en.id)
            self.assertEqual(app._staged_bytes(app.catalog_by_id("tinyasr-zh")), 7)
            self.assertIsNone(app._staged_bytes(app.catalog_by_id("tinyasr-en-ru-uk")))
        self.assertEqual((staging / "partial.gguf").read_bytes(), b"partial")

    def test_multilingual_pack_requires_matching_explicit_language(self):
        zh = app.catalog_by_id("tinyasr-zh")
        multi = app.catalog_by_id("tinyasr-en-ru-uk")
        self.assertEqual(app.tinyasr_language(zh, "auto", {}), "zh")
        self.assertEqual(app.tinyasr_language(multi, "en-US", {}), "en")
        self.assertEqual(app.tinyasr_language(multi, "", {"language": "uk"}), "uk")
        for entry, lang, opts in [(multi, "", {}), (multi, "auto", {}), (multi, "zh", {}),
                                  (zh, "en", {}), (multi, "ru", {"language": "en"})]:
            with self.subTest(lang=lang, options=opts), self.assertRaises(app.gr.Error):
                app.tinyasr_language(entry, lang, opts)

    def test_incomplete_zonos_backbone_does_not_count_as_a_full_install(self):
        model = self.root / "ZONOS3-Small-GGUF"
        model.mkdir()
        backbone = model / "backbone-q8_0.gguf"
        backbone.write_bytes(b"weights")
        entry = app.catalog_by_id("zonos3-small")
        self.assertFalse(entry["installed"])
        self.assertTrue(entry["incomplete"])
        for name in ("refcomp.gguf", "wave-encoder.gguf", "zac.gguf"):
            (model / name).write_bytes(b"companion")
        for ident in ("zonos3-small", "zonos3-small-clone", "zonos3-small-asr"):
            entry = app.catalog_by_id(ident)
            self.assertTrue(entry["installed"])
            self.assertEqual(Path(app._server_model_path(entry)), backbone)
