#!/usr/bin/env python3
"""
使用示例：演示 VideoInfoExtractor 的 API 调用方式
"""

from video_info import VideoInfoExtractor


def demo(file_path: str):
    extractor = VideoInfoExtractor()

    # 1. 提取视频信息
    info = extractor.extract(file_path)

    # 2. 打印可读格式
    extractor.print_info(info)

    # 3. 获取 JSON 格式
    print("📋 JSON 输出:")
    print(extractor.to_json(info))

    # 4. 直接访问字段
    print(f"\n📌 关键信息速览:")
    print(f"  时长: {info.duration:.2f}s")
    if info.video_streams:
        vs = info.video_streams[0]
        print(f"  分辨率: {vs.width}x{vs.height}")
        print(f"  帧率: {vs.frame_rate_float:.2f} fps")
        print(f"  编码: {vs.codec_name}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print(f"用法: python {sys.argv[0]} <视频文件路径>")
        sys.exit(1)
    demo(sys.argv[1])
