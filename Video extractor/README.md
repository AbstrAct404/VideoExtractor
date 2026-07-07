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
| openai | 任意 | `pip install openai`（百炼 API 调用）|

---

## 快速开始

### 1. Streamlit 网页界面（推荐）

```bash
cd "Video extractor"
streamlit run app.py
```

浏览器打开 `http://localhost:8501`：

**左侧边栏（上传区）**
- 三种导入方式：路径输入 / 拖拽上传 / macOS 原生文件夹选择器
- 支持「追加到已有列表」模式，随时添加新文件

**右侧主内容区（三阶段交互）**
1. **空状态**：引导用户导入文件
2. **文件列表**：带勾选的表格 + 全选/全不选 + 提取按钮
3. **结果展示**：统计概览、详细表格、单文件详情、Excel/CSV 导出

**交互特性**
- 左侧上传组件中点 × 删除文件，右侧表格同步移除
- 同名文件上传去重，不会重复添加
- 结果页有「返回文件列表」按钮，带保存确认弹窗
- 保存后返回文件列表时显示路径通知（可关闭）
- 导出文件自动编号（`视频信息汇总(1).xlsx`），不覆盖历史文件

### 2. 百炼 API 场景分析脚本

```bash
export DASHSCOPE_API_KEY="sk-你的key"
python3 scriptgenerator.py
```

- 输入视频剧情描述，调用 Qwen3.7 系列模型输出结构化场景分析（JSON）
- 自动对比 `qwen-plus` 和 `qwen-max` 输出质量

### 3. CLI 命令行

```bash
cd "Video extractor"
python3 video_info.py video.mp4          # 可读格式
python3 video_info.py video.mp4 --json   # JSON 格式
```

### 4. 批量扫描 + Excel 导出（Python API）

```python
from batch_video_info import batch_extract, export_excel

results = batch_extract("/path/to/videos", recursive=True)
export_excel(results, "视频信息汇总.xlsx")
```

---

## 项目结构

```
Video/
├── scriptgenerator.py           # Day4: 百炼API场景分析脚本（qwen-plus vs qwen-max）
├── Video extractor/             # Day3: 视频信息提取工具（Streamlit 网页）
│   ├── video_info.py            #   核心：单文件视频信息提取（CLI + API）
│   ├── batch_video_info.py      #   批量扫描文件夹 + Excel/CSV 导出
│   ├── app.py                   #   Streamlit 网页界面
│   ├── example.py               #   Python API 调用示例
│   ├── exports/                 #   导出的 Excel/CSV 文件（gitignore）
│   └── assets/                  #   测试视频素材
└── .gitignore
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

### AudioStreamInfo

| 字段 | 类型 | 说明 |
|------|------|------|
| `codec_name` | str | 编码（aac/mp3/opus）|
| `sample_rate` | str | 采样率（Hz）|
| `channels` | int | 声道数 |
| `channel_layout` | str | 声道布局（stereo/5.1）|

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

**Q: macOS 文件夹选择器不弹到最前**
已修复，AppleScript 中会先 `activate` Finder 再弹出对话框。

**Q: 百炼 API 调用失败**
```bash
# 确认环境变量已设置
echo $DASHSCOPE_API_KEY
# 应为 sk- 开头
```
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

**左侧边栏（上传区）**
- 三种导入方式：路径输入 / 拖拽上传 / macOS 原生文件夹选择器
- 支持「追加到已有列表」模式，随时添加新文件

**右侧主内容区（三阶段交互）**
1. **空状态**：引导用户导入文件
2. **文件列表**：带勾选的表格 + 全选/全不选 + 提取按钮
3. **结果展示**：统计概览、详细表格、单文件详情、Excel/CSV 导出

**交互特性**
- 左侧上传组件中点 × 删除文件，右侧表格同步移除
- 同名文件上传去重，不会重复添加
- 结果页有「返回文件列表」按钮，带保存确认弹窗
- 保存后返回文件列表时显示路径通知（可关闭）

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

### AudioStreamInfo

| 字段 | 类型 | 说明 |
|------|------|------|
| `codec_name` | str | 编码（aac/mp3/opus）|
| `sample_rate` | str | 采样率（Hz）|
| `channels` | int | 声道数 |
| `channel_layout` | str | 声道布局（stereo/5.1）|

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

**Q: macOS 文件夹选择器不弹到最前**
已修复，AppleScript 中会先 `activate` Finder 再弹出对话框。
