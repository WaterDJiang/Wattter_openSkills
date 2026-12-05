---
name: wtt-video-downloader
description: 下载单条公开分享视频，提取本片文字稿并生成内容分析。用于把公开视频保存为本地 MP4、拆解其脚本与表达方式，或按要求仅下载。
---

# 下载并分析一条视频

## 下载

从本技能目录定位 [下载脚本](scripts/video-download)，保持用户的工作目录。新机器首次使用或遇到工具找不到时，Windows 运行 [依赖检查 CMD](scripts/check-deps.cmd)，macOS/Linux 运行 [依赖检查 sh](scripts/check-deps)。缺依赖时按检查结果提示用户，安装方法见 [README](README.md)。uv 自动准备 yt-dlp 和 Playwright；GreenVideo 另需 Google Chrome。

Windows 宿主用 PowerShell 执行。将 `$skill_dir` 设为已安装技能目录，读取退出码，成功后保留 stdout 中的完整路径：

```powershell
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$mp4 = uv run --script "$skill_dir\scripts\video-download" "$url" --output-dir "$output_dir"
```

macOS / Linux：

```sh
"$skill_dir/scripts/video-download" "$url" --output-dir "$output_dir"
```

- 无指定目录时省略 `--output-dir`。默认名为本地下载日、空格和来源标题，如 `20261205 视频名称.mp4`。用户明确指定文件名时用 `-o`。以 stdout 返回的实际路径为准。
- 默认先 yt-dlp，再 GreenVideo。支持 `--backend yt-dlp`、`greenvideo` 或 `greenvideo-first`。仅本机直接处理时用 yt-dlp。单档取原尺寸，多档优先 480p，缺失时取最近档，等距选较低档。显式限高用 `--max-height`，每路超时用 `--timeout`（默认 600 秒）。
- 下载失败时报告实际错误。仅在用户明确要求“只下载”时，下载成功即交付 MP4；其他情况下继续下面的单片分析。

## 取稿与校验

默认使用能支撑完整文字稿的最低成本来源，按以下顺序取材，一路够用即停止：

- 已有与本片匹配的完整字幕或可靠转写稿，直接复用，注明来源。
- 否则运行下列命令。脚本先读内嵌字幕；没有可读字幕且有音轨时，才在本机转写一次。首次转写需要下载 faster-whisper 和多语言模型。若已确认现有字幕有大片缺失，可用 `--speech` 补取原声。

```sh
"$skill_dir/scripts/read-transcript" "$mp4"
```

Windows 取稿用 `uv run --script "$skill_dir\scripts\read-transcript" "$mp4"`。各平台均按 UTF-8 保存分析 MD；在 Windows PowerShell 写文件时显式指定 UTF-8。

**默认校验只读文字。** 检查全文是否连贯，是否有明显漏段、重复或影响原意的错词。材料够用就写报告。只有影响理解的具体疑点（例如金额前后矛盾、结尾断句改变意思）才回听对应时间段；疑点涉及屏幕文字时再看该处画面。仍无法确认就标「[听不清]」或注明缺口。按已有证据分析，避免为补写镜头细节额外读图。

**画面文字与逐字精校。** 如果讲述完全依靠屏幕文字，或屏显另有承载主旨的内容，按文字发生变化的位置读取并去重，保留全部可辨原文。只有用户明确要求「逐字精校」「逐句对照原片」时才做全片音画核对。默认跳过固定频率截屏、全片 OCR 和多路重复转写。

只有标题、水印或零散识别字且无法可靠解读本片时，保留 MP4，原样提示 **不能分析，只能下载**，不创建空报告。

## 写同名 Markdown

将 MP4 路径的最后一个扩展名换成 `.md`，保存在同一文件夹。正文只写这一条作品，按以下顺序完成：

- **内容分析**放前面。标题下保留原作链接，交代这条片子讲什么。指出开头如何提出问题或建立预期，中段怎样用演示、例子或转折推进，结尾如何收束。选一两个关键细节解释表达效果，以实有台词、画面或时间点作证。只有声音证据时，仅分析能从原声支持的内容。
- **完整文字稿**放在最后。标明材料来源，按播放顺序分段保留原语言和全部可辨文字。有可靠时码再标时码。摘要、翻译、分镜推测均不能代替原稿。正文到文字稿末行结束，不附评论、观众反馈推断、下一步建议或跨片比较。
- 先写临时 MD，检查完整后发布到约定路径；保留已有文件。成功时同时链接 MD 和 MP4。单独运行下载 CLI 只负责取回视频，逐片核对与写分析由加载本技能的宿主完成。
