# 公开视频下载 · wtt-video-downloader

下载一条公开视频，提取其文字稿，并生成同名的单片分析。安装后可以直接对助手说：

> 用 wtt-video-downloader 下载并分析这个视频，保存到我的下载文件夹：https://x.com/lemomo_ai/status/2128806523472343444

## 一次调用会得到什么

说「帮我拆解这个视频」会得到 MP4 和同目录的同名 MD，例如 `20261205 视频名称.mp4` 和 `20261205 视频名称.md`。说「只下载」可只保留视频。

| 拆解报告栏目 | 写什么 |
| --- | --- |
| 值得学的一招 | 一句话点出作者用了什么具体做法，它让人期待什么或重新理解了什么。 |
| 原片怎么做 | 按原片的实际变化逐行拆到收尾。每行写节点、可核对的动作或原话，以及这一步如何改变、延续或兑现前面的预期。 |
| 完整文字稿 | 标明来源，按播放顺序保留全部可辨原文。 |

每份报告只分析这一部作品，到文字稿末行结束。查看[单片拆解卡模板](references/single-video-card.md)。

**默认按最低成本校验。** 有同片完整字幕或可靠文字稿就直接使用；缺稿时先读内嵌字幕，再按需做一次本地语音转写。文字连贯、覆盖完整即可分析。遇到影响意思的数字、错词或缺句，只复核对应片段。纯屏显视频按文字变化取稿，同一句只读一次。需要全片逐句对照时，在请求中加「逐字精校」。

首次本地转写会下载 faster-whisper 和多语言 base 模型，音视频留在本机。无法可靠解读时，保留 MP4 并提示「不能分析，只能下载」。[取稿脚本](scripts/read-transcript)

## 安装与首次检查

单独安装时，将整个 `wtt-video-downloader` 文件夹放入助手的技能目录，保留 [SKILL.md](SKILL.md)、`scripts/` 和 `references/` 的相对位置。通过本仓库统一部署的用户可直接使用已安装的技能。

首次通过助手下载时，助手会先检查本机环境。手动运行以下命令时，先打开包含本 README 的目录。

### Windows（PowerShell）

把整个技能文件夹复制到能执行本机命令的助手的技能目录。打开 PowerShell，运行依赖检查：

```powershell
.\scripts\check-deps.cmd
```

按检查结果安装缺项。FFmpeg 包同时提供 ffmpeg 和 ffprobe。安装后重开 PowerShell；从助手调用时也重启助手，再运行一次检查。

```powershell
winget install --id astral-sh.uv --exact
winget install --id Gyan.FFmpeg --exact
```

如果设备上没有 WinGet，可按官方说明安装并把可执行文件加入 PATH。[uv 安装说明](https://docs.astral.sh/uv/getting-started/installation/) · [FFmpeg Windows 下载](https://ffmpeg.org/download.html) · [WinGet 的 FFmpeg 包](https://github.com/microsoft/winget-pkgs/tree/master/manifests/g/Gyan/FFmpeg)

以下示例下载视频，再用下载命令返回的实际路径提取文字稿。使用系统自带的 Windows PowerShell 5.1 时，第一行让它按 UTF-8 接收中文路径。需要 GreenVideo 兜底时，另装 Google Chrome。

```powershell
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$url = 'https://x.com/lemomo_ai/status/2128806523472343444'
$mp4 = uv run --script ".\scripts\video-download" "$url" --output-dir "$HOME\Downloads"
if ($LASTEXITCODE -eq 0) { uv run --script ".\scripts\read-transcript" "$mp4" }
```

### macOS / Linux

```sh
./scripts/check-deps
```

检查会指出缺少的命令及安装方式。本机需要 uv、ffmpeg 和 ffprobe，后两项由 FFmpeg 提供。首次下载时，uv 会联网把 yt-dlp 和 Playwright 安装到本机隔离环境，之后复用。仅当使用 GreenVideo 路线时需要 Google Chrome。[uv 脚本依赖说明](https://docs.astral.sh/uv/guides/scripts/)

## 下载参数

macOS / Linux 的下载示例：

```sh
./scripts/video-download 'https://x.com/lemomo_ai/status/2128806523472343444' --output-dir "$HOME/Downloads"
```

省略 `--output-dir` 时保存到当前目录。默认文件名为 `YYYYMMDD 来源标题.mp4`，同名自动加序号；来源没有可用标题时使用日期和链接标识。显式文件名仍可用 `-o clip.mp4`。下载成功时终端输出实际路径。

终端下载命令只生成 MP4。要查看字幕或语音初稿，运行 `./scripts/read-transcript "视频路径.mp4"`；要生成完整 MD，请通过助手调用本技能。

| 需要什么 | 怎么设置 |
| --- | --- |
| 自动选择后端 | 默认先用本机 yt-dlp 从源站下载，失败后把链接提交给 GreenVideo 网页 |
| 只用本机 yt-dlp | 加 `--backend yt-dlp`，链接只交给 yt-dlp 处理 |
| 优先或仅用 GreenVideo | 加 `--backend greenvideo-first` 或 `--backend greenvideo` |
| 选择画质 | 默认保留单档视频的源尺寸；多档优先 480p，缺少 480p 时取最接近的一档，等距取较低档 |
| 限制实际画面高度 | 例如 `--max-height 1080`。该值按画面高度计算，720×1280 竖屏的高度是 1280 |
| 调整等待时间 | 每个后端默认 600 秒，例如 `--timeout 900` 可延长到 15 分钟 |

脚本调用方可以从 stdout 读取成功路径，从 stderr 读取进度、实际分辨率和错误。两个平台的下载参数相同，可在下载命令后加 `--help` 查看。

## 可以粘贴哪些链接？

| 链接类型 | 常见网站与地址形式 |
| --- | --- |
| 单条视频播放页 | YouTube 的 `watch?v=…`、`youtu.be/…`、`/shorts/…`；B 站的 `bilibili.com/video/BV…`；Vimeo 的 `vimeo.com/数字ID` |
| 含视频的社交帖子、短视频 | X 的 `x.com/用户名/status/数字ID`；Instagram 的 `/reel/…` 或视频帖；TikTok 的 `/@用户名/video/数字ID`；抖音的 `douyin.com/video/数字ID`；微博视频帖、小红书视频笔记 |
| 直播回放 | 已发布的 Twitch 回放，如 `twitch.tv/videos/数字ID` |
| 媒体文件或点播清单 | 可直接访问的 MP4 文件、HLS（`.m3u8`）或 DASH（`.mpd`）点播清单，内容须含可下载的视频轨 |
| 嵌有视频的普通网页 | 新闻或博客文章内嵌受支持的播放器时，可以尝试直接传文章地址；能否解析取决于网页怎样提供视频 |

本项目已用 yt-dlp 下载 X 视频帖、MP4 直链和 HLS 点播样片。微信视频号的 `weixin.qq.com/sph/…` 和 Vimeo 的测试样片通过 GreenVideo 下载成功。网站要求登录、限制地区或更换播放器时，同平台的其他链接可能得到不同结果。2026-12-05 核对的 yt-dlp 版本为 `2026.11.23`。[官方完整支持清单](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md) · [核对版本](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.11.23)

每次提交一条公开 HTTP(S) 视频链接。下载合集中的某一集时，请复制该集的播放页。此入口用于生成单条 MP4，使用公开访问方式，不接收登录 Cookie。
