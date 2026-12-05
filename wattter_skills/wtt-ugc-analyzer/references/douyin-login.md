# 抖音 CLI 安装与扫码

- 检查 `douyin-open-cli --version`，macOS/Linux 也检查默认位置 `~/.local/bin/douyin-open-cli`。缺少客户端时按[官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)选择当前系统的安装方式；已有正文可先处理。命令参数以本机帮助及安装器附带的 `douyin-open-cli` skill 为准。
- 检查 `douyin-open-cli auth status`，有效且覆盖本次任务权限就沿用。业务请求可自动续期；确实需要授权时执行 `douyin-open-cli auth login --begin`。读取 JSON 的 `data.status`。若为 success，继续原任务；若为 pending，按配套认证文档提示用户阅读 [CLI 使用说明](https://lf3-cdn-tos.draftstatic.com/obj/ies-hotsoon-draft/microapp/86028a46-aa98-44d8-96eb-7b6add11cbe9.html)，在同一条用户可见消息中嵌入 `data.qr_image_path` 对应的实际 PNG，请用抖音扫码并回复“已确认”。宿主无法展示时提供私有附件，或返回的验证链接/同机文件位置。
- 用户确认后用同一客户端运行 `douyin-open-cli auth login --complete`。pending 按返回的 `retry_after_seconds` 等待再串行检查，过期才重发。成功后立即续办原作品。服务异常、作品不可访问和登录过期分别处理。
