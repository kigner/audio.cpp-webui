#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass, replace
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request

try:
    from .download_routes import (bind_resume_identity, clear_resume_identity,
                                  route_failed, route_label, save_resume_identity, urlopen)
except ImportError:
    from download_routes import (bind_resume_identity, clear_resume_identity,
                                 route_failed, route_label, save_resume_identity, urlopen)


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SPECS_DIR = REPO_ROOT / "model_specs"
DOWNLOAD_ATTEMPTS = 32
DOWNLOAD_CHUNK_SIZE = 1024 * 1024
DOWNLOAD_RETRY_DELAY_SECONDS = 1
STAGING_ROOT_NAME = ".engine_model_staging"
STAGING_STATE_NAME = ".package.json"


class ManagerError(RuntimeError):
    pass


class DownloadInterrupted(ManagerError):
    def __init__(self, action):
        self.action = action
        super().__init__(f"download {action} requested; partial files preserved")


_control_file: Path | None = None


def download_event(phase: str, **values):
    print("AUDIOCPP_DOWNLOAD_EVENT " + json.dumps({"phase": phase, **values}), flush=True)


def check_download_control():
    if _control_file is None:
        return
    try:
        value = json.loads(_control_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    action = value.get("action") if isinstance(value, dict) else None
    if action in ("pause", "cancel"):
        raise DownloadInterrupted(action)


@contextmanager
def install_control(path):
    global _control_file
    previous = _control_file
    _control_file = Path(path) if path else None
    try:
        check_download_control()
        yield
    finally:
        _control_file = previous


@dataclass(frozen=True)
class PackageRecord:
    family: str
    id: str
    display_name: str
    target_directory: str
    format: str
    precision: str
    files: tuple[str, ...]
    strip_prefix: str
    download: dict[str, Any]
    default: bool


def huggingface_token() -> str | None:
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    if token:
        return token.strip()
    token_path = Path.home() / ".cache" / "huggingface" / "token"
    if token_path.is_file():
        cached = token_path.read_text(encoding="utf-8").strip()
        if cached:
            return cached
    return None


def http_headers() -> dict[str, str]:
    headers = {"User-Agent": "audio.cpp model_manager_webui.py"}
    token = huggingface_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def quote_repo_path(value: str) -> str:
    return "/".join(quote(part, safe="") for part in value.split("/"))


def validate_relative_path(value: str, label: str) -> Path:
    path = Path(value)
    if path.is_absolute() or any(part == ".." for part in path.parts):
        raise ManagerError(f"{label} must be a safe relative path: {value}")
    if not value or value == ".":
        raise ManagerError(f"{label} must not be empty")
    return path


def stripped_path(remote_path: str, strip_prefix: str) -> Path:
    result = remote_path
    if strip_prefix:
        prefix = strip_prefix.rstrip("/")
        if result == prefix:
            raise ManagerError(f"strip_prefix removes the whole file path: {remote_path}")
        if not result.startswith(prefix + "/"):
            raise ManagerError(f"file path does not start with strip_prefix '{strip_prefix}': {remote_path}")
        result = result[len(prefix) + 1 :]
    return validate_relative_path(result, "local file path")


def independent_gguf(family, files):
    """Return a pack's file name if its variants share one install directory."""
    if family not in {"tinyasr", "beat_this", "dbs"} or len(files) != 1:
        return None
    name = Path(files[0])
    return name.name if name.suffix.lower() == ".gguf" else None


def package_staging_paths(package: PackageRecord, models_root: Path) -> tuple[Path, Path]:
    """Stable staging and lock paths for the package's final install target."""
    target_dir = validate_relative_path(package.target_directory, "target_directory")
    # Track progress, resumable bytes and locks per independent variant.
    name = independent_gguf(package.family, package.files)
    if name:
        target_dir /= name
    staging_root = models_root / STAGING_ROOT_NAME
    staging = staging_root / target_dir
    lock = staging_root / ".locks" / target_dir.parent / f"{target_dir.name}.lock"
    return staging, lock


def _package_resume_state(package: PackageRecord) -> dict[str, Any]:
    return {
        "schema": 1,
        "package_id": package.id,
        "target_directory": package.target_directory,
        "strip_prefix": package.strip_prefix,
        "files": list(package.files),
        "download": package.download,
    }


def _read_resume_state(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        with path.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_resume_state(staging: Path, package: PackageRecord) -> None:
    path = staging / STAGING_STATE_NAME
    temporary = staging / f"{STAGING_STATE_NAME}.tmp"
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(_package_resume_state(package), handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    temporary.replace(path)


def _planned_bytes(path: Path, package: PackageRecord) -> int:
    total = 0
    for remote in package.files:
        output = path / stripped_path(remote, package.strip_prefix)
        try:
            if output.is_file():
                total += output.stat().st_size
        except OSError:
            pass
    return total


def _legacy_staging_candidates(models_root: Path, package: PackageRecord) -> list[Path]:
    """Find staging directories created by the pre-v0.6 random-name workflow."""
    if independent_gguf(package.family, package.files) or not models_root.is_dir():
        return []
    safe_target = package.target_directory.replace("/", "_").replace("\\", "_")
    prefix = f".{safe_target}."
    return [path for path in models_root.iterdir()
            if path.is_dir() and path.name.startswith(prefix)]


def _archive_incompatible_staging(staging: Path) -> Path:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for index in range(1000):
        suffix = "" if index == 0 else f"-{index}"
        archived = staging.with_name(f"{staging.name}.stale-{stamp}-{os.getpid()}{suffix}")
        if not archived.exists():
            staging.rename(archived)
            return archived
    raise ManagerError(f"could not preserve incompatible staging directory: {staging}")


def prepare_staging(package: PackageRecord, models_root: Path) -> Path:
    """Reuse a stable partial download, adopting the largest legacy partial once."""
    staging, _lock = package_staging_paths(package, models_root)
    desired_state = _package_resume_state(package)
    if staging.exists() and not staging.is_dir():
        raise ManagerError(f"staging path is not a directory: {staging}")
    if staging.is_dir():
        current_state = _read_resume_state(staging / STAGING_STATE_NAME)
        if current_state is not None and current_state != desired_state:
            archived = _archive_incompatible_staging(staging)
            print(f"preserved incompatible staging at {archived}", flush=True)

    if not staging.exists():
        candidates = _legacy_staging_candidates(models_root, package)
        if candidates:
            legacy = max(candidates, key=lambda path: (_planned_bytes(path, package), path.stat().st_mtime_ns))
            if _planned_bytes(legacy, package) > 0:
                staging.parent.mkdir(parents=True, exist_ok=True)
                legacy.rename(staging)
                print(f"adopted legacy partial download {legacy} -> {staging}", flush=True)

    staging.mkdir(parents=True, exist_ok=True)
    _write_resume_state(staging, package)
    resumed = _planned_bytes(staging, package)
    if resumed:
        print(f"resuming {package.id} from {resumed} bytes in {staging}", flush=True)
    return staging


@contextmanager
def package_install_lock(lock_path: Path, package_id: str):
    """Non-blocking inter-process lock that the OS releases after a crash."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+b")
    locked = False
    try:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            locked = True
        except OSError as error:
            raise ManagerError(f"{package_id} is already being installed by another process") from error
        yield
    finally:
        if locked:
            try:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        handle.close()


def load_specs(specs_dir: Path) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    for path in sorted(specs_dir.glob("*.json")):
        with path.open("r", encoding="utf-8") as handle:
            spec = json.load(handle)
        spec["_spec_path"] = str(path)
        specs.append(spec)
    return specs


def merged_download(spec: dict[str, Any], package: dict[str, Any]) -> dict[str, Any]:
    defaults = spec.get("package_defaults", {}).get("download", {})
    download = dict(defaults)
    download.update(package.get("download", {}))
    return download


def flatten_packages(specs: list[dict[str, Any]]) -> list[PackageRecord]:
    records: list[PackageRecord] = []
    for spec in specs:
        family = spec["family"]
        for package in spec.get("packages", []):
            records.append(
                PackageRecord(
                    family=family,
                    id=package["id"],
                    display_name=package["display_name"],
                    target_directory=package["target_directory"],
                    format=package["format"],
                    precision=package["precision"],
                    files=tuple(package["files"]),
                    strip_prefix=package.get("strip_prefix", ""),
                    download=merged_download(spec, package),
                    default=bool(package.get("default", False)),
                )
            )
    return records


def select_package(records: list[PackageRecord], args: argparse.Namespace) -> PackageRecord:
    exact = [record for record in records if record.id == args.package]
    if exact:
        if args.format or args.precision:
            raise ManagerError("format/precision filters are only used when selecting by family")
        return exact[0]

    family = [record for record in records if record.family == args.package]
    if not family:
        raise ManagerError(f"unknown package or family: {args.package}")
    candidates = family
    if args.format:
        candidates = [record for record in candidates if record.format == args.format]
    if args.precision:
        candidates = [record for record in candidates if record.precision == args.precision]
    if not candidates:
        raise ManagerError(f"no package for family '{args.package}' matches the requested filters")
    default_candidates = [record for record in candidates if record.default]
    if len(default_candidates) == 1:
        return default_candidates[0]
    if len(candidates) == 1:
        return candidates[0]
    ids = ", ".join(record.id for record in candidates)
    raise ManagerError(f"ambiguous family '{args.package}', choose one package id: {ids}")


def hf_url(repo: str, revision: str, remote_path: str) -> str:
    return f"https://huggingface.co/{repo}/resolve/{quote(revision, safe='')}/{quote_repo_path(remote_path)}"


def check_remote_file(package: PackageRecord, remote_path: str) -> int | None:
    repo = package.download["repo"]
    revision = package.download.get("revision", "main")
    request = Request(hf_url(repo, revision, remote_path), headers=http_headers(), method="HEAD")
    try:
        with urlopen(request, timeout=60) as response:
            size = response.headers.get("Content-Length")
            return int(size) if size else None
    except HTTPError as error:
        if package.download.get("gated") is True and error.code in (401, 403):
            return None
        raise ManagerError(f"remote file is not accessible: {repo}/{remote_path} ({error.code})") from error


def download_file(package: PackageRecord, remote_path: str, output_path: Path) -> None:
    repo = package.download["repo"]
    revision = package.download.get("revision", "main")
    url = hf_url(repo, revision, remote_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    expected_total: int | None = None
    last_error = "download ended before the advertised size"

    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        check_download_control()
        offset = output_path.stat().st_size if output_path.is_file() else 0
        headers = http_headers()
        if offset:
            headers["Range"] = f"bytes={offset}-"
        request = Request(url, headers=headers)
        bind_resume_identity(request, output_path)
        try:
            with urlopen(request, timeout=30) as response:
                status = getattr(response, "status", None) or response.getcode()
                content_length = response.headers.get("Content-Length")
                content_range = response.headers.get("Content-Range", "")
                append = offset > 0 and status == 206

                if status == 206:
                    match = re.fullmatch(r"bytes\s+(\d+)-(\d+)/(\d+|\*)", content_range.strip())
                    expected_start = offset if append else 0
                    if not match or int(match.group(1)) != expected_start:
                        raise ManagerError(
                            f"invalid resume response for {output_path}: {content_range or 'missing Content-Range'}"
                        )
                    if match.group(3) != "*":
                        expected_total = int(match.group(3))
                    elif content_length:
                        expected_total = offset + int(content_length)
                else:
                    # A proxy/CDN may ignore Range and return 200. Restart this attempt
                    # instead of appending a second full copy to the partial file.
                    offset = 0
                    expected_total = int(content_length) if content_length else None

                with output_path.open("ab" if append else "wb") as handle:
                    save_resume_identity(response, output_path)
                    downloaded = offset
                    last_progress = time.monotonic()
                    download_event("downloading", file=remote_path, bytes=downloaded,
                                   total=expected_total, route=route_label(url))
                    read = getattr(response, "read1", response.read)
                    while True:
                        check_download_control()
                        chunk = read(DOWNLOAD_CHUNK_SIZE)
                        if not chunk:
                            break
                        handle.write(chunk)
                        downloaded += len(chunk)
                        if time.monotonic() - last_progress >= 1:
                            download_event("downloading", file=remote_path, bytes=downloaded,
                                           total=expected_total, route=route_label(url))
                            last_progress = time.monotonic()

            total = output_path.stat().st_size
            download_event("verifying", file=remote_path, bytes=total,
                           total=expected_total, route=route_label(url))
            if expected_total is None or total == expected_total:
                return
            if total > expected_total:
                output_path.unlink(missing_ok=True)
            last_error = f"downloaded size mismatch: {total} != {expected_total}"
            route_failed(url)
        except HTTPError as error:
            if package.download.get("gated") is True and error.code in (401, 403):
                raise ManagerError(
                    f"{repo}/{remote_path} requires accepted Hugging Face access and a valid HF token"
                ) from error
            if error.code == 416 and output_path.is_file():
                match = re.fullmatch(r"bytes\s+\*/(\d+)", error.headers.get("Content-Range", "").strip())
                if match and output_path.stat().st_size == int(match.group(1)):
                    return
                output_path.unlink(missing_ok=True)
                last_error = "server rejected the resume range; restarting"
            elif error.code not in (408, 429, 500, 502, 503, 504):
                raise ManagerError(f"failed to download {repo}/{remote_path}: HTTP {error.code}") from error
            else:
                last_error = f"HTTP {error.code}"
                route_failed(url)
        except ManagerError:
            raise
        except (URLError, TimeoutError, HTTPException, OSError) as error:
            last_error = str(error) or error.__class__.__name__
            route_failed(url)

        if attempt < DOWNLOAD_ATTEMPTS:
            resume = output_path.stat().st_size if output_path.is_file() else 0
            expected = f"/{expected_total}" if expected_total is not None else ""
            print(
                f"retry {attempt}/{DOWNLOAD_ATTEMPTS - 1} resume={resume}{expected} reason={last_error}",
                flush=True,
            )
            if DOWNLOAD_RETRY_DELAY_SECONDS:
                time.sleep(DOWNLOAD_RETRY_DELAY_SECONDS)

    total = output_path.stat().st_size if output_path.is_file() else 0
    expected = f" != {expected_total}" if expected_total is not None else ""
    raise ManagerError(
        f"download failed after {DOWNLOAD_ATTEMPTS} attempts for {output_path}: "
        f"{total}{expected} ({last_error})"
    )


def ensure_hf_package(package: PackageRecord) -> None:
    kind = package.download.get("kind")
    if kind != "huggingface_snapshot":
        raise ManagerError(
            f"{package.id} uses download kind '{kind}'. model_manager_webui only installs huggingface_snapshot packages; "
            "legacy composite and converter installs are not supported by this WebUI manager."
        )
    if not package.download.get("repo"):
        raise ManagerError(f"{package.id} has no Hugging Face repo")


def combine_packages(package: PackageRecord, records: list[PackageRecord],
                     additional_ids: list[str]) -> PackageRecord:
    """Install same-directory components in one resumable staging transaction.

    Calling install_package twice with --overwrite would remove the first
    component. Refuse unrelated layouts instead of changing that legacy policy.
    """
    by_id = {record.id: record for record in records}
    files = list(package.files)
    for package_id in additional_ids:
        extra = by_id.get(package_id)
        if extra is None:
            raise ManagerError(f"unknown component package: {package_id}")
        if (extra.family, extra.target_directory, extra.strip_prefix, extra.download) != (
                package.family, package.target_directory, package.strip_prefix, package.download):
            raise ManagerError(f"component package has an incompatible install layout: {package_id}")
        files.extend(extra.files)
    return replace(package, files=tuple(dict.fromkeys(files)))


def install_package(package: PackageRecord, args: argparse.Namespace) -> None:
    ensure_hf_package(package)
    target_dir = validate_relative_path(package.target_directory, "target_directory")
    models_root = Path(args.models_root)
    final_dir = models_root / target_dir
    plan = [(remote, final_dir / stripped_path(remote, package.strip_prefix)) for remote in package.files]

    # Independent GGUF packs can share a directory (e.g. TinyASR languages).
    # Commit just the selected file on the same volume, preserving siblings.
    single_gguf = (len(plan) == 1 and plan[0][1].suffix.lower() == ".gguf"
                   and plan[0][1].parent == final_dir)
    print(f"selected {package.id} ({package.family})")
    print(f"repo {package.download['repo']}@{package.download.get('revision', 'main')}")
    print(f"target {final_dir}")
    for remote, output in plan:
        if args.check:
            size = check_remote_file(package, remote)
            if size is None and package.download.get("gated") is True:
                suffix = " gated_access_required"
            else:
                suffix = f" size={size}" if size is not None else ""
            print(f"check {remote}{suffix}")
        else:
            print(f"file remote={remote} local={output.relative_to(models_root)}")

    if args.dry_run or args.check:
        return
    models_root.mkdir(parents=True, exist_ok=True)
    _staging, lock_path = package_staging_paths(package, models_root)
    with package_install_lock(lock_path, package.id), install_control(getattr(args, "control_file", None)):
        # A sibling may be present on the first install without --overwrite.
        shared = single_gguf and independent_gguf(package.family, package.files)
        target = plan[0][1] if shared else final_dir
        if target.exists() and not args.overwrite:
            raise ManagerError(f"target already exists: {target} (use --overwrite)")
        staging = prepare_staging(package, models_root)
        try:
            for remote, output in plan:
                check_download_control()
                download_file(package, remote, staging / output.relative_to(final_dir))
            check_download_control()
            download_event("installing", package=package.id)
            for _remote, output in plan:
                clear_resume_identity(staging / output.relative_to(final_dir))
            (staging / STAGING_STATE_NAME).unlink(missing_ok=True)
            if single_gguf:
                output = plan[0][1]
                final_dir.mkdir(parents=True, exist_ok=True)
                if (final_dir.is_symlink()
                        or getattr(final_dir.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                        or not final_dir.resolve().is_relative_to(models_root.resolve())
                        or final_dir.resolve() == models_root.resolve()):
                    raise ManagerError("refusing to install through a redirected model directory")
                (staging / output.name).replace(output)
                # The directory might also contain resumable metadata from an older version.
                try:
                    staging.rmdir()
                except OSError:
                    pass
            else:
                if final_dir.exists():
                    shutil.rmtree(final_dir)
                final_dir.parent.mkdir(parents=True, exist_ok=True)
                staging.rename(final_dir)
        except Exception:
            print(f"partial download kept at {staging}", file=sys.stderr, flush=True)
            raise
    print(f"installed {package.id} -> {final_dir}")
    download_event("complete", package=package.id)


def command_list(records: list[PackageRecord], args: argparse.Namespace) -> None:
    rows = [
        {
            "family": record.family,
            "id": record.id,
            "display_name": record.display_name,
            "format": record.format,
            "precision": record.precision,
            "default": record.default,
            "target_directory": record.target_directory,
            "repo": record.download.get("repo", ""),
        }
        for record in records
    ]
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return
    for row in rows:
        default = " default" if row["default"] else ""
        print(f"{row['id']:<44} {row['family']:<24} {row['format']:<11} {row['precision']:<8}{default}")


def command_info(records: list[PackageRecord], args: argparse.Namespace) -> None:
    package = select_package(records, args)
    row = {
        "family": package.family,
        "id": package.id,
        "display_name": package.display_name,
        "format": package.format,
        "precision": package.precision,
        "default": package.default,
        "target_directory": package.target_directory,
        "files": list(package.files),
        "strip_prefix": package.strip_prefix,
        "download": package.download,
    }
    if args.json:
        print(json.dumps(row, indent=2, ensure_ascii=False))
        return
    print(f"id: {package.id}")
    print(f"family: {package.family}")
    print(f"name: {package.display_name}")
    print(f"format: {package.format}")
    print(f"precision: {package.precision}")
    print(f"target: {package.target_directory}")
    print(f"download: {package.download.get('kind')} {package.download.get('repo', '')}")
    for remote in package.files:
        print(f"file: {remote}")


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Install audio.cpp model packages from model_specs/*.json.")
    parser.add_argument("--specs-dir", default=str(DEFAULT_SPECS_DIR), help="directory containing model spec JSON files")
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list", help="list installable packages")
    list_parser.add_argument("--json", action="store_true")

    info_parser = sub.add_parser("info", help="show one package or family default")
    info_parser.add_argument("package")
    info_parser.add_argument("--format")
    info_parser.add_argument("--precision")
    info_parser.add_argument("--json", action="store_true")

    install_parser = sub.add_parser("install", help="install one Hugging Face snapshot package")
    install_parser.add_argument("package", help="package id or family")
    install_parser.add_argument("--with-package", action="append", default=[],
                                help="include a required same-directory component package")
    install_parser.add_argument("--format")
    install_parser.add_argument("--precision")
    install_parser.add_argument("--models-root", default="models")
    install_parser.add_argument("--control-file", help="JSON pause/cancel request file for managed downloads")
    install_parser.add_argument("--overwrite", action="store_true")
    install_parser.add_argument("--dry-run", action="store_true")
    install_parser.add_argument("--check", action="store_true", help="check remote files without downloading")
    return parser


def main() -> int:
    parser = make_parser()
    args = parser.parse_args()
    try:
        records = flatten_packages(load_specs(Path(args.specs_dir)))
        if args.command == "list":
            command_list(records, args)
        elif args.command == "info":
            command_info(records, args)
        elif args.command == "install":
            package = combine_packages(select_package(records, args), records, args.with_package)
            install_package(package, args)
        else:
            raise ManagerError(f"unknown command: {args.command}")
        return 0
    except DownloadInterrupted as error:
        download_event("paused" if error.action == "pause" else "cancelled")
        print(str(error), file=sys.stderr)
        return 75
    except ManagerError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
