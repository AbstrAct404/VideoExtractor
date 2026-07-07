# 视频源信息提取工具

基于 `ffprobe` 的视频信息提取工具集，提供 **Streamlit 网页**、**CLI**、**Python API**、**批量扫描** 四种使用方式。

---

## 环境要求

| 依赖 | 版本 | 安装方式 |
|------|------|---------|
| Python | 3.7+ | — |
| ffmpeg（含 ffprobe） | 任意 | `brew install ffmpeg`（macOS）/ `apt install ffmpeg`（Linux）|
| openpyxl | 任意 | `pip install openpyxl`（Excel 导出）|
| streamlit | 1.x | `pip install streamlit`（网页界面）|
| pandas | 任意 | `pip install pandas`（网页界面数据处理）|
| openai | 任意 | `pip install openai`（百炼 API 调用）|

---

## 快速开始

### 1. Streamlit 网页界面（推荐）

```bash
cd video_extractor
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
- 导出文件自动编号（`视频信息汇总(1).xlsx`），不覆盖历史文件

### 2. 百炼 API 场景分析脚本

```bash
export DASHSCOPE_API_KEY="sk-你的key"
python3 scriptgenerator.py
```

- 输入视频剧情描述，调用百炼 API（Qwen 系列模型）输出结构化场景分析（JSON）
- 自动对比 `qwen-plus` 和 `qwen-max` 输出质量
- 结果保存为 `video_script_output_{model}.json`

### 3. CLI 命令行

```bash
cd video_extractor
python3 video_info.py video.mp4          # 可读格式
python3 video_info.py video.mp4 --json   # JSON 格式
python3 video_info.py v1.mp4 v2.mov      # 多文件
python3 video_info.py video.mp4 --ffprobe /opt/homebrew/bin/ffprobe  # 指定 ffprobe 路径
```

### 4. 批量扫描 + Excel 导出（Python API）

```python
from batch_video_info import batch_extract, export_excel, export_csv

results = batch_extract("/path/to/videos", recursive=True)
export_excel(results, "视频信息汇总.xlsx")
export_csv(results, "视频信息汇总.csv")
```

---

## 项目结构

```
video/
├── scriptgenerator.py           # 百炼API场景分析脚本（qwen-plus vs qwen-max）
├── video_extractor/             # 视频信息提取工具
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
| `file_name` | str | 文件名 |
| `file_size` | int | 文件大小（字节）|
| `file_size_human` | str | 人类可读大小 |
| `duration` | float | 时长（秒）|
| `duration_human` | str | HH:MM:SS.mmm |
| `format_name` | str | 容器格式（如 mov,mp4）|
| `format_long_name` | str | 容器格式说明 |
| `overall_bit_rate` | str | 总码率（bps）|
| `video_streams` | list | 视频流列表 |
| `audio_streams` | list | 音频流列表 |

### VideoStreamInfo

| 字段 | 类型 | 说明 |
|------|------|------|
| `codec_name` | str | 编码（h264/hevc/vp9/av1）|
| `codec_long_name` | str | 编码全称 |
| `width` / `height` | int | 分辨率 |
| `frame_rate` | str | 帧率原始值（如 30/1）|
| `frame_rate_float` | float | 帧率（如 29.97）|
| `pix_fmt` | str | 像素格式（yuv420p 等）|
| `profile` | str | 编码 Profile |
| `bit_rate` | str | 码率（bps）|
| `color_space` | str | 色彩空间 |
| `color_transfer` | str | 色彩传递 |
| `color_primaries` | str | 色彩基色 |

### AudioStreamInfo

| 字段 | 类型 | 说明 |
|------|------|------|
| `codec_name` | str | 编码（aac/mp3/opus）|
| `codec_long_name` | str | 编码全称 |
| `sample_rate` | str | 采样率（Hz）|
| `channels` | int | 声道数 |
| `channel_layout` | str | 声道布局（stereo/5.1）|
| `bit_rate` | str | 码率（bps）|
| `sample_fmt` | str | 采样格式 |

---

## 支持格式

`mp4` `mov` `mkv` `avi` `flv` `wmv` `webm` `ts` `m4v` `3gp` `mpg` `mpeg` `vob` `mts` `m2ts` `rmvb` `rm` `asf` `divx` `f4v`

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

**Q: 百炼 API 调用失败**
```bash
# 确认环境变量已设置
echo $DASHSCOPE_API_KEY
# 应为 sk- 开头
```
