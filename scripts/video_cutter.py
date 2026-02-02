#!/usr/bin/env python3
"""
视频片段剪切模块
根据脚本时间戳剪切视频片段
使用 FFmpeg 进行视频处理
"""

import json
import sys
import subprocess
import re
from pathlib import Path


def time_to_ffmpeg(seconds):
    """将秒数转换为 FFmpeg 时间格式 HH:MM:SS.mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"


def check_ffmpeg():
    """检查 FFmpeg 是否可用"""
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def cut_video_segment(input_video, output_path, start_time, end_time):
    """
    使用 FFmpeg 剪切视频片段

    Args:
        input_video: 输入视频文件路径
        output_path: 输出文件路径
        start_time: 开始时间（秒）
        end_time: 结束时间（秒）

    Returns:
        是否成功
    """
    start_ffmpeg = time_to_ffmpeg(start_time)
    duration = end_time - start_time

    # 确保输出目录存在
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # FFmpeg 命令
    # -ss: 开始时间
    # -t: 持续时间
    # -c:v libx264: 视频编码器
    # -c:a aac: 音频编码器
    cmd = [
        'ffmpeg',
        '-ss', start_ffmpeg,
        '-i', str(input_video),
        '-t', str(duration),
        '-c:v', 'libx264',
        '-c:a', 'aac',
        '-y',  # 覆盖输出文件
        str(output_path)
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5分钟超时
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False


def batch_cut_segments(video_path, segments, output_dir):
    """
    批量剪切视频片段

    Args:
        video_path: 输入视频文件路径
        segments: 片段列表，每个包含 {start_time, end_time, type}
        output_dir: 输出目录

    Returns:
        剪切结果列表
    """
    output_dir = Path(output_dir)
    material_dir = output_dir / 'Material'
    material_dir.mkdir(parents=True, exist_ok=True)

    results = []

    for i, segment in enumerate(segments):
        start = segment['start_time']
        end = segment['end_time']
        seg_type = segment.get('type', 'NARRATE')

        # 输出文件名
        type_prefix = 'KEY' if seg_type == 'KEY' else 'NR'
        output_file = material_dir / f"segment_{i:04d}_{type_prefix}.mp4"

        # 剪切视频
        success = cut_video_segment(video_path, output_file, start, end)

        results.append({
            'index': i,
            'type': seg_type,
            'start_time': start,
            'end_time': end,
            'output_file': str(output_file),
            'success': success
        })

        print(f"{'✓' if success else '✗'} 片段 {i}: {start:.1f}s - {end:.1f}s ({seg_type})")

    return results


def load_script_from_json(script_path):
    """从 JSON 文件加载脚本"""
    with open(script_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('segments', [])


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("用法: python3 video_cutter.py <视频文件路径> <脚本JSON或字幕文件> [输出目录]", file=sys.stderr)
        print("\n说明:", file=sys.stderr)
        print("  - 如果提供的是 JSON 脚本文件，直接使用其中的时间戳", file=sys.stderr)
        print("  - 如果提供的是字幕文件，先生成脚本再剪切", file=sys.stderr)
        sys.exit(1)

    # 检查 FFmpeg
    if not check_ffmpeg():
        print("错误: FFmpeg 未安装或不在 PATH 中", file=sys.stderr)
        print("请安装 FFmpeg: brew install ffmpeg", file=sys.stderr)
        sys.exit(1)

    video_path = Path(sys.argv[1])

    if not video_path.exists():
        print(f"错误: 视频文件不存在 - {video_path}", file=sys.stderr)
        sys.exit(1)

    script_path = Path(sys.argv[2])

    # 输出目录
    if len(sys.argv) >= 4:
        output_dir = Path(sys.argv[3])
    else:
        output_dir = Path('~/Desktop/JianyingDraft').expanduser()

    # 加载脚本
    segments = []

    if script_path.suffix == '.json':
        segments = load_script_from_json(script_path)
    else:
        # 先生成脚本
        print(f"正在解析字幕: {script_path}")
        script_gen = Path(__file__).parent.parent / 'scripts' / 'script_generator.py'
        result = subprocess.run(
            ['python3', str(script_gen), str(script_path)],
            capture_output=True, text=True
        )

        if result.returncode != 0:
            print(f"生成脚本失败: {result.stderr}", file=sys.stderr)
            sys.exit(1)

        script_data = json.loads(result.stdout)
        segments = script_data.get('segments', [])

    if not segments:
        print("错误: 没有获取到任何片段", file=sys.stderr)
        sys.exit(1)

    # 剪切视频
    print(f"\n开始剪切视频: {video_path.name}")
    print(f"输出目录: {output_dir}")
    print(f"片段数量: {len(segments)}\n")

    results = batch_cut_segments(video_path, segments, output_dir)

    # 保存结果
    result_file = output_dir / 'cut_results.json'
    with open(result_file, 'w', encoding='utf-8') as f:
        json.dump({
            'video_file': str(video_path),
            'output_dir': str(output_dir),
            'total_segments': len(results),
            'successful_segments': sum(1 for r in results if r['success']),
            'segments': results
        }, f, ensure_ascii=False, indent=2)

    print(f"\n完成！结果已保存到: {result_file}")
