#!/usr/bin/env python3
"""
视频源信息提取工具
基于 ffprobe 实现，支持提取时长、分辨率、帧率、编码格式等信息。
"""

import subprocess
import json
import sys
import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class VideoStreamInfo:
    """视频流信息"""
    index: int
    codec_name: str
    codec_long_name: str
    width: int
    height: int
    frame_rate: str          # 例如 "30/1"
    frame_rate_float: float  # 例如 30.0
    pix_fmt: str             # 像素格式，如 yuv420p
    bit_rate: Optional[str] = None
    profile: Optional[str] = None
    color_space: Optional[str] = None
    color_transfer: Optional[str] = None
    color_primaries: Optional[str] = None


@dataclass
class AudioStreamInfo:
    """音频流信息"""
    index: int
    codec_name: str
    codec_long_name: str
    sample_rate: str
    channels: int
    channel_layout: Optional[str] = None
    bit_rate: Optional[str] = None
    sample_fmt: Optional[str] = None


@dataclass
class VideoInfo:
    """视频文件完整信息"""
    file_path: str
    file_name: str
    file_size: int           # 字节
    file_size_human: str     # 人类可读格式
    duration: float          # 秒
    duration_human: str      # HH:MM:SS 格式
    format_name: str         # 容器格式，如 mov,mp4
    format_long_name: str
    overall_bit_rate: Optional[str] = None
    video_streams: list = field(default_factory=list)
    audio_streams: list = field(default_factory=list)
    raw_format: dict = field(default_factory=dict)
    raw_streams: list = field(default_factory=list)


class VideoInfoExtractor:
    """视频信息提取器"""

    def __init__(self, ffprobe_path: str = "ffprobe"):
        self.ffprobe_path = ffprobe_path
        self._check_ffprobe()

    def _check_ffprobe(self):
        """检查 ffprobe 是否可用"""
        try:
            result = subprocess.run(
                [self.ffprobe_path, "-version"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode != 0:
                raise RuntimeError(f"ffprobe 无法正常运行: {result.stderr}")
        except FileNotFoundError:
            raise RuntimeError(
                f"未找到 ffprobe，请确认已安装 ffmpeg 且在 PATH 中。\n"
                f"安装方式: brew install ffmpeg (macOS) / apt install ffmpeg (Linux)"
            )

    def _run_ffprobe(self, file_path: str) -> dict:
        """调用 ffprobe 获取 JSON 格式输出"""
        cmd = [
            self.ffprobe_path,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            file_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"ffprobe 执行失败:\n{result.stderr}")
        return json.loads(result.stdout)

    @staticmethod
    def _parse_frame_rate(rate_str: str) -> float:
        """解析帧率字符串，如 '30/1' -> 30.0, '30000/1001' -> 29.97"""
        if not rate_str or rate_str == "0/0":
            return 0.0
        if "/" in rate_str:
            num, den = rate_str.split("/")
            den = float(den)
            return float(num) / den if den != 0 else 0.0
        return float(rate_str)

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """将秒数转为 HH:MM:SS.mmm 格式"""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = seconds % 60
        return f"{h:02d}:{m:02d}:{s:06.3f}"

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """将字节数转为人类可读格式"""
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} PB"

    @staticmethod
    def _format_bit_rate(bit_rate_str: Optional[str]) -> Optional[str]:
        """将比特率字符串转为人类可读格式"""
        if not bit_rate_str:
            return None
        try:
            br = int(bit_rate_str)
            if br >= 1_000_000:
                return f"{br / 1_000_000:.2f} Mbps"
            elif br >= 1_000:
                return f"{br / 1_000:.0f} Kbps"
            return f"{br} bps"
        except ValueError:
            return bit_rate_str

    def extract(self, file_path: str) -> VideoInfo:
        """提取视频文件的完整信息"""
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        data = self._run_ffprobe(file_path)
        fmt = data.get("format", {})
        streams = data.get("streams", [])

        # 基础信息
        file_size = int(fmt.get("size", os.path.getsize(file_path)))
        duration = float(fmt.get("duration", 0))

        video_streams = []
        audio_streams = []

        for s in streams:
            codec_type = s.get("codec_type", "")

            if codec_type == "video":
                fps_str = s.get("r_frame_rate", "0/0")
                video_streams.append(VideoStreamInfo(
                    index=s.get("index", 0),
                    codec_name=s.get("codec_name", "unknown"),
                    codec_long_name=s.get("codec_long_name", ""),
                    width=s.get("width", 0),
                    height=s.get("height", 0),
                    frame_rate=fps_str,
                    frame_rate_float=self._parse_frame_rate(fps_str),
                    pix_fmt=s.get("pix_fmt", ""),
                    bit_rate=s.get("bit_rate"),
                    profile=s.get("profile"),
                    color_space=s.get("color_space"),
                    color_transfer=s.get("color_transfer"),
                    color_primaries=s.get("color_primaries"),
                ))

            elif codec_type == "audio":
                audio_streams.append(AudioStreamInfo(
                    index=s.get("index", 0),
                    codec_name=s.get("codec_name", "unknown"),
                    codec_long_name=s.get("codec_long_name", ""),
                    sample_rate=s.get("sample_rate", "0"),
                    channels=s.get("channels", 0),
                    channel_layout=s.get("channel_layout"),
                    bit_rate=s.get("bit_rate"),
                    sample_fmt=s.get("sample_fmt"),
                ))

        return VideoInfo(
            file_path=os.path.abspath(file_path),
            file_name=os.path.basename(file_path),
            file_size=file_size,
            file_size_human=self._format_size(file_size),
            duration=duration,
            duration_human=self._format_duration(duration),
            format_name=fmt.get("format_name", ""),
            format_long_name=fmt.get("format_long_name", ""),
            overall_bit_rate=fmt.get("bit_rate"),
            video_streams=video_streams,
            audio_streams=audio_streams,
            raw_format=fmt,
            raw_streams=streams,
        )

    def print_info(self, info: VideoInfo):
        """格式化打印视频信息"""
        print("=" * 60)
        print(f"  视频源信息: {info.file_name}")
        print("=" * 60)

        print(f"\n📁 文件信息")
        print(f"  路径:       {info.file_path}")
        print(f"  大小:       {info.file_size_human} ({info.file_size:,} bytes)")
        print(f"  容器格式:   {info.format_name} ({info.format_long_name})")
        print(f"  时长:       {info.duration_human} ({info.duration:.3f}s)")
        if info.overall_bit_rate:
            print(f"  总码率:     {self._format_bit_rate(info.overall_bit_rate)}")

        for i, vs in enumerate(info.video_streams):
            print(f"\n🎬 视频流 #{vs.index}")
            print(f"  编码格式:   {vs.codec_name} ({vs.codec_long_name})")
            print(f"  分辨率:     {vs.width}x{vs.height}")
            print(f"  帧率:       {vs.frame_rate_float:.2f} fps ({vs.frame_rate})")
            print(f"  像素格式:   {vs.pix_fmt}")
            if vs.profile:
                print(f"  Profile:    {vs.profile}")
            if vs.bit_rate:
                print(f"  码率:       {self._format_bit_rate(vs.bit_rate)}")
            if vs.color_space:
                print(f"  色彩空间:   {vs.color_space}")
            if vs.color_transfer:
                print(f"  色彩传递:   {vs.color_transfer}")
            if vs.color_primaries:
                print(f"  色彩基色:   {vs.color_primaries}")

        for i, aus in enumerate(info.audio_streams):
            print(f"\n🔊 音频流 #{aus.index}")
            print(f"  编码格式:   {aus.codec_name} ({aus.codec_long_name})")
            print(f"  采样率:     {aus.sample_rate} Hz")
            print(f"  声道数:     {aus.channels}")
            if aus.channel_layout:
                print(f"  声道布局:   {aus.channel_layout}")
            if aus.bit_rate:
                print(f"  码率:       {self._format_bit_rate(aus.bit_rate)}")
            if aus.sample_fmt:
                print(f"  采样格式:   {aus.sample_fmt}")

        print()

    def to_dict(self, info: VideoInfo) -> dict:
        """将视频信息转为字典"""
        return {
            "file_path": info.file_path,
            "file_name": info.file_name,
            "file_size": info.file_size,
            "file_size_human": info.file_size_human,
            "duration": info.duration,
            "duration_human": info.duration_human,
            "format_name": info.format_name,
            "format_long_name": info.format_long_name,
            "overall_bit_rate": info.overall_bit_rate,
            "video_streams": [
                {
                    "index": vs.index,
                    "codec_name": vs.codec_name,
                    "codec_long_name": vs.codec_long_name,
                    "width": vs.width,
                    "height": vs.height,
                    "frame_rate": vs.frame_rate,
                    "frame_rate_float": vs.frame_rate_float,
                    "pix_fmt": vs.pix_fmt,
                    "bit_rate": vs.bit_rate,
                    "profile": vs.profile,
                    "color_space": vs.color_space,
                    "color_transfer": vs.color_transfer,
                    "color_primaries": vs.color_primaries,
                }
                for vs in info.video_streams
            ],
            "audio_streams": [
                {
                    "index": aus.index,
                    "codec_name": aus.codec_name,
                    "codec_long_name": aus.codec_long_name,
                    "sample_rate": aus.sample_rate,
                    "channels": aus.channels,
                    "channel_layout": aus.channel_layout,
                    "bit_rate": aus.bit_rate,
                    "sample_fmt": aus.sample_fmt,
                }
                for aus in info.audio_streams
            ],
        }

    def to_json(self, info: VideoInfo, indent: int = 2) -> str:
        """将视频信息转为 JSON 字符串"""
        return json.dumps(self.to_dict(info), indent=indent, ensure_ascii=False)


def main():
    """CLI 入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description="视频源信息提取工具 - 基于 ffprobe",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python video_info.py video.mp4
  python video_info.py video.mp4 --json
  python video_info.py video1.mp4 video2.mov --json
        """
    )
    parser.add_argument("files", nargs="+", help="视频文件路径（支持多个）")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    parser.add_argument("--ffprobe", default="ffprobe", help="ffprobe 可执行文件路径")

    args = parser.parse_args()

    try:
        extractor = VideoInfoExtractor(ffprobe_path=args.ffprobe)
    except RuntimeError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)

    results = []
    for file_path in args.files:
        try:
            info = extractor.extract(file_path)
            if args.json:
                results.append(extractor.to_dict(info))
            else:
                extractor.print_info(info)
        except (FileNotFoundError, RuntimeError) as e:
            print(f"错误 [{file_path}]: {e}", file=sys.stderr)

    if args.json:
        output = results if len(results) > 1 else (results[0] if results else {})
        print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
