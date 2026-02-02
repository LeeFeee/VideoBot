#!/usr/bin/env python3
"""
字幕解析模块
支持 SRT 和 VTT 格式
输出统一格式：JSON 数组，每项包含 {start, end, text}
"""

import json
import re
import sys
from pathlib import Path


def parse_srt_time(time_str):
    """将 SRT 时间戳转换为秒"""
    # SRT 格式: 00:00:01,500
    h, m, s_ms = time_str.split(':')
    s, ms = s_ms.split(',')
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def parse_vtt_time(time_str):
    """将 VTT 时间戳转换为秒"""
    # VTT 格式: 00:00:01.500 或 00:01.500
    parts = time_str.split(':')
    if len(parts) == 3:
        h, m, s_ms = parts
        s, ms = s_ms.split('.')
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    else:
        m, s_ms = parts
        s, ms = s_ms.split('.')
        return int(m) * 60 + int(s) + int(ms) / 1000


def parse_srt(content):
    """解析 SRT 格式字幕"""
    entries = []
    blocks = re.split(r'\n\s*\n', content.strip())

    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) < 3:
            continue

        # 解析时间轴行: 00:00:01,500 --> 00:00:04,000
        time_line = lines[1]
        match = re.match(r'(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})', time_line)
        if not match:
            continue

        start = parse_srt_time(match.group(1))
        end = parse_srt_time(match.group(2))
        text = '\n'.join(lines[2:]).strip()

        entries.append({
            'start': round(start, 3),
            'end': round(end, 3),
            'text': text
        })

    return entries


def parse_vtt(content):
    """解析 VTT 格式字幕"""
    entries = []
    lines = content.strip().split('\n')

    # 跳过头部
    i = 0
    while i < len(lines) and not lines[i].strip().startswith('-->'):
        i += 1

    current_entry = None

    while i < len(lines):
        line = lines[i].strip()

        # 解析时间轴行
        if '-->' in line:
            match = re.match(r'(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3})', line)
            if match:
                start = parse_vtt_time(match.group(1))
                end = parse_vtt_time(match.group(2))
                current_entry = {'start': round(start, 3), 'end': round(end, 3), 'text': ''}
                i += 1
                continue

        # 收集文本内容
        if current_entry is not None:
            if line and not line.startswith('NOTE') and not line.startswith('STYLE'):
                if current_entry['text']:
                    current_entry['text'] += '\n' + line
                else:
                    current_entry['text'] = line
            elif current_entry['text']:  # 空行表示结束
                entries.append(current_entry)
                current_entry = None

        i += 1

    if current_entry and current_entry['text']:
        entries.append(current_entry)

    return entries


def parse_subtitle(file_path):
    """根据文件扩展名解析字幕文件"""
    path = Path(file_path)

    if not path.exists():
        print(f"错误: 文件不存在 - {file_path}", file=sys.stderr)
        return []

    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    ext = path.suffix.lower()

    if ext == '.srt':
        return parse_srt(content)
    elif ext == '.vtt':
        return parse_vtt(content)
    else:
        print(f"错误: 不支持的字幕格式 - {ext}", file=sys.stderr)
        return []


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python3 subtitle_parser.py <字幕文件路径>", file=sys.stderr)
        sys.exit(1)

    subtitle_file = sys.argv[1]
    entries = parse_subtitle(subtitle_file)

    # 输出 JSON 格式
    print(json.dumps(entries, ensure_ascii=False, indent=2))
