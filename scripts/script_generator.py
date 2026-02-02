#!/usr/bin/env python3
"""
解说脚本生成模块
分析字幕内容，生成10分钟解说脚本
标注关键场景（高潮/冲突/转折点）
"""

import json
import sys
import re
from pathlib import Path


def analyze_subtitle_content(entries):
    """分析字幕内容，提取关键信息"""
    if not entries:
        return {'total_duration': 0, 'scene_count': 0, 'key_phrases': []}

    total_duration = entries[-1]['end'] - entries[0]['start']
    scene_count = len(entries)

    # 提取关键词汇（简单统计）
    all_text = ' '.join([e['text'] for e in entries])
    words = re.findall(r'[\w]+', all_text.lower())

    return {
        'total_duration': round(total_duration, 1),
        'scene_count': scene_count,
        'word_count': len(words),
        'start_time': entries[0]['start'],
        'end_time': entries[-1]['end']
    }


def generate_script_structure(entries, target_duration=600):
    """
    生成解说脚本结构

    Args:
        entries: 字幕条目列表
        target_duration: 目标时长（秒），默认600秒=10分钟

    Returns:
        脚本结构，包含各个片段的信息
    """
    if not entries:
        return []

    analysis = analyze_subtitle_content(entries)
    total_duration = analysis['total_duration']

    # 计算压缩比例
    compression_ratio = target_duration / total_duration if total_duration > 0 else 1

    # 简单策略：均匀采样，保留开头结尾
    # 每 N 个字幕取一个
    step = max(1, int(len(entries) * compression_ratio))

    script_segments = []

    # 开头部分（前5%）
    intro_end = int(len(entries) * 0.05)
    for i in range(min(5, intro_end)):
        if i < len(entries):
            script_segments.append({
                'type': 'NARRATE',
                'start_time': entries[i]['start'],
                'end_time': entries[i]['end'],
                'original_text': entries[i]['text'],
                'instruction': '开场介绍，配合画面'
            })

    # 中间部分（均匀采样）
    for i in range(intro_end, len(entries) - 10, step):
        entry = entries[i]

        # 检测是否是关键场景（通过文本特征）
        is_key_scene = detect_key_scene(entry['text'], entries, i)

        segment_type = 'KEY' if is_key_scene else 'NARRATE'

        script_segments.append({
            'type': segment_type,
            'start_time': entry['start'],
            'end_time': entry['end'],
            'original_text': entry['text'],
            'instruction': '保留完整画面' if is_key_scene else '精选画面拼接'
        })

    # 结尾部分（最后5%）
    outro_start = max(0, len(entries) - int(len(entries) * 0.05))
    for i in range(outro_start, len(entries)):
        if i < len(entries):
            script_segments.append({
                'type': 'NARRATE',
                'start_time': entries[i]['start'],
                'end_time': entries[i]['end'],
                'original_text': entries[i]['text'],
                'instruction': '结尾总结'
            })

    return script_segments


def detect_key_scene(text, entries, index):
    """
    检测是否是关键场景

    通过以下特征判断：
    - 文本长度（关键场景通常对话较多）
    - 情感词汇
    - 前后内容变化
    """
    # 情感/冲突相关关键词
    key_words = [
        '不', '没', '别', '不要', '不可能', '为什么', '怎么', '什么',
        '爱', '恨', '杀', '死', '救', '跑', '追', '逃', '发现',
        '真相', '秘密', '终于', '原来', '竟然', '居然',
        'fight', 'kill', 'love', 'hate', 'discover', 'reveal',
        '突然', '震惊', '惊讶', '紧张', '危险', '危机'
    ]

    text_lower = text.lower()

    # 检查关键词
    for word in key_words:
        if word in text_lower:
            return True

    # 检查文本长度（较长的对话可能是关键场景）
    if len(text) > 50:
        return True

    # 检查前后字幕时间差（场景变化）
    if index > 0 and index < len(entries) - 1:
        gap = entries[index]['start'] - entries[index - 1]['end']
        if gap > 2:  # 超过2秒的空白可能是场景转换
            return True

    return False


def format_script_for_review(segments):
    """生成用于人工审核的脚本文本"""
    output = []
    output.append("# 视频解说脚本\n")
    output.append(f"总片段数: {len(segments)}\n")
    output.append("---\n\n")

    for i, seg in enumerate(segments, 1):
        type_label = "🔑 关键场景" if seg['type'] == 'KEY' else "📝 叙述"
        output.append(f"## 片段 {i} {type_label}")
        output.append(f"**时间**: {seg['start_time']}s - {seg['end_time']}s")
        output.append(f"**类型**: {seg['type']}")
        output.append(f"**原始字幕**: {seg['original_text']}")
        output.append(f"**处理方式**: {seg['instruction']}")
        output.append("")

    return '\n'.join(output)


def save_script_json(segments, output_path):
    """保存脚本为 JSON 格式"""
    script_data = {
        'metadata': {
            'segment_count': len(segments),
            'total_duration': sum(s['end_time'] - s['start_time'] for s in segments)
        },
        'segments': segments
    }

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(script_data, f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python3 script_generator.py <字幕文件路径> [输出文件路径]", file=sys.stderr)
        sys.exit(1)

    subtitle_file = sys.argv[1]

    # 读取字幕（调用解析模块）
    import subprocess
    result = subprocess.run(
        ['python3', Path(__file__).parent.parent / 'scripts' / 'subtitle_parser.py', subtitle_file],
        capture_output=True, text=True
    )

    if result.returncode != 0:
        print(f"解析字幕失败: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    entries = json.loads(result.stdout)

    # 生成脚本结构
    segments = generate_script_structure(entries)

    # 输出 JSON 格式
    print(json.dumps({
        'metadata': analyze_subtitle_content(entries),
        'segments': segments
    }, ensure_ascii=False, indent=2))

    # 如果指定了输出文件，同时保存可读格式
    if len(sys.argv) >= 3:
        output_path = sys.argv[2]
        save_script_json(segments, output_path.with_suffix('.json'))

        review_path = output_path.with_suffix('.md')
        with open(review_path, 'w', encoding='utf-8') as f:
            f.write(format_script_for_review(segments))

        print(f"\n脚本已保存到: {output_path.with_suffix('.json')}")
        print(f"预览已保存到: {review_path}")
