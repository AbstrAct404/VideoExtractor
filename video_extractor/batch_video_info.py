#!/usr/bin/env python3
"""
批量视频信息统计模块
扫描文件夹中所有视频文件，提取元信息并导出 Excel。
"""

import os
import json
import csv
from pathlib import Path
from typing import Generator
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from video_info import VideoInfoExtractor, VideoInfo

# 常见视频文件扩展名
VIDEO_EXTENSIONS = {
    ".mp4", ".mov", ".mkv", ".avi", ".flv", ".wmv", ".webm",
    ".ts", ".m4v", ".3gp", ".mpg", ".mpeg", ".vob", ".mts", ".m2ts",
    ".rmvb", ".rm", ".asf", ".divx", ".f4v",
}


def find_videos(folder: str, recursive: bool = True) -> list[str]:
    """扫描文件夹，返回所有视频文件路径"""
    folder = Path(folder).resolve()
    if not folder.is_dir():
        raise FileNotFoundError(f"文件夹不存在: {folder}")

    videos = []
    pattern = "**/*" if recursive else "*"
    for path in folder.glob(pattern):
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS:
            videos.append(str(path))

    return sorted(videos)


def batch_extract(
    folder: str,
    recursive: bool = True,
    ffprobe_path: str = "ffprobe",
    on_progress: callable = None,
) -> list[dict]:
    """
    批量提取文件夹中所有视频的信息。

    Args:
        folder: 文件夹路径
        recursive: 是否递归扫描子文件夹
        ffprobe_path: ffprobe 路径
        on_progress: 进度回调 (current: int, total: int, file: str)

    Returns:
        视频信息字典列表
    """
    video_paths = find_videos(folder, recursive)
    total = len(video_paths)

    extractor = VideoInfoExtractor(ffprobe_path=ffprobe_path)
    results = []

    for i, path in enumerate(video_paths):
        if on_progress:
            on_progress(i + 1, total, os.path.basename(path))

        try:
            info = extractor.extract(path)
            row = _info_to_row(info)
            results.append(row)
        except Exception as e:
            results.append({
                "文件名": os.path.basename(path),
                "文件路径": path,
                "错误": str(e),
            })

    return results


def _info_to_row(info: VideoInfo) -> dict:
    """将 VideoInfo 转为扁平化字典（一行 Excel 数据）"""
    # 视频流信息（取第一个）
    vs = info.video_streams[0] if info.video_streams else None
    # 音频流信息（取第一个）
    aus = info.audio_streams[0] if info.audio_streams else None

    return {
        "文件名": info.file_name,
        "文件路径": info.file_path,
        "文件大小": info.file_size_human,
        "文件大小(bytes)": info.file_size,
        "时长(秒)": round(info.duration, 3),
        "时长(HH:MM:SS)": info.duration_human,
        "容器格式": info.format_name,
        "容器格式说明": info.format_long_name,
        "总码率(bps)": info.overall_bit_rate or "",
        # 视频流
        "视频编码": vs.codec_name if vs else "",
        "视频编码说明": vs.codec_long_name if vs else "",
        "分辨率": f"{vs.width}x{vs.height}" if vs else "",
        "宽度": vs.width if vs else 0,
        "高度": vs.height if vs else 0,
        "帧率(fps)": round(vs.frame_rate_float, 2) if vs else 0,
        "像素格式": vs.pix_fmt if vs else "",
        "Profile": vs.profile or "" if vs else "",
        "视频码率(bps)": vs.bit_rate or "" if vs else "",
        "色彩空间": vs.color_space or "" if vs else "",
        # 音频流
        "音频编码": aus.codec_name if aus else "",
        "音频编码说明": aus.codec_long_name if aus else "",
        "采样率(Hz)": aus.sample_rate if aus else "",
        "声道数": aus.channels if aus else 0,
        "声道布局": aus.channel_layout or "" if aus else "",
        "音频码率(bps)": aus.bit_rate or "" if aus else "",
    }


# Excel 表头列定义（key, 显示名, 列宽）
EXCEL_COLUMNS = [
    ("文件名", "文件名", 28),
    ("文件路径", "文件路径", 50),
    ("文件大小", "文件大小", 14),
    ("时长(秒)", "时长(秒)", 12),
    ("时长(HH:MM:SS)", "时长", 16),
    ("容器格式", "容器格式", 18),
    ("视频编码", "视频编码", 12),
    ("分辨率", "分辨率", 14),
    ("帧率(fps)", "帧率(fps)", 12),
    ("像素格式", "像素格式", 14),
    ("Profile", "Profile", 20),
    ("视频码率(bps)", "视频码率", 14),
    ("色彩空间", "色彩空间", 14),
    ("音频编码", "音频编码", 12),
    ("采样率(Hz)", "采样率(Hz)", 14),
    ("声道数", "声道数", 10),
    ("声道布局", "声道布局", 12),
    ("音频码率(bps)", "音频码率", 14),
    ("文件大小(bytes)", "文件大小(B)", 16),
    ("总码率(bps)", "总码率(bps)", 14),
    ("错误", "错误信息", 40),
]


def export_excel(results: list[dict], output_path: str) -> str:
    """
    将批量提取结果导出为 Excel 文件。

    Args:
        results: batch_extract 返回的结果列表
        output_path: 输出 Excel 文件路径

    Returns:
        输出文件路径
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "视频信息汇总"

    # 样式定义
    header_font = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
    header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell_align = Alignment(vertical="center")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    # 写表头
    for col_idx, (key, display, width) in enumerate(EXCEL_COLUMNS, 1):
        cell = ws.cell(row=1, column=col_idx, value=display)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = thin_border
        ws.column_dimensions[cell.column_letter].width = width

    # 写数据
    for row_idx, row_data in enumerate(results, 2):
        for col_idx, (key, _, _) in enumerate(EXCEL_COLUMNS, 1):
            value = row_data.get(key, "")
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = cell_align
            cell.border = thin_border

    # 冻结首行
    ws.freeze_panes = "A2"

    # 自动筛选
    if results:
        last_col = ws.cell(row=1, column=len(EXCEL_COLUMNS)).column_letter
        ws.auto_filter.ref = f"A1:{last_col}{len(results) + 1}"

    wb.save(output_path)
    return output_path


def export_csv(results: list[dict], output_path: str) -> str:
    """导出为 CSV 文件"""
    if not results:
        Path(output_path).write_text("")
        return output_path

    fieldnames = [key for key, _, _ in EXCEL_COLUMNS]

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)

    return output_path
