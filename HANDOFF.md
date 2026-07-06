# 项目交接文档 — 视频信息提取工具

> 最后更新：2026-07-06

---

## 项目概述

阿里云智能西区 SA 实习生考核项目（AIGC 视频创作方向），W1 Day3 任务产出。
基于 ffprobe 构建的视频元信息提取工具集，支持 CLI / Python API / 批量扫描 / Streamlit 网页四种使用方式。

---

## 当前状态

| 模块 | 状态 | 说明 |
|------|------|------|
| `video_info.py` | ✅ 完成 | 单文件提取，CLI + API，数据类封装 |
| `batch_video_info.py` | ✅ 完成 | 文件夹扫描、批量提取、Excel/CSV 导出 |
| `app.py` | ✅ 完成 | Streamlit 网页界面，左上传/右操作分栏 |
| `example.py` | ✅ 完成 | API 调用示例 |
| 测试素材 | ✅ 完成 | assets/ 下 4 个不同规格视频 |
| README | ✅ 完成 | 精简版文档 |

---

## 技术栈

- **Python 3.7+**（标准库为主，无重型依赖）
- **ffprobe**（ffmpeg 套件，视频元数据提取核心）
- **openpyxl**（Excel 导出，带样式/冻结/筛选）
- **Streamlit 1.x**（网页界面）
- **macOS** 开发环境，osascript 调用系统文件夹选择器

---

## 架构说明

### app.py 交互流程

```
左侧边栏（上传区）         右侧主内容区
┌─────────────────┐     ┌──────────────────────────┐
│ 路径输入         │     │ 阶段0：空状态引导          │
│ 拖拽上传         │────▶│ 阶段1：文件列表+勾选+提取   │
│ 文件夹选择器     │     │ 阶段2：结果展示+导出+返回   │
│ 追加模式开关     │     └──────────────────────────┘
└─────────────────┘
```

- 左侧始终负责导入，右侧负责勾选/提取/结果
- 结果页有「返回文件列表」按钮，带保存确认弹窗
- 左侧可随时追加新文件

### 关键设计决策

1. **Streamlit session_state 管理**：用 `on_click` / `on_change` 回调修改 widget 绑定的 key，避免 `StreamlitAPIException`
2. **文件选择器**：macOS 上用 `osascript` 调用 Finder 原生选择对话框，避免 tkinter 线程崩溃
3. **ffprobe 调用**：通过 `subprocess` + JSON 输出解析，不依赖第三方 SDK

---

## 已知限制 / 待优化

1. **无持久化**：刷新页面后 session_state 丢失，文件列表和结果不保留
2. **无进度中断**：批量提取过程中无法取消
3. **大文件夹性能**：数千文件时扫描阶段可能较慢，可加并行提取
4. **Windows 兼容性**：文件夹选择器依赖 osascript（macOS only），Windows 需替换为 tkinter 或其他方案

---

## Git 历史

```
aeab5f5  Added drag and folder selection functionalities for streamlit page
643798b  Now support streamlit
3045a05  feat: Day3 批量视频信息统计平台
cf50c97  Added a readme file
622849a  Ignore video assets
8d0abe0  Initial commit
```

---

## 启动命令

```bash
# 网页界面
streamlit run app.py

# CLI 单文件
python3 video_info.py assets/test_video.mp4

# CLI JSON
python3 video_info.py assets/test_video.mp4 --json

# 批量提取（Python）
python3 -c "
from batch_video_info import batch_extract, export_excel
results = batch_extract('assets')
export_excel(results, 'exports/汇总.xlsx')
print('Done:', len(results), 'files')
"
```

---

## 考核进度

| 周次 | 任务 | 状态 |
|------|------|------|
| W1 Day1 | 环境搭建 + Vibe Coding 体验 | ✅ |
| W1 Day2 | 百炼平台 + DashScope API + Prompt 工程 | ✅ |
| W1 Day3 | 批量视频统计 + Streamlit 网页化 | ✅ 本文件 |
| W1 Day4-5 | Vibe Coding 进阶，完整小项目 | 待完成 |
| W2 | 视频创作专业阶段（Skills 体系） | 待完成 |
| W3 | 视频打标项目实战 | 待完成 |
| W4 | 毕业考核：前贴视频独立交付 | 待完成 |
