# 公开视频下载 · wtt-video-downloader

把一条公开视频链接保存为本地 MP4。安装后可以直接对助手说：

> 用 wtt-video-downloader 下载这个视频，保存到我的下载文件夹：https://x.com/lemomo_ai/status/2128806523472343444

## 安装与首次检查

单独安装时，将整个 `wtt-video-downloader` 文件夹放入助手的技能目录，保留 [SKILL.md](SKILL.md) 和 `scripts/` 的相对位置。通过本仓库统一部署的用户可直接使用已安装的技能。

首次通过助手下载时，助手会先检查本机环境。手动运行时，在包含本 README 的目录执行：

```sh
./scripts/check-deps
```

检查会指出缺少的命令及安装方式。本机需要 uv、ffmpeg 和 ffprobe，后两项由 FFmpeg 提供。首次下载时，uv 会联网把 yt-dlp 和 Playwright 安装到本机隔离环境，之后复用。仅当使用 GreenVideo 路线时需要 Google Chrome。[uv 脚本依赖说明](https://docs.astral.sh/uv/guides/scripts/)

## 在终端下载

以下命令从本技能目录运行，将成片保存到下载文件夹：

```sh
./scripts/video-download 'https://x.com/lemomo_ai/status/2128806523472343444' -o "$HOME/Downloads/clip.mp4"
```

省略 `-o` 时，文件保存在运行命令的当前目录，文件名按链接生成。若目标文件已存在，请换一个文件名。下载成功后，终端会输出文件的绝对路径。

| 需要什么 | 怎么设置 |
| --- | --- |
| 自动选择后端 | 默认先用本机 yt-dlp 从源站下载，失败后把链接提交给 GreenVideo 网页 |
| 只用本机 yt-dlp | 加 `--backend yt-dlp`，链接只交给 yt-dlp 处理 |
| 优先或仅用 GreenVideo | 加 `--backend greenvideo-first` 或 `--backend greenvideo` |
| 选择画质 | 默认保留单档视频的源尺寸；多档优先 480p，缺少 480p 时取最接近的一档，等距取较低档 |
| 限制实际画面高度 | 例如 `--max-height 1080`。该值按画面高度计算，720×1280 竖屏的高度是 1280 |
| 调整等待时间 | 每个后端默认 600 秒，例如 `--timeout 900` 可延长到 15 分钟 |

脚本调用方可以从 stdout 读取成功路径，从 stderr 读取进度、实际分辨率和错误。全部参数见 `./scripts/video-download --help`。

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
