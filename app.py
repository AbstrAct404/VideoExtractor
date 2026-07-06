#!/usr/bin/env python3
"""
视频信息批量统计平台 — Streamlit Web App
扫描文件夹所有视频 → 提取元信息 → 生成Excel汇总表
"""

import streamlit as st
import pandas as pd
import os
import time
from pathlib import Path

from batch_video_info import (
    find_videos,
    batch_extract,
    export_excel,
    export_csv,
)
from video_info import VideoInfoExtractor

# ─────────────────────────────────────────
# 页面配置
# ─────────────────────────────────────────
st.set_page_config(
    page_title="视频信息批量统计",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────
# 自定义样式
# ─────────────────────────────────────────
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
if "results" not in st.session_state:
    st.session_state.results = None
if "scan_folder" not in st.session_state:
    st.session_state.scan_folder = ""


# ─────────────────────────────────────────
# 侧边栏
# ─────────────────────────────────────────
with st.sidebar:
    st.title("🎬 视频信息批量统计")
    st.caption("基于 ffprobe · 扫描文件夹 → 提取元信息 → 导出汇总")
    st.divider()

    # 文件夹路径输入
    folder_input = st.text_input(
        "视频文件夹路径",
        value=st.session_state.scan_folder,
        placeholder="/path/to/your/videos",
        help="输入本地文件夹的绝对路径，将递归扫描所有视频文件",
    )

    recursive = st.checkbox("递归扫描子文件夹", value=True)

    col1, col2 = st.columns(2)
    with col1:
        scan_btn = st.button("🔍 开始扫描", use_container_width=True, type="primary")
    with col2:
        clear_btn = st.button("🗑️ 清空", use_container_width=True)

    st.divider()
    st.markdown("### 功能说明")
    st.markdown("""
    - **扫描**：递归查找文件夹中所有视频文件
    - **提取**：调用 ffprobe 提取时长、分辨率、帧率、编码等元信息
    - **导出**：生成 Excel / CSV 汇总表
    """)

    st.divider()
    st.markdown("### 支持格式")
    st.markdown(
        "`mp4` `mov` `mkv` `avi` `flv` `wmv` `webm` `ts` `m4v` `3gp` "
        "`mpg` `mpeg` `vob` `mts` `rmvb`"
    )

# 清空操作
if clear_btn:
    st.session_state.results = None
    st.session_state.scan_folder = ""
    st.rerun()

# 更新 session state
if folder_input:
    st.session_state.scan_folder = folder_input


# ─────────────────────────────────────────
# 主内容区
# ─────────────────────────────────────────

# 标题
st.markdown("# 📊 视频信息批量统计平台")
st.caption("上传文件夹路径，一键提取所有视频的元信息并导出汇总报表")

# ── 扫描逻辑 ──
if scan_btn:
    folder = folder_input.strip()
    if not folder:
        st.error("请输入文件夹路径")
        st.stop()

    folder = os.path.expanduser(folder)
    if not os.path.isdir(folder):
        st.error(f"路径不存在或不是文件夹：{folder}")
        st.stop()

    # 先预览文件列表
    video_paths = find_videos(folder, recursive=recursive)
    if not video_paths:
        st.warning(f"在 `{folder}` 中未找到任何视频文件")
        st.stop()

    st.info(f"找到 **{len(video_paths)}** 个视频文件，正在提取信息...")

    progress_bar = st.progress(0, text="正在提取...")
    status_text = st.empty()

    def on_progress(current, total, filename):
        pct = current / total
        progress_bar.progress(pct, text=f"正在提取 ({current}/{total}): {filename}")

    with st.spinner("正在批量提取视频信息..."):
        results = batch_extract(
            folder,
            recursive=recursive,
            on_progress=on_progress,
        )

    progress_bar.progress(1.0, text="提取完成！")
    status_text.success(f"✅ 完成！共处理 {len(results)} 个视频文件")

    st.session_state.results = results
    time.sleep(0.5)
    st.rerun()


# ── 展示结果 ──
if st.session_state.results is not None:
    results = st.session_state.results
    st.divider()

    # ── 统计卡片 ──
    st.markdown("### 📈 统计概览")
    col1, col2, col3, col4, col5 = st.columns(5)

    total_files = len(results)
    success_count = sum(1 for r in results if "错误" not in r)
    error_count = total_files - success_count

    # 从成功结果中计算统计值
    durations = [r.get("时长(秒)", 0) for r in results if "错误" not in r]
    total_duration = sum(durations)
    avg_duration = total_duration / len(durations) if durations else 0

    resolutions = {}
    for r in results:
        res = r.get("分辨率", "")
        if res:
            resolutions[res] = resolutions.get(res, 0) + 1
    top_resolution = max(resolutions, key=resolutions.get) if resolutions else "-"

    with col1:
        st.metric("视频总数", f"{total_files} 个")
    with col2:
        st.metric("成功提取", f"{success_count} 个", delta=f"-{error_count}" if error_count else None)
    with col3:
        st.metric("总时长", f"{total_duration/60:.1f} 分钟")
    with col4:
        st.metric("平均时长", f"{avg_duration:.1f} 秒")
    with col5:
        st.metric("最常见分辨率", top_resolution)

    st.divider()

    # ── 数据表格 ──
    st.markdown("### 📋 详细信息")

    # 构建 DataFrame 用的列
    display_cols = [
        "文件名", "文件大小", "时长(HH:MM:SS)", "分辨率",
        "帧率(fps)", "视频编码", "音频编码", "容器格式", "像素格式",
    ]
    # 过滤存在的列
    available_cols = [c for c in display_cols if any(c in r for r in results)]

    df = pd.DataFrame(results)
    if available_cols:
        df_display = df[[c for c in available_cols if c in df.columns]].copy()
    else:
        df_display = df.copy()

    # 搜索过滤
    search = st.text_input("🔍 搜索文件名", placeholder="输入关键字过滤...")
    if search:
        mask = df_display.apply(lambda row: row.astype(str).str.contains(search, case=False).any(), axis=1)
        df_display = df_display[mask]

    st.dataframe(
        df_display,
        use_container_width=True,
        height=420,
        hide_index=True,
    )

    st.caption(f"共 {len(df_display)} 条记录")

    st.divider()

    # ── 导出区 ──
    st.markdown("### 💾 导出汇总")

    col1, col2, col3 = st.columns([1, 1, 2])

    with col1:
        excel_btn = st.button("📥 导出 Excel", use_container_width=True)
    with col2:
        csv_btn = st.button("📥 导出 CSV", use_container_width=True)

    if excel_btn:
        output_dir = os.path.join(os.path.dirname(__file__), "exports")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "视频信息汇总.xlsx")
        export_excel(results, output_path)
        with open(output_path, "rb") as f:
            st.download_button(
                label="⬇️ 点击下载 Excel 文件",
                data=f.read(),
                file_name="视频信息汇总.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        st.success(f"Excel 已生成：{output_path}")

    if csv_btn:
        output_dir = os.path.join(os.path.dirname(__file__), "exports")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "视频信息汇总.csv")
        export_csv(results, output_path)
        with open(output_path, "rb") as f:
            st.download_button(
                label="⬇️ 点击下载 CSV 文件",
                data=f.read(),
                file_name="视频信息汇总.csv",
                mime="text/csv",
                use_container_width=True,
            )
        st.success(f"CSV 已生成：{output_path}")

    # ── 单文件详情 ──
    st.divider()
    st.markdown("### 🔎 单文件详情")
    st.caption("点击展开查看每个视频的完整元信息")

    for r in results:
        fname = r.get("文件名", "未知")
        error = r.get("错误")
        label = f"❌ {fname}（提取失败）" if error else f"🎬 {fname}"

        with st.expander(label):
            if error:
                st.error(f"错误信息：{error}")
            else:
                # 分列展示
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**📁 文件信息**")
                    for k in ["文件名", "文件路径", "文件大小", "文件大小(bytes)",
                              "时长(秒)", "时长(HH:MM:SS)", "容器格式", "容器格式说明", "总码率(bps)"]:
                        v = r.get(k, "")
                        if v:
                            st.markdown(f"- **{k}**：{v}")

                with c2:
                    st.markdown("**🎬 视频流**")
                    for k in ["视频编码", "视频编码说明", "分辨率", "宽度", "高度",
                              "帧率(fps)", "像素格式", "Profile", "视频码率(bps)", "色彩空间"]:
                        v = r.get(k, "")
                        if v:
                            st.markdown(f"- **{k}**：{v}")

                    st.markdown("**🔊 音频流**")
                    for k in ["音频编码", "音频编码说明", "采样率(Hz)", "声道数", "声道布局", "音频码率(bps)"]:
                        v = r.get(k, "")
                        if v:
                            st.markdown(f"- **{k}**：{v}")

else:
    # 空状态
    st.divider()
    st.markdown(
        """
        <div style="text-align:center; padding:60px 0; color:#888;">
            <div style="font-size:64px;">🎬</div>
            <div style="font-size:20px; margin-top:12px;">输入视频文件夹路径，点击「开始扫描」</div>
            <div style="font-size:14px; margin-top:8px; color:#aaa;">支持 mp4 / mov / mkv / avi 等常见格式</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
