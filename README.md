# 视频源信息提取工具

基于 `ffprobe` 的视频信息提取工具集，提供 **CLI**、**Python API**、**批量扫描**、**Streamlit 网页** 四种使用方式。

---

## 环境要求

| 依赖 | 版本 | 安装方式 |
|------|------|---------|
| Python | 3.7+ | — |
| ffmpeg（含 ffprobe） | 任意 | `brew install ffmpeg`（macOS）/ `apt install ffmpeg`（Linux）|
| openpyxl | 任意 | `pip install openpyxl`（Excel 导出）|
| streamlit | 1.x | `pip install streamlit`（网页界面）|

---

## 快速开始

### 1. Streamlit 网页界面（推荐）

```bash
streamlit run app.py
```

浏览器打开 `http://localhost:8501`：

1. **左侧**：通过路径输入 / 拖拽上传 / 文件夹选择器导入视频文件
2. **右侧 - 文件列表**：勾选需要处理的文件，点击「提取所选文件」
3. **右侧 - 结果页**：查看统计概览、详细表格、单文件详情，导出 Excel/CSV
4. 左侧可随时追加新文件；结果页有「返回文件列表」按钮（带保存确认）

### 2. CLI 命令行

```bash
# 可读格式输出
python3 video_info.py video.mp4

# JSON 格式
python3 video_info.py video.mp4 --json

# 多文件
python3 video_info.py v1.mp4 v2.mov v3.avi
```

### 3. 批量扫描 + Excel 导出（Python API）

```python
from batch_video_info import batch_extract, export_excel

results = batch_extract("/path/to/videos", recursive=True)
export_excel(results, "视频信息汇总.xlsx")
```

---

## 项目结构

```
Video/
├── video_info.py          # 核心：单文件视频信息提取（CLI + API）
├── batch_video_info.py    # 批量扫描文件夹 + Excel/CSV 导出
├── app.py                 # Streamlit 网页界面
├── example.py             # Python API 调用示例
├── exports/               # 导出的 Excel/CSV 文件（gitignore）
└── assets/                # 测试视频素材
```

---

## 数据结构

### VideoInfo

| 字段 | 类型 | 说明 |
|------|------|------|
| `file_path` | str | 文件绝对路径 |
| `duration` | float | 时长（秒）|
| `duration_human` | str | HH:MM:SS.mmm |
| `file_size_human` | str | 人类可读大小 |
| `format_name` | str | 容器格式 |
| `video_streams` | list | 视频流列表 |
| `audio_streams` | list | 音频流列表 |

### VideoStreamInfo

| 字段 | 类型 | 说明 |
|------|------|------|
| `codec_name` | str | 编码（h264/hevc/vp9/av1）|
| `width` / `height` | int | 分辨率 |
| `frame_rate_float` | float | 帧率（如 29.97）|
| `pix_fmt` | str | 像素格式（yuv420p 等）|
| `profile` | str | 编码 Profile |
| `color_space` | str | 色彩空间 |

---

## 支持格式

`mp4` `mov` `mkv` `avi` `flv` `wmv` `webm` `ts` `m4v` `3gp` `mpg` `mpeg` `vob` `mts` `rmvb`

---

## 常见问题

**Q: 提示 `未找到 ffprobe`**
```bash
brew install ffmpeg   # macOS
sudo apt install ffmpeg  # Linux
```

**Q: ffprobe 不在 PATH 中**
```bash
python3 video_info.py video.mp4 --ffprobe /opt/homebrew/bin/ffprobe
```
# 视频源信息提取工具

基于 `ffprobe` 的轻量级视频信息提取工具，支持提取时长、分辨率、帧率、编码格式、码率、色彩空间等完整元数据。提供 **CLI 单文件提取**、**批量扫描 + Excel 导出**、**Streamlit 网页界面** 三种使用方式。

---

## 环境要求

| 依赖 | 版本 | 安装方式 |
|------|------|---------|
| Python | 3.7+ | — |
| ffmpeg（含 ffprobe） | 任意 | `brew install ffmpeg`（macOS）/ `apt install ffmpeg`（Linux）|
| openpyxl | 任意 | `pip install openpyxl`（批量导出 Excel 时需要）|
| streamlit | 1.x | `pip install streamlit`（网页界面时需要）|

> 单文件 CLI 模式无需额外 pip 依赖，仅使用 Python 标准库。

---

## 快速开始

### 1. CLI 单文件提取

```bash
# 基本用法：可读格式输出
python3 video_info.py assets/video.mp4

# JSON 格式输出（适合程序消费）
python3 video_info.py assets/video.mp4 --json

# 批量处理多个文件
python3 video_info.py assets/video1.mp4 assets/video2.mov assets/video3.avi

# 指定 ffprobe 路径（非标准安装位置时使用）
python3 video_info.py assets/video.mp4 --ffprobe /usr/local/bin/ffprobe
```

#### CLI 参数

```
python3 video_info.py [-h] [--json] [--ffprobe PATH] files [files ...]

位置参数:
  files             视频文件路径（支持多个）

可选参数:
  -h, --help        显示帮助信息
  --json            以 JSON 格式输出（默认人类可读格式）
  --ffprobe PATH    ffprobe 可执行文件路径（默认使用 PATH 中的 ffprobe）
```

### 2. 批量扫描 + Excel 导出（Python API）

```python
from batch_video_info import batch_extract, export_excel

# 扫描整个文件夹，递归提取所有视频信息
results = batch_extract("/path/to/video/folder", recursive=True)

# 打印汇总
for r in results:
    print(f"{r['文件名']:25s} | {r['分辨率']:12s} | {r['帧率(fps)']} fps")

# 导出 Excel（带表头样式、冻结首行、自动筛选）
export_excel(results, "视频信息汇总.xlsx")

# 导出 CSV
from batch_video_info import export_csv
export_csv(results, "视频信息汇总.csv")
```

### 3. Streamlit 网页界面

```bash
# 一键启动
streamlit run app.py
```

打开 `http://localhost:8501` 后即可使用：

1. 左侧栏输入视频文件夹路径
2. 点击「开始扫描」→ 进度条实时显示提取进度
3. 查看统计概览卡片（总数 / 总时长 / 最常见分辨率）
4. 在可交互表格中搜索、排序
5. 点击「导出 Excel / CSV」下载汇总文件
6. 展开单文件详情查看完整视频流 / 音频流信息

---

## 输出示例

```
============================================================
  视频源信息: test_video.mp4
============================================================

📁 文件信息
  路径:       /path/to/test_video.mp4
  大小:       146.75 KB (150,275 bytes)
  容器格式:   mov,mp4,m4a,3gp,3g2,mj2 (QuickTime / MOV)
  时长:       00:00:05.000 (5.000s)
  总码率:     240 Kbps

🎬 视频流 #0
  编码格式:   h264 (H.264 / AVC / MPEG-4 AVC / MPEG-4 part 10)
  分辨率:     1920x1080
  帧率:       30.00 fps (30/1)
  像素格式:   yuv420p
  Profile:    High
  码率:       160 Kbps

🔊 音频流 #1
  编码格式:   aac (AAC (Advanced Audio Coding))
  采样率:     44100 Hz
  声道数:     2
  声道布局:   stereo
  码率:       69 Kbps
  采样格式:   fltp
```

---

## Python API 使用

### 基本调用

```python
from video_info import VideoInfoExtractor

extractor = VideoInfoExtractor()
info = extractor.extract("assets/video.mp4")

# 文件基础信息
print(info.file_name)        # 文件名
print(info.duration)         # 时长（秒，float）
print(info.duration_human)   # 时长（HH:MM:SS.mmm 格式）
print(info.file_size_human)  # 文件大小（人类可读）
print(info.format_name)      # 容器格式（如 mov,mp4）
```

### 视频流信息

```python
for vs in info.video_streams:
    print(vs.codec_name)          # 编码简称，如 h264 / hevc
    print(vs.codec_long_name)     # 编码全名
    print(vs.width, vs.height)    # 分辨率
    print(vs.frame_rate_float)    # 帧率（float，如 29.97）
    print(vs.frame_rate)          # 帧率原始字符串（如 "30000/1001"）
    print(vs.pix_fmt)             # 像素格式（如 yuv420p）
    print(vs.profile)             # Profile（如 High / Main）
    print(vs.bit_rate)            # 码率（bps 字符串）
    print(vs.color_space)         # 色彩空间（如 bt709）
    print(vs.color_transfer)      # 色彩传递（如 bt709）
    print(vs.color_primaries)     # 色彩基色（如 bt709）
```

### 音频流信息

```python
for aus in info.audio_streams:
    print(aus.codec_name)       # 编码简称，如 aac / mp3
    print(aus.sample_rate)      # 采样率（如 "44100"）
    print(aus.channels)         # 声道数（如 2）
    print(aus.channel_layout)   # 声道布局（如 stereo / 5.1）
    print(aus.bit_rate)         # 码率
    print(aus.sample_fmt)       # 采样格式（如 fltp / s16p）
```

### JSON / dict 输出

```python
# 转为 Python 字典
data = extractor.to_dict(info)

# 转为 JSON 字符串
json_str = extractor.to_json(info)

# 格式化打印（带 emoji 的可读输出）
extractor.print_info(info)
```

### 指定 ffprobe 路径

```python
extractor = VideoInfoExtractor(ffprobe_path="/opt/homebrew/bin/ffprobe")
```

---

## 数据结构说明

### `VideoInfo`

| 字段 | 类型 | 说明 |
|------|------|------|
| `file_path` | str | 文件绝对路径 |
| `file_name` | str | 文件名 |
| `file_size` | int | 文件大小（字节）|
| `file_size_human` | str | 文件大小（人类可读，如 "1.23 GB"）|
| `duration` | float | 时长（秒）|
| `duration_human` | str | 时长（HH:MM:SS.mmm）|
| `format_name` | str | 容器格式短名（如 "mov,mp4,m4a,3gp,3g2,mj2"）|
| `format_long_name` | str | 容器格式全名 |
| `overall_bit_rate` | str \| None | 总码率（bps）|
| `video_streams` | list[VideoStreamInfo] | 视频流列表 |
| `audio_streams` | list[AudioStreamInfo] | 音频流列表 |

### `VideoStreamInfo`

| 字段 | 类型 | 说明 |
|------|------|------|
| `index` | int | 流索引 |
| `codec_name` | str | 编码简称（h264 / hevc / vp9 / av1）|
| `codec_long_name` | str | 编码全名 |
| `width` | int | 宽度（px）|
| `height` | int | 高度（px）|
| `frame_rate` | str | 帧率原始值（如 "30/1"）|
| `frame_rate_float` | float | 帧率浮点数（如 30.0）|
| `pix_fmt` | str | 像素格式（yuv420p / yuv444p 等）|
| `bit_rate` | str \| None | 码率（bps）|
| `profile` | str \| None | 编码 Profile |
| `color_space` | str \| None | 色彩空间 |
| `color_transfer` | str \| None | 色彩传递函数 |
| `color_primaries` | str \| None | 色彩基色 |

### `AudioStreamInfo`

| 字段 | 类型 | 说明 |
|------|------|------|
| `index` | int | 流索引 |
| `codec_name` | str | 编码简称（aac / mp3 / opus）|
| `codec_long_name` | str | 编码全名 |
| `sample_rate` | str | 采样率（Hz）|
| `channels` | int | 声道数 |
| `channel_layout` | str \| None | 声道布局（mono / stereo / 5.1）|
| `bit_rate` | str \| None | 码率（bps）|
| `sample_fmt` | str \| None | 采样格式（fltp / s16p 等）|

---

## 支持的视频格式

支持所有 ffprobe 可识别的格式，包括但不限于：

`mp4` · `mov` · `mkv` · `avi` · `flv` · `wmv` · `webm` · `ts` · `m4v` · `3gp` · `mpg` · `mpeg`

---

## 项目文件结构

```
Video/
├── video_info.py          # 核心：单文件视频信息提取（CLI + Python API）
├── batch_video_info.py    # 批量扫描文件夹 + Excel/CSV 导出
├── app.py                 # Streamlit 网页界面
├── example.py             # Python API 调用示例
└── assets/                # 测试素材目录
    ├── test_video.mp4
    ├── sample_720p.mp4
    ├── sample_4k.mp4
    └── sample_mandelbrot.mkv
```

---

## 常见问题

**Q: 提示 `未找到 ffprobe`**
```bash
# macOS
brew install ffmpeg

# Linux (Ubuntu/Debian)
sudo apt install ffmpeg

# 确认安装
ffprobe -version
```

**Q: ffprobe 不在 PATH 中**
```bash
# 查找 ffprobe 路径
which ffprobe
# 或
find /opt/homebrew -name ffprobe 2>/dev/null

# 通过参数指定路径
python3 video_info.py assets/video.mp4 --ffprobe /opt/homebrew/bin/ffprobe
```

**Q: 如何处理异常文件**

工具会抛出以下异常，调用时需捕获：
- `FileNotFoundError`：文件不存在
- `RuntimeError`：ffprobe 执行失败或不可用
# 视频源信息提取工具

基于 `ffprobe` 的轻量级视频信息提取工具，支持提取时长、分辨率、帧率、编码格式、码率、色彩空间等完整元数据，提供命令行与 Python API 两种使用方式。

---

## 环境要求

| 依赖 | 版本 | 安装方式 |
|------|------|---------|
| Python | 3.7+ | — |
| ffmpeg（含 ffprobe） | 任意 | `brew install ffmpeg`（macOS）/ `apt install ffmpeg`（Linux）|

> 无需额外 pip 依赖，工具仅使用 Python 标准库。

---

## 快速开始

### 命令行使用

```bash
# 基本用法：可读格式输出
python3 video_info.py assets/video.mp4

# JSON 格式输出（适合程序消费）
python3 video_info.py assets/video.mp4 --json

# 批量处理多个文件
python3 video_info.py assets/video1.mp4 assets/video2.mov assets/video3.avi

# 指定 ffprobe 路径（非标准安装位置时使用）
python3 video_info.py assets/video.mp4 --ffprobe /usr/local/bin/ffprobe
```

### 输出示例

```
============================================================
  视频源信息: test_video.mp4
============================================================

📁 文件信息
  路径:       /path/to/test_video.mp4
  大小:       146.75 KB (150,275 bytes)
  容器格式:   mov,mp4,m4a,3gp,3g2,mj2 (QuickTime / MOV)
  时长:       00:00:05.000 (5.000s)
  总码率:     240 Kbps

🎬 视频流 #0
  编码格式:   h264 (H.264 / AVC / MPEG-4 AVC / MPEG-4 part 10)
  分辨率:     1920x1080
  帧率:       30.00 fps (30/1)
  像素格式:   yuv420p
  Profile:    High
  码率:       160 Kbps

🔊 音频流 #1
  编码格式:   aac (AAC (Advanced Audio Coding))
  采样率:     44100 Hz
  声道数:     2
  声道布局:   stereo
  码率:       69 Kbps
  采样格式:   fltp
```

---

## Python API 使用

### 基本调用

```python
from video_info import VideoInfoExtractor

extractor = VideoInfoExtractor()
info = extractor.extract("video.mp4")

# 文件基础信息
print(info.file_name)        # 文件名
print(info.duration)         # 时长（秒，float）
print(info.duration_human)   # 时长（HH:MM:SS.mmm 格式）
print(info.file_size_human)  # 文件大小（人类可读）
print(info.format_name)      # 容器格式（如 mov,mp4）
```

### 视频流信息

```python
for vs in info.video_streams:
    print(vs.codec_name)          # 编码简称，如 h264 / hevc
    print(vs.codec_long_name)     # 编码全名
    print(vs.width, vs.height)    # 分辨率
    print(vs.frame_rate_float)    # 帧率（float，如 29.97）
    print(vs.frame_rate)          # 帧率原始字符串（如 "30000/1001"）
    print(vs.pix_fmt)             # 像素格式（如 yuv420p）
    print(vs.profile)             # Profile（如 High / Main）
    print(vs.bit_rate)            # 码率（bps 字符串）
    print(vs.color_space)         # 色彩空间（如 bt709）
    print(vs.color_transfer)      # 色彩传递（如 bt709）
    print(vs.color_primaries)     # 色彩基色（如 bt709）
```

### 音频流信息

```python
for aus in info.audio_streams:
    print(aus.codec_name)       # 编码简称，如 aac / mp3
    print(aus.sample_rate)      # 采样率（如 "44100"）
    print(aus.channels)         # 声道数（如 2）
    print(aus.channel_layout)   # 声道布局（如 stereo / 5.1）
    print(aus.bit_rate)         # 码率
    print(aus.sample_fmt)       # 采样格式（如 fltp / s16p）
```

### JSON / dict 输出

```python
# 转为 Python 字典
data = extractor.to_dict(info)

# 转为 JSON 字符串
json_str = extractor.to_json(info)

# 格式化打印（带 emoji 的可读输出）
extractor.print_info(info)
```

### 指定 ffprobe 路径

```python
extractor = VideoInfoExtractor(ffprobe_path="/opt/homebrew/bin/ffprobe")
```

---

## 数据结构说明

### `VideoInfo`

| 字段 | 类型 | 说明 |
|------|------|------|
| `file_path` | str | 文件绝对路径 |
| `file_name` | str | 文件名 |
| `file_size` | int | 文件大小（字节）|
| `file_size_human` | str | 文件大小（人类可读，如 "1.23 GB"）|
| `duration` | float | 时长（秒）|
| `duration_human` | str | 时长（HH:MM:SS.mmm）|
| `format_name` | str | 容器格式短名（如 "mov,mp4,m4a,3gp,3g2,mj2"）|
| `format_long_name` | str | 容器格式全名 |
| `overall_bit_rate` | str \| None | 总码率（bps）|
| `video_streams` | list[VideoStreamInfo] | 视频流列表 |
| `audio_streams` | list[AudioStreamInfo] | 音频流列表 |

### `VideoStreamInfo`

| 字段 | 类型 | 说明 |
|------|------|------|
| `index` | int | 流索引 |
| `codec_name` | str | 编码简称（h264 / hevc / vp9 / av1）|
| `codec_long_name` | str | 编码全名 |
| `width` | int | 宽度（px）|
| `height` | int | 高度（px）|
| `frame_rate` | str | 帧率原始值（如 "30/1"）|
| `frame_rate_float` | float | 帧率浮点数（如 30.0）|
| `pix_fmt` | str | 像素格式（yuv420p / yuv444p 等）|
| `bit_rate` | str \| None | 码率（bps）|
| `profile` | str \| None | 编码 Profile |
| `color_space` | str \| None | 色彩空间 |
| `color_transfer` | str \| None | 色彩传递函数 |
| `color_primaries` | str \| None | 色彩基色 |

### `AudioStreamInfo`

| 字段 | 类型 | 说明 |
|------|------|------|
| `index` | int | 流索引 |
| `codec_name` | str | 编码简称（aac / mp3 / opus）|
| `codec_long_name` | str | 编码全名 |
| `sample_rate` | str | 采样率（Hz）|
| `channels` | int | 声道数 |
| `channel_layout` | str \| None | 声道布局（mono / stereo / 5.1）|
| `bit_rate` | str \| None | 码率（bps）|
| `sample_fmt` | str \| None | 采样格式（fltp / s16p 等）|

---

## CLI 参数

```
python video_info.py [-h] [--json] [--ffprobe PATH] files [files ...]

位置参数:
  files             视频文件路径（支持多个）

可选参数:
  -h, --help        显示帮助信息
  --json            以 JSON 格式输出（默认人类可读格式）
  --ffprobe PATH    ffprobe 可执行文件路径（默认使用 PATH 中的 ffprobe）
```

---

## 支持的视频格式

支持所有 ffprobe 可识别的格式，包括但不限于：

`mp4` · `mov` · `mkv` · `avi` · `flv` · `wmv` · `webm` · `ts` · `m4v` · `3gp` · `mpg` · `mpeg`

---

## 项目文件结构

```
Video/
├── video_info.py     # 核心工具模块
├── example.py        # Python API 调用示例
└── assets/           # 测试素材目录
```

---

## 常见问题

**Q: 提示 `未找到 ffprobe`**
```bash
# macOS
brew install ffmpeg

# Linux (Ubuntu/Debian)
sudo apt install ffmpeg

# 确认安装
ffprobe -version
```

**Q: ffprobe 不在 PATH 中**
```bash
# 查找 ffprobe 路径
which ffprobe
# 或
find /opt/homebrew -name ffprobe 2>/dev/null

# 通过参数指定路径
python video_info.py video.mp4 --ffprobe /opt/homebrew/bin/ffprobe
```

**Q: 如何处理异常文件**

工具会抛出以下异常，调用时需捕获：
- `FileNotFoundError`：文件不存在
- `RuntimeError`：ffprobe 执行失败或不可用
