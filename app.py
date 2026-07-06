#!/usr/bin/env python3
"""
视频信息批量统计平台 — Streamlit Web App
支持：路径输入 / 拖拽上传 / 系统文件夹选择器 → 勾选文件 → 提取 → 导出
"""

import streamlit as st
import pandas as pd
import os
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path

from batch_video_info import (
    find_videos,
    export_excel,
    export_csv,
    _info_to_row,
    VIDEO_EXTENSIONS,
)
from video_info import VideoInfoExtractor

# app.py 所在目录，作为文件夹选择器默认路径
APP_DIR = os.path.dirname(os.path.abspath(__file__))

# ─────────────────────────────────────────
# 页面配置
# ─────────────────────────────────────────
st.set_page_config(
    page_title="视频信息批量统计",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .stMetric .metric-container { background: #f0f2f6; border-radius: 8px; padding: 10px; }
    .block-container { padding-top: 1.5rem; }
    div[data-testid="stHorizontalBlock"] > div { padding: 0 0.5rem; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────
# Session State 初始化
# ─────────────────────────────────────────
_DEFAULTS = {
    "results": None,
    "discovered": [],
    "uploaded_tmp": None,
    "_do_extract": False,
    "_prev_upload_names": [],
}
for k, v in _DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ─────────────────────────────────────────
# 工具函数
# ─────────────────────────────────────────
def reset_all():
    """清空所有状态"""
    st.session_state.results = None
    st.session_state.discovered = []
    st.session_state._do_extract = False
    if st.session_state.uploaded_tmp and os.path.isdir(st.session_state.uploaded_tmp):
        shutil.rmtree(st.session_state.uploaded_tmp, ignore_errors=True)
    st.session_state.uploaded_tmp = None
    for key in list(st.session_state.keys()):
        if key.startswith("chk_"):
            del st.session_state[key]


def init_checkboxes(paths: list[str]):
    """初始化勾选状态（默认全选）"""
    for key in list(st.session_state.keys()):
        if key.startswith("chk_"):
            del st.session_state[key]
    for p in paths:
        st.session_state[f"chk_{p}"] = True


def get_selected() -> list[str]:
    """获取当前勾选的文件路径"""
    return [p for p in st.session_state.discovered if st.session_state.get(f"chk_{p}", False)]


def do_scan_folder(folder: str, recursive: bool) -> bool:
    """扫描文件夹，结果写入 session_state，返回是否成功"""
    folder = os.path.expanduser(folder)
    if not os.path.isdir(folder):
        st.error(f"路径不存在或不是文件夹：{folder}")
        return False
    paths = find_videos(folder, recursive=recursive)
    if not paths:
        st.warning(f"在 `{folder}` 中未找到任何视频文件")
        return False
    reset_all()
    st.session_state.discovered = paths
    init_checkboxes(paths)
    return True


def do_save_uploads(uploaded_files) -> bool:
    """将上传文件保存到临时目录，写入 session_state"""
    if st.session_state.uploaded_tmp and os.path.isdir(st.session_state.uploaded_tmp):
        shutil.rmtree(st.session_state.uploaded_tmp, ignore_errors=True)
    tmp_dir = tempfile.mkdtemp(prefix="video_info_")
    st.session_state.uploaded_tmp = tmp_dir
    saved = []
    for uf in uploaded_files:
        dst = os.path.join(tmp_dir, uf.name)
        with open(dst, "wb") as f:
            f.write(uf.getbuffer())
        saved.append(dst)
    reset_all()
    st.session_state.discovered = saved
    init_checkboxes(saved)
    return True


def open_folder_picker() -> str | None:
    """打开系统文件夹选择对话框（osascript），返回所选路径或 None"""
    try:
        result = subprocess.run(
            [
                "osascript", "-e",
                'tell application "Finder" to set folderPath to POSIX path of '
                '(choose folder with prompt "选择视频文件夹" '
                f'default location POSIX file "{APP_DIR}")'
            ],
            capture_output=True, text=True, timeout=60,
        )
        folder = result.stdout.strip()
        return folder if folder and os.path.isdir(folder) else None
    except Exception:
        return None


def extract_files(file_paths: list[str]) -> list[dict]:
    """对指定文件列表执行提取"""
    extractor = VideoInfoExtractor()
    progress_bar = st.progress(0, text="正在提取...")
    results = []
    total = len(file_paths)
    for i, path in enumerate(file_paths):
        progress_bar.progress(
            (i + 1) / total,
            text=f"正在提取 ({i + 1}/{total}): {os.path.basename(path)}",
        )
        try:
            info = extractor.extract(path)
            results.append(_info_to_row(info))
        except Exception as e:
            results.append({"文件名": os.path.basename(path), "文件路径": path, "错误": str(e)})
    progress_bar.progress(1.0, text="提取完成！")
    return results


def human_size(path: str) -> str:
    try:
        size = os.path.getsize(path)
        for u in ("B", "KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.1f} {u}"
            size /= 1024
        return f"{size:.1f} TB"
    except OSError:
        return "-"


# ─────────────────────────────────────────
# 侧边栏
# ─────────────────────────────────────────
with st.sidebar:
    st.title("🎬 视频信息批量统计")
    st.caption("基于 ffprobe · 路径输入 / 拖拽上传 / 文件夹选择器")
    st.divider()

    # ── 三种输入方式 ──
    input_mode = st.radio(
        "输入方式",
        ["📁 路径输入", "📎 拖拽上传", "🗂️ 选择文件夹"],
        horizontal=False,
        label_visibility="collapsed",
    )

    if input_mode == "📁 路径输入":
        folder_text = st.text_input(
            "文件夹路径",
            placeholder="/path/to/your/videos",
            help="输入本地文件夹的绝对路径",
            label_visibility="collapsed",
        )
        recursive = st.checkbox("递归扫描子文件夹", value=True)
        if st.button("🔍 扫描文件夹", use_container_width=True, type="primary"):
            if not folder_text.strip():
                st.error("请输入文件夹路径")
            elif do_scan_folder(folder_text.strip(), recursive):
                st.rerun()

    elif input_mode == "📎 拖拽上传":
        uploaded = st.file_uploader(
            "拖拽视频文件到此处",
            accept_multiple_files=True,
            type=[ext.lstrip(".") for ext in VIDEO_EXTENSIONS],
            help="支持 mp4 / mov / mkv / avi 等常见视频格式",
            label_visibility="collapsed",
        )
        if uploaded:
            names = [f.name for f in uploaded]
            if names != st.session_state._prev_upload_names:
                st.session_state._prev_upload_names = names
                do_save_uploads(uploaded)
                st.rerun()

    else:  # 选择文件夹
        st.caption(f"默认目录：`{APP_DIR}`")
        recursive2 = st.checkbox("递归扫描子文件夹", value=True, key="rec2")
        if st.button("🗂️ 打开文件夹选择器", use_container_width=True, type="primary"):
            picked = open_folder_picker()
            if picked:
                if do_scan_folder(picked, recursive2):
                    st.rerun()
            else:
                st.info("未选择文件夹")

    st.divider()

    # ── 文件操作 ──
    if st.session_state.discovered:
        selected = get_selected()
        st.info(f"已选 **{len(selected)}** / {len(st.session_state.discovered)} 个文件")

        def _trigger_extract():
            st.session_state._do_extract = True
            st.session_state.results = None

        st.button(
            "⚡ 提取所选文件",
            use_container_width=True,
            type="primary",
            on_click=_trigger_extract,
            disabled=len(selected) == 0,
        )

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        if st.button("✅ 全选", use_container_width=True):
            for p in st.session_state.discovered:
                st.session_state[f"chk_{p}"] = True
            st.rerun()
    with c2:
        if st.button("🗑️ 清空", use_container_width=True):
            reset_all()
            st.rerun()

    st.divider()
    st.markdown("### 支持格式")
    st.markdown(
        "`mp4` `mov` `mkv` `avi` `flv` `wmv` `webm` `ts` `m4v` `3gp` "
        "`mpg` `mpeg` `vob` `mts` `rmvb`"
    )


# ─────────────────────────────────────────
# 主内容区
# ─────────────────────────────────────────
st.markdown("# 📊 视频信息批量统计平台")
st.caption("选择文件 → 勾选要处理的 → 一键提取并导出")


# ── 提取逻辑（由侧边栏按钮 on_click 设置 flag 后 rerun 触发） ──
if st.session_state._do_extract and st.session_state.discovered:
    st.session_state._do_extract = False
    sel = get_selected()
    if sel:
        with st.spinner(f"正在提取 {len(sel)} 个文件..."):
            st.session_state.results = extract_files(sel)
        st.rerun()


# ── 阶段1：文件清单（已发现、未提取） ──
if st.session_state.discovered and st.session_state.results is None:
    discovered = st.session_state.discovered
    st.divider()
    st.markdown(f"### 📂 发现 {len(discovered)} 个视频文件")
    st.caption("取消勾选不需要的文件，然后点击左侧「提取所选文件」")

    for path in discovered:
        fname = os.path.basename(path)
        fsize = human_size(path)
        ext = Path(path).suffix.upper().lstrip(".")
        cols = st.columns([0.3, 5.5, 1.5, 1])
        with cols[0]:
            st.checkbox("sel", key=f"chk_{path}", label_visibility="collapsed")
        with cols[1]:
            st.markdown(f"**{fname}**")
        with cols[2]:
            st.caption(fsize)
        with cols[3]:
            st.caption(f"`{ext}`")


# ── 阶段2：展示结果 ──
elif st.session_state.results is not None:
    results = st.session_state.results
    st.divider()

    # 统计卡片
    st.markdown("### 📈 统计概览")
    col1, col2, col3, col4, col5 = st.columns(5)
    total_files = len(results)
    success_count = sum(1 for r in results if "错误" not in r)
    error_count = total_files - success_count
    durations = [r.get("时长(秒)", 0) for r in results if "错误" not in r]
    total_dur = sum(durations)
    avg_dur = total_dur / len(durations) if durations else 0
    res_map = {}
    for r in results:
        rv = r.get("分辨率", "")
        if rv:
            res_map[rv] = res_map.get(rv, 0) + 1
    top_res = max(res_map, key=res_map.get) if res_map else "-"

    with col1: st.metric("视频总数", f"{total_files} 个")
    with col2: st.metric("成功提取", f"{success_count} 个", delta=f"-{error_count}" if error_count else None)
    with col3: st.metric("总时长", f"{total_dur / 60:.1f} 分钟")
    with col4: st.metric("平均时长", f"{avg_dur:.1f} 秒")
    with col5: st.metric("最常见分辨率", top_res)

    st.divider()

    # 数据表格
    st.markdown("### 📋 详细信息")
    display_cols = [
        "文件名", "文件大小", "时长(HH:MM:SS)", "分辨率",
        "帧率(fps)", "视频编码", "音频编码", "容器格式", "像素格式",
    ]
    avail = [c for c in display_cols if any(c in r for r in results)]
    df = pd.DataFrame(results)
    df_show = df[[c for c in avail if c in df.columns]].copy() if avail else df.copy()

    search = st.text_input("🔍 搜索文件名", placeholder="输入关键字过滤...")
    if search:
        mask = df_show.apply(lambda row: row.astype(str).str.contains(search, case=False).any(), axis=1)
        df_show = df_show[mask]

    st.dataframe(df_show, use_container_width=True, height=420, hide_index=True)
    st.caption(f"共 {len(df_show)} 条记录")

    st.divider()

    # 导出
    st.markdown("### 💾 导出汇总")
    c1, c2, c3 = st.columns([1, 1, 2])
    export_dir = os.path.join(APP_DIR, "exports")

    with c1:
        if st.button("📥 导出 Excel", use_container_width=True):
            os.makedirs(export_dir, exist_ok=True)
            p = os.path.join(export_dir, "视频信息汇总.xlsx")
            export_excel(results, p)
            st.session_state._excel_path = p
    with c2:
        if st.button("📥 导出 CSV", use_container_width=True):
            os.makedirs(export_dir, exist_ok=True)
            p = os.path.join(export_dir, "视频信息汇总.csv")
            export_csv(results, p)
            st.session_state._csv_path = p

    if st.session_state.get("_excel_path") and os.path.isfile(st.session_state._excel_path):
        with open(st.session_state._excel_path, "rb") as f:
            st.download_button("⬇️ 下载 Excel", f.read(),
                               file_name="视频信息汇总.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.success(f"已生成：{st.session_state._excel_path}")

    if st.session_state.get("_csv_path") and os.path.isfile(st.session_state._csv_path):
        with open(st.session_state._csv_path, "rb") as f:
            st.download_button("⬇️ 下载 CSV", f.read(),
                               file_name="视频信息汇总.csv", mime="text/csv")
        st.success(f"已生成：{st.session_state._csv_path}")

    # 单文件详情
    st.divider()
    st.markdown("### 🔎 单文件详情")
    for r in results:
        fname = r.get("文件名", "未知")
        err = r.get("错误")
        with st.expander(f"❌ {fname}（提取失败）" if err else f"🎬 {fname}"):
            if err:
                st.error(f"错误信息：{err}")
            else:
                left, right = st.columns(2)
                with left:
                    st.markdown("**📁 文件信息**")
                    for k in ["文件名", "文件路径", "文件大小", "文件大小(bytes)",
                              "时长(秒)", "时长(HH:MM:SS)", "容器格式", "容器格式说明", "总码率(bps)"]:
                        v = r.get(k, "")
                        if v: st.markdown(f"- **{k}**：{v}")
                with right:
                    st.markdown("**🎬 视频流**")
                    for k in ["视频编码", "视频编码说明", "分辨率", "宽度", "高度",
                              "帧率(fps)", "像素格式", "Profile", "视频码率(bps)", "色彩空间"]:
                        v = r.get(k, "")
                        if v: st.markdown(f"- **{k}**：{v}")
                    st.markdown("**🔊 音频流**")
                    for k in ["音频编码", "音频编码说明", "采样率(Hz)", "声道数", "声道布局", "音频码率(bps)"]:
                        v = r.get(k, "")
                        if v: st.markdown(f"- **{k}**：{v}")

# ── 空状态 ──
else:
    st.divider()
    st.markdown(
        """
        <div style="text-align:center; padding:60px 0; color:#888;">
            <div style="font-size:64px;">🎬</div>
            <div style="font-size:20px; margin-top:12px;">输入路径 / 拖拽上传 / 选择文件夹</div>
            <div style="font-size:14px; margin-top:8px; color:#aaa;">支持 mp4 / mov / mkv / avi 等常见格式</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
