<p align="center">
  <img src="webui/workbench_static/aixora-audio-logo.png" alt="Aixora Audio" width="96" />
</p>

<h1 align="center">Aixora Audio</h1>

<p align="center"><a href="README.md">English</a> · <strong>中文</strong></p>

<p align="center"><strong>你的本地声音工作室</strong><br />语音合成 · 语音识别 · 音乐与音效 · 实时语音 · 视频翻译配音</p>

> [!IMPORTANT]
> **0.7.8 已发布**
>
> 后端和原生 WebUI 同步到 [audio.cpp 6c13bcf2](https://github.com/0xShug0/audio.cpp/commit/6c13bcf2e8a4a254628cfe851fc9b3bedb7c0df6)。独立工作台的模型中心现有 **186 个模型家族、274 个条目**。新增 TinyASR，可用约 55 MB 的中文包在 CPU 上离线生成字幕，逐条预览并批量修正专有名词，校对后可直接继续视频译配。
>
> **[查看 0.7.8 发布页](https://github.com/kigner/audio.cpp-webui/releases/tag/v0.7.8)。** 已安装 0.7.0 及以上整合包的用户，关闭程序后运行 **`update.bat`**。更新会保留模型、音色、生成结果和个人配置。首次使用或从 0.6.x 及更早版本升级，请下载 [Windows 完整版整合包](https://huggingface.co/kigner/audio.cpp-webui/resolve/main/Aixora-Studio.zip)。

<p align="center">
  <a href="webui/README.zh.md">中文使用说明</a> ·
  <a href="#从源码编译-c-后端">源码编译</a> ·
  <a href="#搭建-python-环境并启动">Python 环境</a> ·
  <a href="#模型支持">模型支持</a> ·
  <a href="#致谢">致谢</a>
</p>

Aixora Audio 把本地音频模型放进一个方便操作的工作空间。输入文字生成配音，把录音转成字幕，为视频翻译和配音，或选择一个角色开始语音对话。音频模型通过 C++ 后端在本机运行；对话与翻译可以连接你配置的本地或云端大语言模型。

![Aixora Audio 0.7.0 中文工作空间首页](assets/studio/workspace-zh.png)

## 新版可以做什么

| 功能 | 使用方式 |
|---|---|
| 语音合成与声音克隆 | 输入文字，选择预设音色或参考录音，生成并试听；支持流式模型边生成边播放 |
| 语音识别与字幕 | 转写录音或视频，查看时间戳、校对文本，导出字幕 |
| 视频翻译配音 | 识别原文、翻译校对、逐句配音、混音导出，支持保留背景音乐 |
| 实时语音聊天 | 选择角色和音色，在电脑上交流，或用同一 Wi-Fi 下的手机扫码通话；自动语言模式跟随你的说话语言 |
| 实时翻译 | 使用本机 LFM3 自动断句、翻译并朗读，选择目标语言的内置音色，下载单句或本轮完整译音 |
| 全局语音录入 | 在其他应用的输入框里使用快捷键听写，悬浮条显示识别状态 |
| 音乐、音效与声音设计 | 用提示词或歌词生成声音，描述想要的音色，转换说话声和歌声 |
| 音频工具 | 分离人声与伴奏、分轨试听、增强和降噪、声音分类、唤醒词检测、对齐文本、转换格式 |
| 模型与参考音频管理 | 下载、加载和删除模型，保存参考录音与原文，查看运行设备和日志 |

## 快速开始

1. 完整解压 Windows 整合包，双击根目录的 **`run_webui.bat`**。
2. 浏览器默认打开 **`http://127.0.0.1:7899`** 后，进入 **模型中心** 安装需要的模型。
3. 打开功能页，选择并加载模型，输入文字或上传素材，开始生成。
4. 实时语音聊天和全局语音录入都在 **场景应用** 中。对话和翻译服务在相应设置里填写地址、模型名和 API Key。
5. 手机通话：在电脑上打开 **系统设置 → 手机访问**，开启后用同一 Wi-Fi 下的手机扫描二维码。

**实时翻译**：安装 LFM3-Audio 后，进入 **场景应用 → 实时翻译**，选择翻译方向、朗读音色和音频设备即可开始。首次点击 **读取音频设备** 并允许麦克风权限后，可查看浏览器可访问的实体和虚拟音频设备。输出到虚拟麦克风时，播放设备选择虚拟声卡的播放端（如 CABLE Input），其他软件选择对应录音端（如 CABLE Output）。

每句译音生成完成后，后台保存为 24 kHz 单声道 WAV，不占用后续翻译流程；结束时自动汇总本轮译音。双语记录中可下载单句或完整语音，文件同时保存在本机输出目录。立即停止时保留已完成的句子。

整合包包含 Python 和运行依赖。启动时会按 **CUDA → Vulkan → CPU** 选择可用后端，也可以通过 `AUDIOCPP_BACKEND` 指定。模型支持的语言、参考输入和参数会随选择显示在页面上。

整合包更新时先退出工作空间，再双击 **`update.bat`**。日常使用只需这两个入口；`_env.bat` 和 `webui/start_webui.bat` 会由启动程序自动调用，请保留。

**当前更新线路支持 0.7.0 及以上版本。** 更早的版本可通过安装最新的 **`Aixora-Studio.zip`** 切换到这条线路。更新以 GitHub 为主，Hugging Face 和 hf-mirror 为备用。完整版在 [Hugging Face 仓库](https://huggingface.co/kigner/audio.cpp-webui/tree/main) 使用固定文件名，增量包继续使用带版本号的 `audiocpp-*` 名称。详见 [更新器说明](updater/README.md)。

用完后可在 **系统设置 → 退出工作空间服务** 中退出，或运行 `run_webui.bat --stop`。关闭浏览器窗口后，后台服务会继续运行。

详细操作见 [中文使用说明](webui/README.zh.md) / [English guide](webui/README.md)。从源码运行请继续阅读下面的编译和 Python 环境说明。

## 从源码编译 C++ 后端

以下以 **Windows x64 + PowerShell** 为主。源码运行需要先编译 C++ 后端，再安装下一节的 Python 环境。音频模型推理由 C++ 后端执行，Python 负责 Aixora Audio 工作空间、模型下载、实时语音辅助功能和 SpeakType。

### 1. 准备工具与源码

| 工具 | 要求 |
|---|---|
| Git | 用于获取源码 |
| Visual Studio Build Tools 2022 或更新版本 | 安装“使用 C++ 的桌面开发”，包含 MSVC x64、Windows SDK、CMake/Ninja 和 OpenMP 支持 |
| CMake 与 Ninja | CMake **3.20 或更新版本**；构建脚本会优先使用 Visual Studio 随附的工具，也会查找 PATH |
| NVIDIA CUDA Toolkit（CUDA 构建） | 需要带 `nvcc` 的完整 Toolkit，以及支持显卡的 NVIDIA 驱动；仅安装驱动不足以编译 |
| Vulkan SDK（Vulkan 构建） | 需要 SDK 中的 `glslc` 和显卡的 Vulkan 驱动；CPU 构建不需要 CUDA 或 Vulkan SDK |

```powershell
git clone https://github.com/kigner/audio.cpp-webui.git audio.cpp
cd audio.cpp
```

后续命令均在仓库根目录执行。常规 Aixora Audio 构建使用仓库内的依赖；可选的 `external/audio.cpp-server-frontends` 子模块默认关闭，无需为此递归拉取子模块。

### 2. 选择一种后端并编译

**NVIDIA CUDA：**

```powershell
.\scripts\build_windows.ps1 -Preset windows-cuda-release -Target audiocpp_server -Jobs 16
```

**仅 CPU：**

```powershell
.\scripts\build_windows.ps1 -Preset windows-cpu-release -Target audiocpp_server -Jobs 16
```

**Vulkan：**

```powershell
.\scripts\build_windows.ps1 -Preset windows-vulkan-release -Target audiocpp_server -Jobs 16
```

`audiocpp_server` 是 Aixora Audio 必需的推理服务。需要命令行推理或 GGUF 转换时，再编译对应工具；下面以 CUDA 为例，其他后端替换 `-Preset` 即可：

```powershell
.\scripts\build_windows.ps1 -Preset windows-cuda-release -Target audiocpp_cli -Jobs 16
.\scripts\build_windows.ps1 -Preset windows-cuda-release -Target audiocpp_gguf -Jobs 16
```

输出位于 `build/<Preset>/bin/`，例如 `build/windows-cuda-release/bin/audiocpp_server.exe`。源码启动器能够发现这些目录。请保留完整源码目录，尤其是 `model_specs/`、`webui/configs/` 和模型管理脚本。

- `-Jobs 16` 是并行编译数，内存不足时可降为 `-Jobs 4`。
- CUDA 构建默认通过 `nvidia-smi` 检测本机显卡架构；为其他设备构建时可用 `-CudaArchitectures` 指定目标。
- `-ConfigureOnly` 仅配置；`-RunTests` 会额外构建并运行 C++ 测试。
- 默认编译完整模型集，但各模型的后端兼容性不同，请以所选模型的支持情况为准。
- Aixora Audio 使用 `webui/model_manager_webui.py` 管理下载，无需为它启用 `-NativeModelManager`。上游原生 WebUI 的模型管理是独立功能。

### 3. Linux 后端编译（可选）

准备 C++17 编译器（例如 GCC 13+）、CMake 3.20+ 和 Ninja/Make。以下从仓库根目录编译 CPU 版本：

```bash
bash scripts/build_linux.sh --backend cpu --build-type Release --target audiocpp_server --target audiocpp_cli --target audiocpp_gguf
```

输出位于 `build/linux-cpu-release/bin/`。安装相应 SDK 后，可将 `--backend cpu` 改为 `--backend cuda` 或 `--backend vulkan`。Python 工作空间的 Linux 启动方法见下一节；SpeakType 全局语音录入面向 Windows。

## 搭建 Python 环境并启动

### Windows

安装 **64 位 Python 3.11**（本项目开发环境为 3.11.9，下面使用 Windows 的 `py` 启动器）。在已经编译好后端的仓库根目录执行：

```powershell
py -3.11 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r webui\requirements.txt
.\venv\Scripts\python.exe -m pip check
```

`webui/requirements.txt` 包含 Aixora Audio、实时语音、SpeakType 和模型下载工具的 Python 依赖；其中 Windows 桌面依赖带有平台条件。上述命令直接使用虚拟环境解释器，无需执行 `Activate.ps1`。pip 安装 Python 包不会编译 C++ 后端。

另外安装 **FFmpeg 和 FFprobe**，将其可执行文件所在目录加入 `PATH`；也可以把 `ffmpeg.exe` 和 `ffprobe.exe` 放在 `webui/` 下。它们用于非 WAV 音频转换、视频读取和配音导出。源码检出不包含整合包中预装的 Python 环境及这些工具。

```powershell
.\run_webui.bat
```

启动器会发现根目录的 `venv`。打开启动日志给出的地址，默认是 `http://127.0.0.1:7860`；如果设置了自定义端口，请以日志为准。在 **模型中心** 下载模型，再到功能页加载。源码不包含模型权重。

需要固定后端时，在启动前设置（值可为 `cuda`、`vulkan` 或 `cpu`，须已编译对应版本）：

```powershell
$env:AUDIOCPP_BACKEND = "cpu"
.\run_webui.bat
```

使用其他位置的 Python 环境时，设置 `AUDIOCPP_PYTHON` 为其 `python.exe` 的完整路径。Aixora Audio 按需在 **8088** 端口启动受管理的 C++ 服务；使用工作空间时无需另开一个后端进程。

### Linux（可选）

准备 Python 3.11 和其 `venv` 支持、FFmpeg/FFprobe；麦克风录音还需要系统 PortAudio 库。完成后端编译后，在仓库根目录执行：

```bash
python3.11 -m venv venv
./venv/bin/python -m pip install --upgrade pip
./venv/bin/python -m pip install -r webui/requirements.txt
./venv/bin/python -m pip check
AUDIOCPP_BACKEND=cpu ./venv/bin/python webui/webui.py
```

如已编译 CUDA 或 Vulkan 后端，将最后一行的 `cpu` 改为相应值。打开终端给出的工作空间地址，退出前在系统设置中关闭服务。

### 常见搭建问题

- **PowerShell 阻止运行编译脚本：** 可在当前窗口执行 `Set-ExecutionPolicy -Scope Process Bypass`，然后重试；该设置仅对当前 PowerShell 进程有效。
- **找不到编译工具：** 检查 Build Tools 的 C++、Windows SDK、CMake/Ninja 和 OpenMP 组件；CUDA 检查 `nvcc`，Vulkan 检查 `glslc`。
- **找不到 server：** 确认已编译 `audiocpp_server`，且 `AUDIOCPP_BACKEND` 与编译版本一致。
- **缺少 Python 模块：** 使用同一个 `venv` 重新执行依赖安装和 `pip check`；不要将包安装到另一个系统 Python。
- **无法导入视频或转换音频：** 检查 FFmpeg/FFprobe 是否在 `PATH` 或 `webui/` 下。启动问题可查看 `webui/logs/startup.log`，或运行 `run_webui.bat --diagnostic`。

## 模型支持

本版新增 **28 个模型家族、47 个条目**，共 **186 个家族、274 个条目**。同一模型的不同语言包、版本或任务可以分别列出。CPU、CUDA、Vulkan 可用的功能和硬件需求取决于各模型。

### 0.7.8 新增与扩展

1. 在「模型中心」搜索 `TinyASR`，下载「TinyASR · 中文」或所需语言包。工作台提供 12 个 Q4_0 包，共覆盖 23 种语言。中文包为 54,968,032 字节，默认使用 CPU。整合包不含 TinyASR 权重，首次下载需要联网。
2. 打开「自动字幕与校对」，导入录音或视频，选择对应的识别模型和源语言。多语言包要选定录音语言。纯口播可取消「分离背景音乐」，点击「开始识别」。TinyASR 自带时间戳，中文有时会把整句合成一个时间段，校对时请留意断句。
3. 用「批量校正原文」查找重复的错词，预览并勾选需要替换的字幕。应用后保留原时间轴，修改过的句子需要重新确认译文和配音。可导出 SRT / VTT，或点「继续视频译配」复用校对结果。翻译需要配置兼容接口，配音需要另行准备语音模型。

另有 Cohere ASR2 识别与对齐、DBS 分离、Earshot 2.0 语音活动检测、WeSpeaker 和 ReDimNet 说话人特征提取、ZONOS3-Small 等入口。更新 7 个模型家族的流式语音输出支持。部分模型需要按界面提示手动准备权重。工作台界面提供中文和英文，原生 WebUI 使用单独的模型目录配置。

[原始 TinyASR 模型](https://huggingface.co/TelegramMessenger/TinyASR) · [工作台使用的 GGUF 文件和许可说明](https://huggingface.co/amx-community/TinyASR-GGUF/tree/56a6230b4e486b5cd00caff028644a8051bc3992)

### 0.7.7 新增与扩展模型（合并上游 v0.9.4–v0.9.7）

| 模型 / 版本 | 功能 | 获取与使用方式 |
|---|---|---|
| Nemotron 3.5 Transcribe 30B | 30B MoE 语音转写，支持说话人分离、指令与时间戳 | 模型中心下载；可将专家卸载到磁盘/内存，显存可低于 7 GB |
| M5-TTS 50M | 普通话、粤语、四川话与英德法日韩的克隆合成 | 模型中心下载；24 kHz 流式输出，另有 customvoice 预设音色包 |
| ZONOS2 / ZONOS3-Mini | 九语言（含中/日/英/韩）说话人嵌入克隆合成 | 模型中心下载；44.1 kHz 流式输出；ZONOS2 Q8 包约 8.8 GB |
| Reverb-TTS / VoxMel 0.6B | 七语言零样本克隆 / 中英合成与克隆 | 模型中心下载 |
| GigaEdge TTS、kale-tts-1（Nano / Tiny）、PocketTTS Small（18M / 7M）、tiny-voca | 俄语、英语等轻量合成 | 模型中心下载；GigaEdge 与 PocketTTS Small 支持 24 kHz 流式 |
| Edda ASR、Fluid Speech Pro（含 Clean 净文本版）、Granite Speech 5.0 2B、Haas-ja、Phonon-2 | 丹麦语、25 种欧洲语言、英法德西葡日、日语、英语（热词）识别 | 模型中心下载 |
| LFM D1-Omni 2B | 语音理解：对音频内容提问并返回文字答案、分类评分 | 模型中心下载 |
| SoulX-Singer（SVS / SVC） | 参考音色的歌声合成与歌声转换，中/英/粤 | 模型中心下载；SVS 需上游格式的音素/音符元数据 |
| MuLaCover / MOSS-SoundEffect v2 / Foundation-1 | 参考音频翻唱 / 文字生成音效 / 乐器与循环生成 | 前两者模型中心下载；Foundation-1 需手动转换权重 |
| Dettato / ROSVOT | 多乐器转谱与歌声转谱 | 模型中心下载 |
| Real-time RE-USE / Voice Isolator v1（实时 / 离线） | 因果实时语音增强与 48 kHz 人声隔离 | 模型中心下载 |
| IndexTTS2 分段流式 | 中英声音克隆合成新增流式输出 | 已装用户直接可用；22050 Hz 分段流式 |

上一轮（0.7.6）新增的 LFM3-Audio 2B、Gradium Phonon、Magenta RealTime 2、Earshot VAD、Music Flamingo、Irodori-TTS v4.1 与 Underdog Bark 3.0 均已列入下方分类总表。

### 按用途分类的模型总表

| 类别 | 支持的模型 |
|---|---|
| 语音合成与声音设计 | OmniVoice、Pocket TTS、DotTTS（SOAR / MeanFlow / Edit）、NeuTTS 2E、Qwen3-TTS（0.6B / 1.7B）<br>MioTTS 1.7B、VoxCPM2、VibeVoice 1.5B、IndexTTS2 / IndexTTS2.5、Irodori-TTS（v4.1 MeanFlow / v4 / v3）<br>MOSS-TTS-Local v1.5、MOSS-TTS-Nano 100M、Supertonic 3、Higgs Audio v3 TTS 4B、Fish Audio S2 Pro<br>GLM-TTS、Llama-OuteTTS 1.0 1B、VieNeu-TTS v3 Turbo、Inflect Micro v2、DramaBox<br>Confucius4-TTS、Habibi / F5-TTS、MagpieTTS Multilingual 357M、Chatterbox、MOSS-VoiceGenerator<br>Audio8 TTS Preview 0.6B、AuK、BreezeTTS 2、Chatterbox Turbo、CosyVoice3<br>Echo-TTS、FireRedTTS3、KittenTTS Mini 0.8、Kitten TTS 2、Kokoro 82M<br>KugelAudio-0-Open、Maya1、MiraTTS、MOSS-TTS-v1.5、MOSS-TTSD<br>Piper TTS、sanoTTS Nano、Soprano、Sopro V2 Turbo、VoxCPM1、ZipVoice<br>Fish Audio Drama 3 / Drama3-small、Ming 3.0 TTS 0.5B、Ming 3.0 Audio Tiny、XTTS v2、Voxtral 4B TTS<br>Plapre 3、LFM2.5-Audio（英语 / 日语）、LFM3-Audio 2B、Gradium Phonon 31M、FireRedAudio<br>GigaEdge TTS、kale-tts-1（Nano / Tiny）、M5-TTS 50M、PocketTTS Small（18M / 7M）、Reverb-TTS、VoxMel 0.6B<br>ZONOS2、ZONOS3-Mini、tiny-voca |
| 语音识别与音频理解 | Qwen3-ASR（0.6B / 1.7B）、Citrinet ASR、Nemotron 3.5 ASR 0.6B、Higgs Audio v3 STT、Hviske（v5.3 / v6）<br>VibeVoice ASR、Voxtral Mini 4B Realtime、Fun-ASR-Nano 2512、Parakeet-TDT 0.6B v3、Kroko Community ASR<br>SenseVoice-Small、Audio8-ASR-0.1B、Audio Flamingo 3 / Next、Canary 180M Flash、Cohere Transcribe<br>Confucius4-R2T2、CrisperWhisper 2.0、FireRedAudio、GigaAM ASR、Granite Speech 5.0 470M TurboCTC<br>Index-Echo-S2TT、LFM2.5-Audio（英语 / 日语）、Moonshine Streaming ASR、MOSS-Transcribe-Diarize、Niagara ASR<br>OWSM、OWSM-CTC、SAMSONE、VibeVoice-ASR-BitNet、VibeVoice ASR Streaming<br>Ming 3.0 Audio Tiny、Whistle ASR、LFM3-Audio 2B、Underdog Bark 3.0（Standard / Plus / Pro）、Music Flamingo 2601<br>Edda ASR、Fluid Speech Pro（含 Clean）、Granite Speech 5.0 2B、Haas-ja、Phonon-2、NeMo Conformer-CTC Small<br>Nemotron 3.5 Transcribe 30B、LFM D1-Omni 2B |
| 音乐与音效 | ACE-Step 1.5、Stable Audio 3（Small Music / Small SFX / Medium）、HeartMuLa 3B、MiniMax-H3、MiniMax Music 3<br>ControlFoley、MiDashengLM-Gen、YuE2、Magenta RealTime 2（Small / Base）<br>MuLaCover、MOSS-SoundEffect v2、Foundation-1、SoulX-Singer（SVS 歌声合成） |
| 语音对话 | PersonaPlex、Ming 3.0 Audio Tiny、LFM3-Audio 2B |
| 声音设计 | Qwen3-TTS 1.7B VoiceDesign、Irodori-TTS（v4.1 Small MeanFlow / v4 Small / 600M v3）、MOSS-VoiceGenerator<br>BreezeTTS 2、FireRedAudio、FireRedTTS3、Ming 3.0 TTS 0.5B |
| 语音编辑 | DotTTS Edit、AuK、FireRedAudio、Vevo2 |
| 声音转换与音频编码 | Chatterbox、MeanVC2、Vevo2（语音 / 歌声）、Seed-VC（语音 / 歌声）、RVC、MioCodec<br>Tone Color VC、SoulX-Singer（SVC 歌声转换） |
| 音轨分离 | HTDemucs、BS-RoFormer、Mel-Band RoFormer、HTDemucs 六轨版、SAM Audio、MossFormer2、TF-GridNet |
| 音频增强与修复 | Apollo、AudioSR、RNNoise、DeepFilterNet2、ZipEnhancer、GTCRN（Streaming / DNS3 / VCTK）、FlashSR、RE-USE、Sidon v0.1<br>UniverSR、Real-time RE-USE（因果实时增强）、Voice Isolator v1（实时 / 离线人声隔离） |
| 语音检测与对话结束判断 | Silero VAD、MarbleNet VAD、PulseVAD、FireRed VAD / Stream-VAD、Earshot VAD、Smart Turn v3.2 |
| 声音分类 | AST AudioSet、CED（Base / Mini / Small / Tiny） |
| 唤醒词检测 | microWakeWord、OpenWakeWord、Sherpa Zipformer KWS（中文 / 英文） |
| 说话人分离 | Sortformer Diarization 4spk、Nemotron 3 Diarization、Sortformer Diarization v2.1 |
| 字幕与文本对齐 | Qwen3 Forced Aligner、MMS-300M Forced Aligner、CrisperWhisper 2.0 |
| 音乐转谱 | MuScriptor Small、SheetSage2、Dettato（多乐器）、ROSVOT（歌声） |

在 **模型中心** 选择并下载模型。声音分类和唤醒词检测位于 **音频工具**。MiraTTS、Sortformer Diarization v2.1、Underdog Bark 3.0、NeMo Conformer-CTC Small 和 Foundation-1 的权重需要手动安装；Underdog Bark、NeMo Conformer-CTC 和 Foundation-1 使用转换后的 GGUF。Earshot VAD 和 VibeVoice-ASR-BitNet 使用 CPU，其他模型的后端支持以具体模型为准。LFM3-Audio 支持离线识别、流式合成和语音回复，语音回复在问题输入结束后开始。Nemotron 3.5 Transcribe 30B 可开启专家磁盘卸载，在 8 GB 显存设备上运行。

## 致谢

Aixora Audio 的音频推理后端基于 [audio.cpp](https://github.com/0xShug0/audio.cpp)。感谢 ShugoAI LLC 与上游贡献者；本项目提供 Aixora Audio 工作空间、场景应用、Windows 启动和整合包更新。

代码许可见 [LICENSE](LICENSE)。
