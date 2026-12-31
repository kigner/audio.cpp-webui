<p align="center">
  <img src="webui/workbench_static/aixora-audio-logo.png" alt="Aixora Audio" width="96" />
</p>

<h1 align="center">Aixora Audio</h1>

<p align="center"><strong>English</strong> · <a href="README.zh.md">中文</a></p>

<p align="center"><strong>Your local audio studio</strong><br />Speech synthesis · Speech recognition · Music and sound effects · Realtime voice · Video translation and dubbing</p>

> [!IMPORTANT]
> **Version 0.7.8 is available**
>
> The backend and native WebUI now track [audio.cpp 6c13bcf2](https://github.com/0xShug0/audio.cpp/commit/6c13bcf2e8a4a254628cfe851fc9b3bedb7c0df6). The independent workbench lists **186 families and 274 entries**. TinyASR turns speech into timed subtitles offline on CPU. The Chinese pack is about 55 MB. Preview term corrections, select matching cues and reuse reviewed captions for dubbing.
>
> **[View the 0.7.8 release](https://github.com/kigner/audio.cpp-webui/releases/tag/v0.7.8).** If you have version 0.7.0 or later, close the app and run **`update.bat`**. The updater preserves your models, voices, outputs and personal settings. For a first installation or an upgrade from 0.6.x or earlier, download the [complete Windows portable package](https://huggingface.co/kigner/audio.cpp-webui/resolve/main/Aixora-Studio.zip).

<p align="center">
  <a href="webui/README.md">User guide</a> ·
  <a href="#build-the-c-backend-from-source">Build from source</a> ·
  <a href="#set-up-python-and-launch-aixora-audio">Python setup</a> ·
  <a href="#model-support">Model support</a> ·
  <a href="#acknowledgments">Acknowledgments</a>
</p>

Aixora Audio brings local audio models into one workspace. Turn text into voiceovers, transcribe recordings into subtitles, translate and dub videos, or choose a character for a voice conversation. Audio models run locally through the C++ backend; conversation and translation can connect to a local or cloud language model you configure.

![Aixora Audio 0.7.0 workspace home in English](assets/studio/workspace-en.png)

## What you can do

| Feature | Workflow |
|---|---|
| Speech synthesis and voice cloning | Enter text, choose a preset voice or reference recording, generate and listen; streaming models can play audio as it is generated |
| Speech recognition and subtitles | Transcribe recordings or videos, inspect timestamps, correct text and export subtitles |
| Video translation and dubbing | Transcribe, translate and review, generate speech per segment, then mix and export with optional background-music preservation |
| Realtime voice chat | Choose a character and voice, then talk on your computer or scan a QR code to call from your phone on the same Wi-Fi; automatic language mode follows the language you speak |
| Live translation | Use local LFM3 for automatic speech segmentation, translation and speech, choose a built-in target-language voice, and download sentences or the complete session audio |
| Global dictation | Dictate into other applications using a shortcut, with recognition status shown in a floating toolbar |
| Music, sound effects and voice design | Generate audio from prompts or lyrics, describe a voice, or convert speech and singing voices |
| Audio tools | Separate vocals and accompaniment, audition stems, enhance and denoise, classify sounds, detect wake words, align text and convert formats |
| Model and reference-audio management | Download, load and remove models, save reference recordings with transcripts, and inspect devices and logs |

## Quick start

1. Extract the complete Windows portable package and double-click **`run_webui.bat`** in its root directory.
2. Once the browser opens at **`http://127.0.0.1:7899`** by default, install the models you need in **Model center**.
3. Open a task page, select and load a model, enter text or upload your material, then generate.
4. Realtime voice chat and global dictation are under **Scenarios**. Configure the service URL, model name and API key in the relevant conversation or translation settings.
5. For phone calls, open **System settings → Mobile access** on your computer, enable mobile access, and scan the QR code with a phone on the same Wi-Fi network.

**Live translation**: install LFM3-Audio, then open **Scenarios → Live translation** and choose the languages, voice and audio devices. Use **Read audio devices** and allow microphone access to list the physical and virtual devices available to the browser. To send translated speech to a virtual microphone, choose the virtual cable playback device here (such as CABLE Input) and its recording device (such as CABLE Output) as the microphone in your other app.

Each completed sentence is saved as a 24 kHz mono WAV in the background while translation continues. Ending the session also combines its audio. Download sentences or the complete recording from the bilingual transcript; files remain in the local output folder. Stopping immediately retains completed sentences.

The portable package includes Python and runtime dependencies. The launcher selects an available backend in **CUDA → Vulkan → CPU** order; you can override it with `AUDIOCPP_BACKEND`. Languages, reference inputs and parameters are shown for the selected model.

To update the portable package, exit the workspace and double-click **`update.bat`**. For everyday use, these are the two entry points. Keep `_env.bat` and `webui/start_webui.bat`: the launcher calls them automatically.

**The current update channel supports 0.7.0 and later.** Users on older installations can install the current **`Aixora-Studio.zip`** to switch to this channel. Updates use GitHub with Hugging Face and hf-mirror as fallbacks. Full packages use the same filename in the [Hugging Face repository](https://huggingface.co/kigner/audio.cpp-webui/tree/main). Incremental archives keep their versioned `audiocpp-*` names. See the [updater guide](updater/README.md).

When finished, choose **System settings → Exit workspace service**, or run `run_webui.bat --stop`. Closing the browser leaves the service running.

See the [English guide](webui/README.md) / [中文使用说明](webui/README.zh.md) for detailed instructions. For a source checkout, follow the build and Python setup below.

## Build the C++ backend from source

The main instructions below target **Windows x64 with PowerShell**. To run from source, build the C++ backend first, then set up the Python environment in the next section. The C++ backend performs audio-model inference; Python hosts the Aixora Audio workspace, model downloads, realtime helpers and SpeakType.

### 1. Prepare the tools and source

| Tool | Requirement |
|---|---|
| Git | Used to clone the repository |
| Visual Studio Build Tools 2022 or later | Install **Desktop development with C++**, including MSVC x64, Windows SDK, CMake/Ninja and OpenMP support |
| CMake and Ninja | CMake **3.20 or later**; the build script prefers the tools bundled with Visual Studio and also checks PATH |
| NVIDIA CUDA Toolkit (CUDA builds) | Install the full Toolkit with `nvcc` and an NVIDIA driver supporting your GPU; the driver alone is insufficient for compilation |
| Vulkan SDK (Vulkan builds) | Requires the SDK's `glslc` and a Vulkan-capable GPU driver; CPU builds need neither CUDA nor Vulkan SDK |

```powershell
git clone https://github.com/kigner/audio.cpp-webui.git audio.cpp
cd audio.cpp
```

Run the remaining commands from the repository root. A standard Aixora Audio build uses the vendored dependencies. The optional `external/audio.cpp-server-frontends` submodule is disabled by default, so a recursive submodule checkout is unnecessary for this setup.

### 2. Choose and build a backend

**NVIDIA CUDA:**

```powershell
.\scripts\build_windows.ps1 -Preset windows-cuda-release -Target audiocpp_server -Jobs 16
```

**CPU only:**

```powershell
.\scripts\build_windows.ps1 -Preset windows-cpu-release -Target audiocpp_server -Jobs 16
```

**Vulkan:**

```powershell
.\scripts\build_windows.ps1 -Preset windows-vulkan-release -Target audiocpp_server -Jobs 16
```

Aixora Audio requires `audiocpp_server` for inference. Build the following optional tools for command-line inference or GGUF conversion. These examples use CUDA; replace `-Preset` for another backend:

```powershell
.\scripts\build_windows.ps1 -Preset windows-cuda-release -Target audiocpp_cli -Jobs 16
.\scripts\build_windows.ps1 -Preset windows-cuda-release -Target audiocpp_gguf -Jobs 16
```

Outputs are written to `build/<Preset>/bin/`, for example `build/windows-cuda-release/bin/audiocpp_server.exe`. The source launcher discovers these directories. Keep the source tree intact, especially `model_specs/`, `webui/configs/` and the model-manager scripts.

- `-Jobs 16` controls build parallelism; use `-Jobs 4` if memory is limited.
- CUDA builds detect the local GPU architecture through `nvidia-smi` by default. Use `-CudaArchitectures` to specify a target when building for other devices.
- `-ConfigureOnly` configures without compiling. `-RunTests` also builds and runs the C++ tests.
- The full model set is compiled by default, but backend compatibility varies by model.
- Aixora Audio downloads models through `webui/model_manager_webui.py`; it does not require `-NativeModelManager`. Model management for the upstream native WebUI is a separate feature.

### 3. Linux backend build (optional)

Install a C++17 compiler such as GCC 13+, CMake 3.20+ and Ninja/Make. From the repository root, build the CPU version with:

```bash
bash scripts/build_linux.sh --backend cpu --build-type Release --target audiocpp_server --target audiocpp_cli --target audiocpp_gguf
```

Outputs are written to `build/linux-cpu-release/bin/`. With the appropriate SDK installed, replace `--backend cpu` with `--backend cuda` or `--backend vulkan`. See the next section for running the Python workspace on Linux. SpeakType global dictation targets Windows.

## Set up Python and launch Aixora Audio

### Windows

Install **64-bit Python 3.11** (the project's development environment uses 3.11.9; the commands below use the Windows `py` launcher). After building the backend, run these commands from the repository root:

```powershell
py -3.11 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r webui\requirements.txt
.\venv\Scripts\python.exe -m pip check
```

`webui/requirements.txt` includes Python dependencies for Aixora Audio, realtime audio, SpeakType and the model-download tools. Windows desktop packages have platform markers. These commands use the virtual environment's interpreter directly, so `Activate.ps1` is unnecessary. Installing Python packages with pip does not build the C++ backend.

Also install **FFmpeg and FFprobe** and add their executable directory to `PATH`, or place `ffmpeg.exe` and `ffprobe.exe` in `webui/`. They are used for non-WAV conversion, video input and dubbed-video export. A source checkout does not include the Python environment or these tools preinstalled in the portable package.

```powershell
.\run_webui.bat
```

The launcher discovers the root `venv`. Open the URL printed in the startup log, normally `http://127.0.0.1:7860`; use the printed address if you configured a different port. Download a model in **Model center**, then load it on a task page. Model weights are not included in the source checkout.

To select a backend explicitly, set it before launching. Use `cuda`, `vulkan` or `cpu`, and build that backend first:

```powershell
$env:AUDIOCPP_BACKEND = "cpu"
.\run_webui.bat
```

For a Python environment elsewhere, set `AUDIOCPP_PYTHON` to the full path of its `python.exe`. Aixora Audio starts its managed C++ service on port **8088** when needed; you do not need to start a separate backend process for the workspace.

### Linux (optional)

Install Python 3.11 with `venv` support and FFmpeg/FFprobe. Microphone recording also needs the system PortAudio library. After building the backend, run from the repository root:

```bash
python3.11 -m venv venv
./venv/bin/python -m pip install --upgrade pip
./venv/bin/python -m pip install -r webui/requirements.txt
./venv/bin/python -m pip check
AUDIOCPP_BACKEND=cpu ./venv/bin/python webui/webui.py
```

Replace `cpu` in the last line if you built a CUDA or Vulkan backend. Open the workspace URL printed in the terminal and shut down the service from system settings when finished.

### Setup troubleshooting

- **PowerShell blocks the build script:** run `Set-ExecutionPolicy -Scope Process Bypass` in the current window and retry. This setting lasts only for that PowerShell process.
- **Build tools are missing:** check the C++, Windows SDK, CMake/Ninja and OpenMP components in Build Tools; check `nvcc` for CUDA or `glslc` for Vulkan.
- **Server not found:** confirm that `audiocpp_server` was built and that `AUDIOCPP_BACKEND` matches your build.
- **Python modules are missing:** rerun dependency installation and `pip check` with the same `venv`; do not install into a different system Python.
- **Video import or audio conversion fails:** check that FFmpeg/FFprobe are on `PATH` or in `webui/`. For startup issues, read `webui/logs/startup.log` or run `run_webui.bat --diagnostic`.

## Model support

This release adds **28 families and 47 entries**, bringing the total to **186 families and 274 entries**. Entries can represent different language packs, variants or tasks. Backend support and hardware requirements vary by model.

### New in 0.7.8

1. Search for `TinyASR` in Models. Download **TinyASR · ZH** for Chinese or choose another language pack. The workbench offers 12 Q4_0 packs covering 23 languages. The Chinese file is 54,968,032 bytes and runs on CPU by default. TinyASR weights download separately and require internet access the first time.
2. Open **Subtitles**, import a recording or video, choose the matching model and select the source language. Multilingual packs need a specific language. For speech alone leave **Separate Background Music** off, then click **Transcribe**. TinyASR supplies timestamps. Check Chinese cue boundaries because a single timing entry can cover a whole sentence.
3. Use **Find and replace in source subtitles** to preview and select the cues you want to change. Timing stays intact. Review the translation and regenerate affected speech after editing. Export SRT / VTT or click **Continue to Dubbing**. Translation requires a configured compatible endpoint and dubbing needs a separate speech model.

Other additions include Cohere ASR2 transcription and alignment, DBS separation, Earshot 2.0 voice activity detection, WeSpeaker and ReDimNet speaker embeddings, and ZONOS3-Small. Streaming speech output was updated for seven families. Some entries need manual weight installation. The workbench interface supports Chinese and English. The native WebUI keeps its own catalog.

[Original TinyASR models](https://huggingface.co/TelegramMessenger/TinyASR) · [GGUF files and license used by the workbench](https://huggingface.co/amx-community/TinyASR-GGUF/tree/56a6230b4e486b5cd00caff028644a8051bc3992)

### Model additions in 0.7.7 (upstream v0.9.4–v0.9.7)

| Model / variants | Functions | Availability and usage |
|---|---|---|
| Nemotron 3.5 Transcribe 30B | 30B MoE transcription with speaker diarization, instructions and timestamps | Model center; experts can offload to disk/memory, running below 7 GB VRAM |
| M5-TTS 50M | Clone synthesis in Mandarin, Cantonese, Sichuanese, English, German, French, Japanese and Korean | Model center; 24 kHz streaming output; a customvoice preset package is also available |
| ZONOS2 / ZONOS3-Mini | Nine-language cloning synthesis (incl. zh/ja/en/ko) via speaker embeddings | Model center; 44.1 kHz streaming output; the ZONOS2 Q8 package is about 8.8 GB |
| Reverb-TTS / VoxMel 0.6B | Seven-language zero-shot cloning / zh-en synthesis and cloning | Model center |
| GigaEdge TTS, kale-tts-1 (Nano / Tiny), PocketTTS Small (18M / 7M), tiny-voca | Lightweight Russian and English synthesis | Model center; GigaEdge and PocketTTS Small stream at 24 kHz |
| Edda ASR, Fluid Speech Pro (incl. Clean), Granite Speech 5.0 2B, Haas-ja, Phonon-2 | Danish, 25 European languages, en/fr/de/es/pt/ja, Japanese and English (hotwords) recognition | Model center |
| LFM D1-Omni 2B | Speech understanding: answer typed questions about audio, classification scoring | Model center |
| SoulX-Singer (SVS / SVC) | Reference-voiced singing synthesis and singing voice conversion; zh/en/yue | Model center; SVS needs upstream-format phoneme/note metadata |
| MuLaCover / MOSS-SoundEffect v2 / Foundation-1 | Cover songs from reference audio / text-to-SFX / instrument and loop generation | First two in Model center; Foundation-1 needs manual weight conversion |
| Dettato / ROSVOT | Multi-instrument and vocal audio-to-MIDI transcription | Model center |
| Real-time RE-USE / Voice Isolator v1 (Realtime / Offline) | Causal real-time speech enhancement and 48 kHz voice isolation | Model center |
| IndexTTS2 segment streaming | zh/en clone synthesis gains streaming output | Available to installed users; 22,050 Hz segment-level streaming |

The previous round (0.7.6) — LFM3-Audio 2B, Gradium Phonon, Magenta RealTime 2, Earshot VAD, Music Flamingo, Irodori-TTS v4.1 and Underdog Bark 3.0 — is fully listed in the task table below.

### Models by task

| Category | Supported models |
|---|---|
| Speech synthesis and voice design | OmniVoice, Pocket TTS, DotTTS (SOAR / MeanFlow / Edit), NeuTTS 2E, Qwen3-TTS (0.6B / 1.7B)<br>MioTTS 1.7B, VoxCPM2, VibeVoice 1.5B, IndexTTS2 / IndexTTS2.5, Irodori-TTS (v4.1 MeanFlow / v4 / v3)<br>MOSS-TTS-Local v1.5, MOSS-TTS-Nano 100M, Supertonic 3, Higgs Audio v3 TTS 4B, Fish Audio S2 Pro<br>GLM-TTS, Llama-OuteTTS 1.0 1B, VieNeu-TTS v3 Turbo, Inflect Micro v2, DramaBox<br>Confucius4-TTS, Habibi / F5-TTS, MagpieTTS Multilingual 357M, Chatterbox, MOSS-VoiceGenerator<br>Audio8 TTS Preview 0.6B, AuK, BreezeTTS 2, Chatterbox Turbo, CosyVoice3<br>Echo-TTS, FireRedTTS3, KittenTTS Mini 0.8, Kitten TTS 2, Kokoro 82M<br>KugelAudio-0-Open, Maya1, MiraTTS, MOSS-TTS-v1.5, MOSS-TTSD<br>Piper TTS, sanoTTS Nano, Soprano, Sopro V2 Turbo, VoxCPM1, ZipVoice<br>Fish Audio Drama 3 / Drama3-small, Ming 3.0 TTS 0.5B, Ming 3.0 Audio Tiny, XTTS v2, Voxtral 4B TTS<br>Plapre 3, LFM2.5-Audio (English / Japanese), LFM3-Audio 2B, Gradium Phonon 31M, FireRedAudio<br>GigaEdge TTS, kale-tts-1 (Nano / Tiny), M5-TTS 50M, PocketTTS Small (18M / 7M), Reverb-TTS, VoxMel 0.6B<br>ZONOS2, ZONOS3-Mini, tiny-voca |
| Speech recognition and audio understanding | Qwen3-ASR (0.6B / 1.7B), Citrinet ASR, Nemotron 3.5 ASR 0.6B, Higgs Audio v3 STT, Hviske (v5.3 / v6)<br>VibeVoice ASR, Voxtral Mini 4B Realtime, Fun-ASR-Nano 2512, Parakeet-TDT 0.6B v3, Kroko Community ASR<br>SenseVoice-Small, Audio8-ASR-0.1B, Audio Flamingo 3 / Next, Canary 180M Flash, Cohere Transcribe<br>Confucius4-R2T2, CrisperWhisper 2.0, FireRedAudio, GigaAM ASR, Granite Speech 5.0 470M TurboCTC<br>Index-Echo-S2TT, LFM2.5-Audio (English / Japanese), Moonshine Streaming ASR, MOSS-Transcribe-Diarize, Niagara ASR<br>OWSM, OWSM-CTC, SAMSONE, VibeVoice-ASR-BitNet, VibeVoice ASR Streaming<br>Ming 3.0 Audio Tiny, Whistle ASR, LFM3-Audio 2B, Underdog Bark 3.0 (Standard / Plus / Pro), Music Flamingo 2601<br>Edda ASR, Fluid Speech Pro (incl. Clean), Granite Speech 5.0 2B, Haas-ja, Phonon-2, NeMo Conformer-CTC Small<br>Nemotron 3.5 Transcribe 30B, LFM D1-Omni 2B |
| Music and sound effects | ACE-Step 1.5, Stable Audio 3 (Small Music / Small SFX / Medium), HeartMuLa 3B, MiniMax-H3, MiniMax Music 3<br>ControlFoley, MiDashengLM-Gen, YuE2, Magenta RealTime 2 (Small / Base)<br>MuLaCover, MOSS-SoundEffect v2, Foundation-1, SoulX-Singer (SVS singing synthesis) |
| Speech conversation | PersonaPlex, Ming 3.0 Audio Tiny, LFM3-Audio 2B |
| Voice design | Qwen3-TTS 1.7B VoiceDesign, Irodori-TTS (v4.1 Small MeanFlow / v4 Small / 600M v3), MOSS-VoiceGenerator<br>BreezeTTS 2, FireRedAudio, FireRedTTS3, Ming 3.0 TTS 0.5B |
| Speech editing | DotTTS Edit, AuK, FireRedAudio, Vevo2 |
| Voice conversion and audio codecs | Chatterbox, MeanVC2, Vevo2 (speech / singing), Seed-VC (speech / singing), RVC, MioCodec<br>Tone Color VC, SoulX-Singer (SVC singing conversion) |
| Source separation | HTDemucs, BS-RoFormer, Mel-Band RoFormer, HTDemucs 6-stem, SAM Audio, MossFormer2, TF-GridNet |
| Audio enhancement and restoration | Apollo, AudioSR, RNNoise, DeepFilterNet2, ZipEnhancer, GTCRN (Streaming / DNS3 / VCTK), FlashSR, RE-USE, Sidon v0.1<br>UniverSR, Real-time RE-USE (causal enhancement), Voice Isolator v1 (Realtime / Offline) |
| Voice activity and end-of-turn detection | Silero VAD, MarbleNet VAD, PulseVAD, FireRed VAD / Stream-VAD, Earshot VAD, Smart Turn v3.2 |
| Sound classification | AST AudioSet, CED (Base / Mini / Small / Tiny) |
| Wake-word detection | microWakeWord, OpenWakeWord, Sherpa Zipformer KWS (Chinese / English) |
| Speaker diarization | Sortformer Diarization 4spk, Nemotron 3 Diarization, Sortformer Diarization v2.1 |
| Subtitle and text alignment | Qwen3 Forced Aligner, MMS-300M Forced Aligner, CrisperWhisper 2.0 |
| Music transcription | MuScriptor Small, SheetSage2, Dettato (multi-instrument), ROSVOT (vocals) |

Download models from **Model center**. Sound classification and wake-word detection are under **Audio tools**. MiraTTS, Sortformer Diarization v2.1, Underdog Bark 3.0, NeMo Conformer-CTC Small and Foundation-1 require manual weight installation; Underdog Bark, NeMo Conformer-CTC and Foundation-1 use converted GGUFs. Earshot VAD and VibeVoice-ASR-BitNet use CPU; backend support varies by model. LFM3-Audio supports offline recognition and streaming speech synthesis or spoken replies; spoken replies begin after the input ends. Nemotron 3.5 Transcribe 30B can offload experts to disk and run on 8 GB VRAM devices.

## Acknowledgments

Aixora Audio's audio inference backend is based on [audio.cpp](https://github.com/0xShug0/audio.cpp). Thanks to ShugoAI LLC and the upstream contributors. This project provides the Aixora Audio workspace, scenario applications, Windows launchers and portable-package updates.

See [LICENSE](LICENSE) for the code license.
