# 抖音作品查询

按需要取详情、作品文本或评论。同一次任务沿用同一份客户端。先保留原分享及各作品归属；短链展开只用于定位作品 ID。用户指定 CLI 时，平台拒绝访问或返回空结果就说明实际状态。

- 链接优先。对于 `v.douyin.com` 等分享短链，使用宿主浏览器打开原链接，从最终的抖音作品页获取真实作品 ID；检查作品类型、作者、标题。微信卡片只有作者或具体标题时可用 `douyin-open-cli search video --keyword "标题关键词" --count 5` 列候选，请用户确认目标。无标题的口令或占位卡片，请用户在抖音点“分享 → 复制链接”粘回整段。
- 详情用 `douyin-open-cli video get --video-id "$video_id"`，查看 VideoInfo / NotExistVideos 和实际指标。作品 ID 全程保留十进制精度。需要内容时先用搜索已返回的 high_quality_text，缺失再用 `douyin-open-cli video text --video-id "$video_id"`。结果标“作品解析文本”，有逐字来源再标口播稿；`video parse` 走同一接口。遇到 `item_id not available` 保留可用材料和错误，不切换同义命令重试。
- 需要评论时使用 `douyin-open-cli comment list --video-id "$video_id" --page-size 20 --page-token 0`。需要更多样本且响应有下一页时按真实游标续读。遇到重复游标或没有新样本时停止。只读到一页就按这一页归纳。同账号基准可取用户提供的数据；`video list` 查询的是当前登录者自己的作品，不能充当其他作者的基准。

查指定评论的楼中楼，用 `douyin-open-cli comment reply-list --video-id "$video_id" --comment-id "$comment_id"`。从已有结果取目标评论 ID；若只给了评论文字，先匹配真实评论，多个候选时核对对象。

将工具输出先在本地解析。核对业务状态与目标 ID；成功时向模型提供本次所需字段（如标题、指标、解析文本、评论 ID、正文及点赞数）。保留业务响应中的一份数据，跳过重复的 HTTP 包装、请求头和签名图片链接；失败时保留命令、错误原因和 LogID。
