# 从分享内容取得作品与评论

按当前任务读取需要的数据。抖音与小红书各自复用对应账号会话。保存当前任务的原输入、目标作品及待补字段，登录成功后接着处理。登录凭据交给官方客户端或浏览器管理。将网址、查询词和作品 ID 作为独立参数传给工具，避免把转发文案拼成 shell 命令。

## 抖音

抖音作品查询默认走官方 CLI。遇到缺少授权，立即走下方扫码流程，把二维码交给用户实时操作。分享短链可以展开以识别作品 ID；详情、解析文本和评论由 CLI 查询。记录每项的真实来源。用户主动指定公开页、提供离线素材或要求核对画面时，按该请求取材。登录受阻时保留任务，报告具体原因；需要的授权未取得前，不把网页结果当作本次 CLI 交付。

- 检查 `douyin-open-cli --version`，macOS/Linux 也检查默认位置 `~/.local/bin/douyin-open-cli`。缺少客户端时按[官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)选择当前系统的安装方式；已有正文可先处理。命令参数以本机帮助及安装器附带的 `douyin-open-cli` skill 为准。
- 检查 `douyin-open-cli auth status`，有效且覆盖本次任务权限就沿用。业务请求可自动续期；确实需要授权时执行 `douyin-open-cli auth login --begin`。读取 JSON 的 `data.status`。若为 success，继续原任务；若为 pending，按配套认证文档提示用户阅读 [CLI 使用说明](https://lf3-cdn-tos.draftstatic.com/obj/ies-hotsoon-draft/microapp/86028a46-aa98-44d8-96eb-7b6add11cbe9.html)，在同一条用户可见消息中嵌入 `data.qr_image_path` 对应的实际 PNG，请用抖音扫码并回复“已确认”。宿主无法展示时提供私有附件，或返回的验证链接/同机文件位置。
- 用户确认后用同一客户端运行 `douyin-open-cli auth login --complete`。pending 按返回的 `retry_after_seconds` 等待再串行检查，过期才重发。成功后立即续办原作品。服务异常、作品不可访问和登录过期分别处理。
- 链接优先。对于 `v.douyin.com` 等分享短链，使用宿主浏览器打开原链接，从最终的抖音作品页获取真实作品 ID；检查作品类型、作者、标题。微信卡片只有作者或具体标题时可用 `douyin-open-cli search video --keyword "标题关键词" --count 5` 列候选，请用户确认目标。无标题的口令或占位卡片，请用户在抖音点“分享 → 复制链接”粘回整段。
- 详情用 `douyin-open-cli video get --video-id "$video_id"`，查看 VideoInfo / NotExistVideos 和实际指标。作品 ID 全程保留十进制精度。需要内容时先用搜索已返回的 high_quality_text，缺失再用 `douyin-open-cli video text --video-id "$video_id"`。结果标“作品解析文本”，有逐字来源再标口播稿；`video parse` 走同一接口。遇到 `item_id not available` 保留可用材料和错误，不切换同义命令重试。
- 需要评论时使用 `douyin-open-cli comment list --video-id "$video_id" --page-size 20 --page-token 0`。需要更多样本且响应有下一页时按真实游标续读。遇到重复游标或没有新样本时停止。只读到一页就按这一页归纳。同账号基准可取用户提供的数据；`video list` 查询的是当前登录者自己的作品，不能充当其他作者的基准。

## 小红书

若 `opencli doctor` 提示 `Browser Bridge extension not connected`，优先用宿主可用的浏览器读取用户提供的笔记。短链接若落在首页，只能确认分享未定位到作品；保留用户贴出的正文并请其从原笔记重新分享。

- 对 `xhslink.com` 短链在浏览器打开，取得实际笔记页。保留完整笔记 URL（含返回的 `xsec_token` 等分享参数），提取可见标题和作者核对目标。若跳到登录页，在同一会话登录后重新打开原分享。仅有笔记 ID 或参数过期，可先读正常页面，也可请用户重新复制原分享。
- 优先使用已安装的 OpenCLI，只读适配器的实际用法见 `opencli xiaohongshu note -h` 和 `opencli xiaohongshu comments -h`。将完整笔记 URL 作为下面的单个参数。第二条仅在要分析评论时运行。

```sh
opencli xiaohongshu note "$note_url" -f json
opencli xiaohongshu comments "$note_url" --limit 20 -f json
```

- 需要讨论串时按当前版本帮助启用 `--with-replies`，区分一级评论与回复。页面要求登录时复用对应浏览器会话或运行 `opencli xiaohongshu login --window foreground`，由用户在官方页面完成登录，再续办原笔记。没有适配器时，用宿主浏览器读取可见笔记及展开后可见的评论。正文成功、评论失败时分别记录；显示的评论总数与实际读到的条数分列。

## 其他链接、截图与纯粘贴

其他公开作品链接用可用的网页读取工具或正常浏览器提取标题、署名、正文及实际可见的评论，核对落地页；目录、推荐流、登录页和占位提示不能用作作品正文。纯文本按作者稿、分享摘要、观众评论和用户指令区分。截图只读可辨字句，保留回复层级；信息不足时优先利用已有部分。只有链接又无法读取时，指出缺少的具体材料，请用户粘贴正文或评论，后续可接着完成。
