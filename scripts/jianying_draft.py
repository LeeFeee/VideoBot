#!/usr/bin/env python3
"""
剪映草稿生成模块
生成可导入剪映的 draft_content.json 和 draft_meta_info.json
"""

import json
import sys
import uuid
import time
from pathlib import Path
from datetime import datetime


def generate_id():
    """生成剪映格式的 ID"""
    return uuid.uuid4().hex[:24]


class JianYingDraft:
    """剪映草稿生成器"""

    def __init__(self, draft_name, output_dir):
        self.draft_name = draft_name
        self.output_dir = Path(output_dir)
        self.draft_folder = self.output_dir / draft_name
        self.draft_folder.mkdir(parents=True, exist_ok=True)

        # 素材目录
        self.material_dir = self.draft_folder / 'Material'
        self.material_dir.mkdir(parents=True, exist_ok=True)

        # 初始化草稿数据结构
        self._init_draft_content()
        self._init_draft_meta_info()

        # 素材计数器
        self.material_index = 0
        self.segment_count = 0

    def _init_draft_content(self):
        """初始化 draft_content.json"""
        self.draft_content = {
            "id": generate_id(),
            "materials": {
                "texts": [],
                "filters": [],
                "stickers": [],
                "handwritings": [],
                "canvases": [],
                "videos": [],
                "audios": [],
                "stickers_3d": []
            },
            "tracks": []
        }

    def _init_draft_meta_info(self):
        """初始化 draft_meta_info.json"""
        self.draft_meta_info = {
            "id": generate_id(),
            "draft_name": self.draft_name,
            "draft_cover_path": "",
            "draft_removable_storage_device": "",
            "draft_root_path": str(self.draft_folder),
            "draft_fold_path": str(self.draft_folder).replace('\\', '/'),
            "tm_draft_create": int(time.time() * 1000000),
            "tm_draft_modified": int(time.time() * 1000000),
            "draft_canvas_duration": 600000000,  # 10分钟，单位微秒
            "draft_timeline_materials_size_": 0,
            "draft_materials": [
                {"type": "videos", "value": []},
                {"type": "audios", "value": []},
                {"type": "texts", "value": []},
                {"type": "stickers", "value": []},
                {"type": "filters", "value": []},
                {"type": "handwritings", "value": []},
                {"type": "canvases", "value": []},
                {"type": "stickers_3d", "value": []}
            ]
        }

    def add_video_segment(self, video_file, duration, original_text=""):
        """
        添加视频片段到时间轴

        Args:
            video_file: 视频文件路径
            duration: 片段时长（秒）
            original_text: 原始字幕文本（用于添加字幕轨道）
        """
        video_path = Path(video_file)
        if not video_path.exists():
            print(f"警告: 视频文件不存在 - {video_file}")
            return

        rel_path = f"Material/{video_path.name}"
        duration_us = int(duration * 1000000)  # 转换为微秒
        material_id = generate_id()

        # 添加到 materials
        video_material = {
            "id": material_id,
            "path": rel_path.replace('\\', '/'),
            "duration": duration_us,
            "width": 1920,
            "height": 1080,
            "type": "video"
        }
        self.draft_content["materials"]["videos"].append(video_material)

        # 添加到元数据
        meta_video = {
            "id": material_id,
            "name": video_path.stem,
            "path": str(self.draft_folder / rel_path).replace('\\', '/'),
            "duration": duration_us,
            "width": 1920,
            "height": 1080
        }
        self.draft_meta_info["draft_materials"][0]["value"].append(meta_video)

        # 添加到视频轨道
        track_id = generate_id()
        segment_id = generate_id()

        # 当前总时长
        current_time = self.segment_count * 5000000  # 假设每个片段间隔

        track_segment = {
            "id": segment_id,
            "material_id": material_id,
            "target_timerange": {
                "start": current_time,
                "duration": duration_us
            },
            "source_timerange": {
                "start": 0,
                "duration": duration_us
            },
            "is_ref_video": False
        }

        # 添加或更新视频轨道
        if not self.draft_content["tracks"]:
            video_track = {
                "id": track_id,
                "type": "video",
                "segments": []
            }
            self.draft_content["tracks"].append(video_track)

        self.draft_content["tracks"][0]["segments"].append(track_segment)

        # 如果有字幕，添加文字轨道
        if original_text:
            self._add_subtitle(original_text, current_time, duration_us)

        self.segment_count += 1

    def _add_subtitle(self, text, start_time, duration):
        """添加字幕到文字轨道"""
        text_id = generate_id()
        segment_id = generate_id()

        # 字幕素材
        text_material = {
            "id": text_id,
            "content": text,
            "styles": {
                "font_family": "SimHei",
                "font_size": 48,
                "color": "#FFFFFF",
                "stroke_color": "#000000",
                "stroke_width": 2,
                "alignment": "center"
            }
        }
        self.draft_content["materials"]["texts"].append(text_material)

        # 字幕片段
        text_segment = {
            "id": segment_id,
            "material_id": text_id,
            "target_timerange": {
                "start": start_time,
                "duration": duration
            },
            "transform": {
                "x": 960,
                "y": 900,
                "scale_x": 1,
                "scale_y": 1,
                "rotation": 0
            }
        }

        # 添加或更新文字轨道
        text_track = None
        for track in self.draft_content["tracks"]:
            if track["type"] == "text":
                text_track = track
                break

        if text_track is None:
            text_track = {
                "id": generate_id(),
                "type": "text",
                "segments": []
            }
            self.draft_content["tracks"].append(text_track)

        text_track["segments"].append(text_segment)

    def add_subtitles_from_script(self, script_json_path):
        """从脚本 JSON 添加字幕"""
        with open(script_json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        segments = data.get('segments', [])

        for i, seg in enumerate(segments):
            text = seg.get('original_text', '')
            start = seg.get('start_time', i * 5)
            duration = seg.get('end_time', start + 5) - start

            if text:
                self._add_subtitle(text, int(start * 1000000), int(duration * 1000000))

    def save(self):
        """保存草稿文件"""
        # 更新总时长
        total_duration = 0
        for track in self.draft_content["tracks"]:
            if track["type"] == "video" and track["segments"]:
                last_seg = track["segments"][-1]
                total_duration = max(total_duration,
                    last_seg["target_timerange"]["start"] +
                    last_seg["target_timerange"]["duration"])

        self.draft_meta_info["draft_canvas_duration"] = total_duration

        # 保存 draft_content.json
        content_file = self.draft_folder / "draft_content.json"
        with open(content_file, 'w', encoding='utf-8') as f:
            json.dump(self.draft_content, f, ensure_ascii=False, indent=2)

        # 保存 draft_meta_info.json
        meta_file = self.draft_folder / "draft_meta_info.json"
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(self.draft_meta_info, f, ensure_ascii=False, indent=2)

        return str(self.draft_folder)


def create_draft_from_results(cut_results_json, draft_name, output_dir):
    """
    从剪切结果创建剪映草稿

    Args:
        cut_results_json: 剪切结果 JSON 文件路径
        draft_name: 草稿名称
        output_dir: 输出目录

    Returns:
        草稿文件夹路径
    """
    # 读取剪切结果
    with open(cut_results_json, 'r', encoding='utf-8') as f:
        cut_results = json.load(f)

    # 创建草稿
    draft = JianYingDraft(draft_name, output_dir)

    # 添加视频片段
    for seg in cut_results.get('segments', []):
        if seg.get('success'):
            video_file = seg.get('output_file')
            duration = seg.get('end_time', 5) - seg.get('start_time', 0)
            draft.add_video_segment(video_file, duration)

    # 保存草稿
    draft_path = draft.save()
    return draft_path


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python3 jianying_draft.py <剪切结果JSON> [草稿名称] [输出目录]", file=sys.stderr)
        sys.exit(1)

    cut_results_json = Path(sys.argv[1])

    if not cut_results_json.exists():
        print(f"错误: 剪切结果文件不存在 - {cut_results_json}", file=sys.stderr)
        sys.exit(1)

    # 草稿名称
    if len(sys.argv) >= 3:
        draft_name = sys.argv[2]
    else:
        draft_name = f"解说视频_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    # 输出目录
    if len(sys.argv) >= 4:
        output_dir = Path(sys.argv[3])
    else:
        output_dir = Path('~/Desktop/JianyingDraft').expanduser()

    # 创建草稿
    draft_path = create_draft_from_results(cut_results_json, draft_name, output_dir)

    print(f"\n✓ 剪映草稿已生成!")
    print(f"草稿路径: {draft_path}")
    print(f"\n请将此文件夹复制到剪映的草稿目录中:")
    print(f"  ~/Library/Containers/com.jianyingpro.JianyingPro/Data/Library/Application Support/JianyingPro/User Data/Projects/")
