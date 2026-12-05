# 小红书笔记与评论

仅在需要在线读取小红书笔记时，在运行助手的环境查找 `opencli`（macOS/Linux 用 `command -v opencli`，PowerShell 用 `Get-Command opencli -ErrorAction SilentlyContinue`）。

- 找不到命令时，直接告知用户：“当前环境找不到 OpenCLI。要通过 CLI 读取小红书笔记和评论，可以安装 `npm install -g @jackwener/opencli`。也可以直接贴笔记或评论截图。”已有可用浏览器时可继续读取公开可见内容；用户明确要求 CLI 时，保留原链接待安装后续办。
- 若 `opencli doctor` 返回 `Browser Bridge extension not connected`，提示连接 OpenCLI 的浏览器扩展，连接后可用同一命令复查。
- 短链接若落在首页，保留用户贴出的正文并请其从原笔记重新分享。

- 对 `xhslink.com` 短链在浏览器打开，取得实际笔记页。保留完整笔记 URL（含返回的 `xsec_token` 等分享参数），提取可见标题和作者核对目标。若跳到登录页，在同一会话登录后重新打开原分享。仅有笔记 ID 或参数过期，可先读正常页面，也可请用户重新复制原分享。
- 优先使用已安装的 OpenCLI，只读适配器的实际用法见 `opencli xiaohongshu note -h` 和 `opencli xiaohongshu comments -h`。将完整笔记 URL 作为下面的单个参数。第二条仅在要分析评论时运行。

```sh
opencli xiaohongshu note "$note_url" -f json
opencli xiaohongshu comments "$note_url" --limit 20 -f json
```

- 需要讨论串时按当前版本帮助启用 `--with-replies`，区分一级评论与回复。页面要求登录时复用对应浏览器会话或运行 `opencli xiaohongshu login --window foreground`，由用户在官方页面完成登录，再续办原笔记。没有适配器时，用宿主浏览器读取可见笔记及展开后可见的评论。正文成功、评论失败时分别记录；显示的评论总数与实际读到的条数分列。
