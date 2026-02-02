# VideoBot

电影/纪录片/剧集解说视频自动生成工具

## 作者

- **Leefee** - [GitHub](https://github.com/LeeFeee) - [X](https://x.com/leefee)

## 功能

输入视频文件和字幕文件，自动生成10分钟解说脚本，剪切匹配的视频片段，生成可导入剪映的草稿文件夹。

## 工作流程

```
视频 + 字幕
    ↓
解析字幕 → 提取时间轴和文本内容
    ↓
生成解说脚本 → 分析情节，标注关键场景（高潮/冲突/转折）
    ↓
匹配画面 → 根据脚本时间戳选择视频片段
    ↓
剪切视频 → 使用 FFmpeg 提取片段
    ↓
生成草稿 → 创建剪映可导入的 draft_content.json 和 draft_meta_info.json
```

## 安装依赖

```bash
# 安装 FFmpeg
brew install ffmpeg

# Python 3.10+ 已预装
```

## 使用方式

```bash
# 完整流程：字幕 → 脚本 → 剪切 → 草稿
python3 scripts/video_cutter.py '<视频文件>' '<字幕文件>' '~/Desktop/JianyingDraft'
python3 scripts/jianying_draft.py '~/Desktop/JianyingDraft/cut_results.json' '解说视频' '~/Desktop/JianyingDraft'
```

## 单独使用各模块

```bash
# 1. 解析字幕
python3 scripts/subtitle_parser.py '<字幕文件路径>'

# 2. 生成解说脚本
python3 scripts/script_generator.py '<字幕文件路径>' [输出文件路径]

# 3. 剪切视频
python3 scripts/video_cutter.py '<视频文件路径>' '<字幕文件>' [输出目录]

# 4. 生成剪映草稿
python3 scripts/jianying_draft.py '<剪切结果JSON>' [草稿名称] [输出目录]
```

## 输出结果

生成一个剪映草稿文件夹，包含：
- `Material/` - 视频片段素材
- `draft_content.json` - 草稿内容（轨道、素材、时间轴）
- `draft_meta_info.json` - 草稿元数据

## 导入剪映

将生成的草稿文件夹复制到剪映的草稿目录：

```
~/Library/Containers/com.jianyingpro.JianyingPro/Data/Library/Application Support/JianyingPro/User Data/Projects/
```

## License

MIT License
