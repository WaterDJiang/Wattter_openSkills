---
name: wtt-video-downloader
description: 将单个公开视频分享链接或视频直链下载为本地 MP4。用户要求保存视频、下载指定清晰度或指定 yt-dlp、GreenVideo 下载时使用。
---

# 下载公开视频

从本技能目录定位 [下载脚本](scripts/video-download)，用其绝对路径执行。保持用户当前工作目录，以便相对输出路径落在用户项目内。

在新机器上首次下载，或遇到工具找不到的错误时，先执行 [依赖检查脚本](scripts/check-deps)（`"$skill_dir/scripts/check-deps"`）。退出码为 0 即可继续；若有缺失，向用户转达脚本列出的工具和安装方式。uv 首次运行会联网为本技能准备 yt-dlp 和 Playwright，后续复用本地环境，无需用户另外安装 yt-dlp。使用 GreenVideo 时还需要 Google Chrome。

```sh
"$skill_dir/scripts/video-download" "$url" -o "$output"
```

- `skill_dir` 是本次加载的 SKILL.md 所在目录；`url` 是用户给的单视频链接。`output` 使用用户指定的 MP4 路径。用户未指定文件名时省略 `-o`，脚本会在当前目录按链接生成文件名。已有文件会触发错误。
- 默认先用 yt-dlp，失败后把链接提交给 GreenVideo 公开网页。用户要求 GreenVideo 优先时用 `--backend greenvideo-first`；指定只用某一路时用 `--backend yt-dlp` 或 `--backend greenvideo`。用户要求链接仅由本机直接处理时选 yt-dlp。
- 默认保留源尺寸。只有一个画质时直接下载；有多档时优先 480p，缺少 480p 时选最接近的一档，等距选较低档。只有用户明确限制画面高度时才传 `--max-height`（单位为像素）。每路默认超时 600 秒，可用 `--timeout` 调整。
- 退出码为 0 时，根据 stdout 的绝对路径交付可点击的本地 MP4。实际分辨率、时长和成功后端见 stderr。运行失败时给出各路的具体报错。
