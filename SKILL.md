---
name: VideoBot
description: 电影/纪录片/剧集解说视频自动生成工具。输入视频文件和字幕文件，自动生成10分钟解说脚本，剪切匹配的视频片段，生成可导入剪映的草稿文件夹。当用户需要制作解说视频时使用此 skill。
---

# VideoBot - 视频解说自动生成 Skill

自动将电影、纪录片或剧集某一集剪辑成10分钟左右的解说视频草稿。

## 使用方式

用户提供：
1. 视频文件路径（MP4/MKV等）
2. 字幕文件路径（SRT/VTT）
3. 输出目录路径（可选，默认为桌面）

## 工作流程

```
1. 解析字幕 → 提取时间轴和文本内容
2. 生成解说脚本 → 分析情节，标注关键场景（高潮/冲突/转折）
3. 匹配画面 → 根据脚本时间戳选择视频片段
4. 剪切视频 → 使用 FFmpeg 提取片段
5. 生成草稿 → 创建剪映可导入的 draft_content.json 和 draft_meta_info.json
```

## 输出结果

生成一个剪映草稿文件夹，包含：
- `Material/` - 视频片段素材
- `draft_content.json` - 草稿内容（轨道、素材、时间轴）
- `draft_meta_info.json` - 草稿元数据

## 执行脚本

```bash
# 解析字幕
python3 scripts/subtitle_parser.py '<字幕文件路径>'

# 生成解说脚本
python3 scripts/script_generator.py '<字幕文件路径>'

# 剪切视频
python3 scripts/video_cutter.py '<视频文件路径>' '<时间戳列表>'

# 生成剪映草稿
python3 scripts/jianying_draft.py '<草稿名称>' '<视频片段目录>'
```

## 技术依赖

- FFmpeg（系统需安装）
- Python 3.10+

## 解说脚本规范

- 时长：约10分钟（1500-2000字）
- 场景标注：
  - `[KEY]` - 关键场景（高潮/冲突/转折），保留完整画面
  - `[NARRATE]` - 叙述部分，用短片段拼接
