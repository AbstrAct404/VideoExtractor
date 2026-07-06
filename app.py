#!/usr/bin/env python3
"""
视频信息批量统计平台 — Streamlit Web App
左侧：上传/导入文件（始终可用）
右侧：勾选 → 提取 → 查看结果 → 返回/导出
"""

import streamlit as st
import pandas as pd
import os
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

APP_DIR = os.path.dirname(os.path.abspath(__file__))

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

# ═════════════════════════════════════════
# Session State
# ═════════════════════════════════════════
_DEFAULTS = {
    "results": None,           # 提取结果
    "discovered": [],          # 文件列表
    "uploaded_tmp": None,      # 上传临时目录
    "_do_extract": False,      # 触发提取
    "_prev_upload_names": [],  # 防重复上传
    "_processed_upload_names": set(),  # 已处理过的上传文件名（按原始名去重）
    "_upload_name_to_path": {},  # 原始文件名 → discovered 路径映射
    "_show_exit_confirm": False,  # 退出确认弹窗
    "_save_notification": None,   # 保存成功通知路径（None 表示不显示）
}
for k, v in _DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ═════════════════════════════════════════
# 工具函数
# ═════════════════════════════════════════
def reset_all():
    st.session_state.results = None
    st.session_state.discovered = []
    st.session_state._do_extract = False
    st.session_state._prev_upload_names = []
    st.session_state._processed_upload_names = set()
    st.session_state._upload_name_to_path = {}
    st.session_state._show_exit_confirm = False
    if st.session_state.uploaded_tmp and os.path.isdir(st.session_state.uploaded_tmp):
        shutil.rmtree(st.session_state.uploaded_tmp, ignore_errors=True)
    st.session_state.uploaded_tmp = None
    for key in list(st.session_state.keys()):
        if key.startswith("chk_"):
            del st.session_state[key]


def reset_results_only():
    st.session_state.results = None
    st.session_state._do_extract = False
    st.session_state._show_exit_confirm = False
    for key in ("_excel_path", "_csv_path"):
        if key in st.session_state:
            del st.session_state[key]


def sync_checkboxes():
    for p in st.session_state.discovered:
        key = f"chk_{p}"
        if key not in st.session_state:
            st.session_state[key] = True


def get_selected() -> list[str]:
    return [p for p in st.session_state.discovered if st.session_state.get(f"chk_{p}", False)]


def unique_path(filepath: str) -> str:
    """如果文件已存在，在文件名后加 (1)、(2)... 避免覆盖。"""
    if not os.path.exists(filepath):
        return filepath
    base, ext = os.path.splitext(filepath)
    i = 1
    while os.path.exists(f"{base}({i}){ext}"):
        i += 1
    return f"{base}({i}){ext}"


def do_scan_folder(folder: str, recursive: bool, append: bool = False) -> bool:
    folder = os.path.expanduser(folder)
    if not os.path.isdir(folder):
        st.error(f"路径不存在或不是文件夹：{folder}")
        return False
    paths = find_videos(folder, recursive=recursive)
    if not paths:
        st.warning(f"在 `{folder}` 中未找到任何视频文件")
        return False
    if not append:
        reset_all()
        st.session_state.discovered = paths
    else:
        existing = set(st.session_state.discovered)
        new_paths = [p for p in paths if p not in existing]
        st.session_state.discovered.extend(new_paths)
    sync_checkboxes()
    return True


def do_save_uploads(uploaded_files, append: bool = False) -> bool:
    if not append:
        if st.session_state.uploaded_tmp and os.path.isdir(st.session_state.uploaded_tmp):
            shutil.rmtree(st.session_state.uploaded_tmp, ignore_errors=True)
        tmp_dir = tempfile.mkdtemp(prefix="video_info_")
        st.session_state.uploaded_tmp = tmp_dir
        st.session_state.discovered = []
        st.session_state._processed_upload_names = set()
        st.session_state._upload_name_to_path = {}
    else:
        tmp_dir = st.session_state.uploaded_tmp
        if not tmp_dir or not os.path.isdir(tmp_dir):
            tmp_dir = tempfile.mkdtemp(prefix="video_info_")
            st.session_state.uploaded_tmp = tmp_dir

    processed = st.session_state._processed_upload_names
    name_map = st.session_state._upload_name_to_path
    saved = []
    for uf in uploaded_files:
        # 用原始文件名去重：同一批次或之前已处理过的同名文件不再添加
        if uf.name in processed:
            continue
        dst = os.path.join(tmp_dir, uf.name)
        # 磁盘上已有同名文件（来自更早批次），加序号避免覆盖
        if os.path.exists(dst):
            base, ext = os.path.splitext(uf.name)
            i = 1
            while os.path.exists(dst):
                dst = os.path.join(tmp_dir, f"{base}_{i}{ext}")
                i += 1
        with open(dst, "wb") as f:
            f.write(uf.getbuffer())
        saved.append(dst)
        processed.add(uf.name)
        name_map[uf.name] = dst  # 记录映射，用于后续删除同步

    st.session_state.discovered.extend(saved)
    sync_checkboxes()
    return True


def do_remove_uploads(removed_names: list[str]):
    """用户在 file_uploader 中点 × 删除文件时，同步从 discovered 中移除。"""
    if not removed_names:
        return
    name_map = st.session_state._upload_name_to_path
    paths_to_remove = set()
    for name in removed_names:
        path = name_map.pop(name, None)
        if path:
            paths_to_remove.add(path)
        # 同时从 processed 集合中移除，以便用户重新上传同名文件
        st.session_state._processed_upload_names.discard(name)
    if paths_to_remove:
        st.session_state.discovered = [
            p for p in st.session_state.discovered if p not in paths_to_remove
        ]
        # 清理对应的 checkbox key（格式为 chk_{path}）
        for key in list(st.session_state.keys()):
            if key.startswith("chk_"):
                path = key[4:]  # 提取路径
                if path in paths_to_remove:
                    del st.session_state[key]


def open_folder_picker() -> str | None:
    try:
        script = (
            'tell application "Finder"\n'
            '  activate\n'
            '  set folderPath to POSIX path of '
            '(choose folder with prompt "选择视频文件夹" '
            f'default location POSIX file "{APP_DIR}")\n'
            'end tell'
        )
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, timeout=60,
        )
        folder = result.stdout.strip()
        return folder if folder and os.path.isdir(folder) else None
    except Exception:
        return None


def extract_files(file_paths: list[str]) -> list[dict]:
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


def auto_save_results():
    """自动保存提取结果到本地"""
    if not st.session_state.results:
        return
    export_dir = os.path.join(APP_DIR, "exports")
    os.makedirs(export_dir, exist_ok=True)
    p = unique_path(os.path.join(export_dir, "视频信息汇总.xlsx"))
    export_excel(st.session_state.results, p)
    st.session_state._last_saved_path = p


# ═════════════════════════════════════════
# 左侧边栏 — 仅负责上传/导入
# ═════════════════════════════════════════
with st.sidebar:
    st.title("🎬 导入视频")
    st.caption("选择方式导入视频文件，支持追加")
    st.divider()

    input_mode = st.radio(
        "输入方式",
        ["📁 路径输入", "📎 拖拽上传", "🗂️ 选择文件夹"],
        horizontal=False,
        label_visibility="collapsed",
        key="input_mode",
    )

    has_files = len(st.session_state.discovered) > 0
    append_mode = st.checkbox(
        "追加到已有列表",
        value=False,
        help="勾选后新文件追加到当前列表而非替换",
        key="append_mode",
        disabled=not has_files,
    )

    if input_mode == "📁 路径输入":
        folder_text = st.text_input(
            "文件夹路径", placeholder="/path/to/your/videos",
            help="输入本地文件夹的绝对路径",
            label_visibility="collapsed", key="folder_text",
        )
        recursive = st.checkbox("递归扫描子文件夹", value=True, key="recursive1")
        if st.button("🔍 扫描文件夹", width="stretch", type="primary", key="btn_scan"):
            if not folder_text.strip():
                st.error("请输入文件夹路径")
            elif do_scan_folder(folder_text.strip(), recursive, append=append_mode):
                reset_results_only()
                st.rerun()

    elif input_mode == "📎 拖拽上传":
        uploaded = st.file_uploader(
            "拖拽视频文件到此处", accept_multiple_files=True,
            type=[ext.lstrip(".") for ext in VIDEO_EXTENSIONS],
            help="支持 mp4 / mov / mkv / avi 等常见视频格式",
            label_visibility="collapsed", key="file_uploader",
        )
        current_names = [f.name for f in uploaded] if uploaded else []
        prev_names = st.session_state._prev_upload_names

        if current_names != prev_names:
            # 检测用户在 widget 中删除了哪些文件
            removed = [n for n in prev_names if n not in current_names]
            if removed:
                do_remove_uploads(removed)
            # 新增的文件正常保存
            if current_names:
                do_save_uploads(uploaded, append=append_mode)
            st.session_state._prev_upload_names = current_names
            reset_results_only()
            st.rerun()

    else:
        st.caption(f"默认目录：`{APP_DIR}`")
        recursive2 = st.checkbox("递归扫描子文件夹", value=True, key="recursive2")
        if st.button("🗂️ 打开文件夹选择器", width="stretch", type="primary", key="btn_picker"):
            picked = open_folder_picker()
            if picked:
                if do_scan_folder(picked, recursive2, append=append_mode):
                    reset_results_only()
                    st.rerun()
            else:
                st.info("未选择文件夹")

    st.divider()

    # 文件数量指示
    if has_files:
        total = len(st.session_state.discovered)
        sel_count = len(get_selected())
        st.success(f"已导入 **{total}** 个文件" + (f"，{sel_count} 个已勾选" if st.session_state.results is None else f"，已提取 {len(st.session_state.results)} 个"))
    else:
        st.info("尚未导入文件")

    st.divider()
    st.markdown("### 支持格式")
    st.markdown("`mp4` `mov` `mkv` `avi` `flv` `wmv` `webm` `ts` `m4v` `3gp` `mpg` `mpeg` `vob` `mts` `rmvb`")

    # 底部清空
    if has_files:
        st.divider()
        if st.button("🗑️ 清空所有文件", width="stretch", key="btn_clear"):
            reset_all()
            st.rerun()


# ═════════════════════════════════════════
# 右侧主内容区
# ═════════════════════════════════════════
st.markdown("# 📊 视频信息批量统计平台")

# ── 提取逻辑 ──
if st.session_state._do_extract and st.session_state.discovered:
    st.session_state._do_extract = False
    sel = get_selected()
    if sel:
        with st.spinner(f"正在提取 {len(sel)} 个文件..."):
            st.session_state.results = extract_files(sel)
        st.rerun()

# ─────────────────────────────────────────
# 阶段0：空状态
# ─────────────────────────────────────────
if not st.session_state.discovered:
    st.divider()
    st.markdown(
        """
        <div style="text-align:center; padding:80px 0; color:#888;">
            <div style="font-size:72px;">🎬</div>
            <div style="font-size:22px; margin-top:16px;">从左侧导入视频文件开始</div>
            <div style="font-size:14px; margin-top:10px; color:#aaa;">支持路径输入 / 拖拽上传 / 系统文件夹选择器</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────
# 阶段1：已导入文件、尚未提取 → 勾选 + 提取
# ─────────────────────────────────────────
elif st.session_state.results is None:
    discovered = st.session_state.discovered
    sync_checkboxes()
    selected = get_selected()

    st.divider()

    # 标题行 + 操作按钮
    title_col, btn_col1, btn_col2, btn_col3 = st.columns([4, 1.2, 1.2, 1.5])
    with title_col:
        st.markdown(f"### 📋 已导入 {len(discovered)} 个文件，{len(selected)} 个已勾选")
    with btn_col1:
        def _select_all():
            for p in st.session_state.discovered:
                st.session_state[f"chk_{p}"] = True
        st.button("✅ 全选", width="stretch", key="btn_all", on_click=_select_all)
    with btn_col2:
        def _select_none():
            for p in st.session_state.discovered:
                st.session_state[f"chk_{p}"] = False
        st.button("❌ 全不选", width="stretch", key="btn_none", on_click=_select_none)
    with btn_col3:
        def _trigger_extract():
            st.session_state._do_extract = True
            st.session_state.results = None
        st.button(
            "⚡ 提取所选文件", width="stretch", type="primary",
            on_click=_trigger_extract,
            disabled=len(selected) == 0, key="btn_extract",
        )

    st.caption("勾选需要提取信息的文件，然后点击「提取所选文件」")

    # ── 保存成功通知 ──
    if st.session_state._save_notification:
        save_path = st.session_state._save_notification
        nc1, nc2 = st.columns([9, 1])
        with nc1:
            st.success(f"✅ 提取结果已保存至：`{save_path}`")
        with nc2:
            if st.button("✖ 关闭", key="btn_dismiss_save", type="tertiary"):
                st.session_state._save_notification = None
                st.rerun()

    # 文件表格（带勾选）
    st.markdown("---")
    header_cols = st.columns([1, 4, 1.2, 0.8, 4])
    header_cols[0].markdown("**选择**")
    header_cols[1].markdown("**文件名**")
    header_cols[2].markdown("**大小**")
    header_cols[3].markdown("**格式**")
    header_cols[4].markdown("**路径**")

    for path in discovered:
        fname = os.path.basename(path)
        fsize = human_size(path)
        ext = Path(path).suffix.upper().lstrip(".")
        cols = st.columns([1, 4, 1.2, 0.8, 4])
        with cols[0]:
            st.checkbox("sel", key=f"chk_{path}", label_visibility="collapsed")
        with cols[1]:
            st.markdown(f"**{fname}**")
        with cols[2]:
            st.caption(fsize)
        with cols[3]:
            st.caption(f"`{ext}`")
        with cols[4]:
            st.caption(path)

# ─────────────────────────────────────────
# 阶段2：提取结果展示
# ─────────────────────────────────────────
elif st.session_state.results is not None:
    results = st.session_state.results
    st.divider()

    # ── 顶部操作栏 ──
    top1, _, top3 = st.columns([2, 3, 1.5])
    with top1:
        st.markdown("### 📈 提取结果")
    with top3:
        def _go_back():
            st.session_state._show_exit_confirm = True
        st.button("⬅️ 返回文件列表", width="stretch", key="btn_back", on_click=_go_back)

    # ── 退出确认弹窗 ──
    if st.session_state._show_exit_confirm:
        st.warning("⚠️ 返回文件列表前，是否需要保存当前提取结果？")
        wc1, wc2, _ = st.columns([2, 3, 5])
        with wc1:
            if st.button("💾 保存并返回", key="btn_save_exit", type="primary", use_container_width=True):
                auto_save_results()
                saved_path = st.session_state.get("_last_saved_path", "")
                st.session_state._save_notification = saved_path
                st.session_state._show_exit_confirm = False
                st.session_state.results = None
                st.rerun()
        with wc2:
            if st.button("❌ 不保存，直接返回", key="btn_nosave_exit", use_container_width=True):
                st.session_state._show_exit_confirm = False
                st.session_state.results = None
                st.rerun()

    # ── 统计卡片 ──
    st.markdown("#### 统计概览")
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

    # ── 数据表格 ──
    st.markdown("#### 📋 详细信息")
    display_cols = ["文件名", "文件大小", "时长(HH:MM:SS)", "分辨率", "帧率(fps)", "视频编码", "音频编码", "容器格式", "像素格式"]
    avail = [c for c in display_cols if any(c in r for r in results)]
    df = pd.DataFrame(results)
    df_show = df[[c for c in avail if c in df.columns]].copy() if avail else df.copy()

    search = st.text_input("🔍 搜索文件名", placeholder="输入关键字过滤...", key="search_box")
    if search:
        mask = df_show.apply(lambda row: row.astype(str).str.contains(search, case=False).any(), axis=1)
        df_show = df_show[mask]
    st.dataframe(df_show, width="stretch", height=420, hide_index=True)
    st.caption(f"共 {len(df_show)} 条记录")

    st.divider()

    # ── 导出 ──
    st.markdown("#### 💾 导出汇总")
    ec1, ec2, ec3 = st.columns([1, 1, 2])
    export_dir = os.path.join(APP_DIR, "exports")

    with ec1:
        if st.button("📥 导出 Excel", width="stretch", key="btn_excel"):
            os.makedirs(export_dir, exist_ok=True)
            p = unique_path(os.path.join(export_dir, "视频信息汇总.xlsx"))
            export_excel(results, p)
            st.session_state._excel_path = p
            st.rerun()
    with ec2:
        if st.button("📥 导出 CSV", width="stretch", key="btn_csv"):
            os.makedirs(export_dir, exist_ok=True)
            p = unique_path(os.path.join(export_dir, "视频信息汇总.csv"))
            export_csv(results, p)
            st.session_state._csv_path = p
            st.rerun()

    if st.session_state.get("_excel_path") and os.path.isfile(st.session_state._excel_path):
        with open(st.session_state._excel_path, "rb") as f:
            st.download_button("⬇️ 下载 Excel", f.read(), file_name="视频信息汇总.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="dl_excel")
        st.success(f"已生成：{st.session_state._excel_path}")
    if st.session_state.get("_csv_path") and os.path.isfile(st.session_state._csv_path):
        with open(st.session_state._csv_path, "rb") as f:
            st.download_button("⬇️ 下载 CSV", f.read(), file_name="视频信息汇总.csv", mime="text/csv", key="dl_csv")
        st.success(f"已生成：{st.session_state._csv_path}")

    # ── 单文件详情 ──
    st.divider()
    st.markdown("#### 🔎 单文件详情")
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
                    for k in ["文件名", "文件路径", "文件大小", "文件大小(bytes)", "时长(秒)", "时长(HH:MM:SS)", "容器格式", "容器格式说明", "总码率(bps)"]:
                        v = r.get(k, "")
                        if v: st.markdown(f"- **{k}**：{v}")
                with right:
                    st.markdown("**🎬 视频流**")
                    for k in ["视频编码", "视频编码说明", "分辨率", "宽度", "高度", "帧率(fps)", "像素格式", "Profile", "视频码率(bps)", "色彩空间"]:
                        v = r.get(k, "")
                        if v: st.markdown(f"- **{k}**：{v}")
                    st.markdown("**🔊 音频流**")
                    for k in ["音频编码", "音频编码说明", "采样率(Hz)", "声道数", "声道布局", "音频码率(bps)"]:
                        v = r.get(k, "")
                        if v: st.markdown(f"- **{k}**：{v}")

    st.divider()
    st.caption("💡 左侧可随时追加新文件 · 点击「返回文件列表」调整勾选")
