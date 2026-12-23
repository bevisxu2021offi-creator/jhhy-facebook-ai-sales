# Facebook 官方接入审核 · 2026-12-23

推荐单一路径为 Facebook 主页 → Meta Webhook → Chatwoot Facebook Channel → AgentBot → 内网签名转发 → Bridge → 人工审核 → Chatwoot Messages API → Messenger。现有实现截至 Bridge 只读入站及本地模拟审核。没有公网入口、真实 Page 绑定或可调用的真实发送按钮。插件 /assist 无持久化，不订阅 Webhook，不写入官方会话或创建发送任务。

## 源码与配置

1. 在 Meta Developers 建立企业用途应用，关联具备管理权的 Page，按后台选择 Messenger、Facebook Login、Webhook 用例。准备隐私政策、数据删除入口、回调域名和测试账号。Chatwoot 配置 FB_APP_ID、FB_APP_SECRET、FB_VERIFY_TOKEN，重启后在 Inbox 通过 Facebook 登录选择主页。使用管理员授权获取 Page Access Token，在 Chatwoot 管理及撤销重授权，检查数据库加密配置，禁止把 Token 写入 Bridge 前端和日志。
2. 公网仅开放 HTTPS GET/POST /bot 给验证和事件投递。由专用反向代理转发到 Chatwoot，保留原始请求体和签名头。需要另行配置 OAuth 回跳。禁止暴露 8765、数据库、Redis、AgentBot 或后台。在无公网地址的本地环境，经批准后才启用受限隧道。当前未创建隧道。
3. config/routes.rb 挂载 Integrations::Facebook::WebhookServer 到 bot。lib/integrations/facebook/webhook_server.rb 的 check_integrity 在缺 App Secret 时拒绝并委托父类校验，部署时验证 X-Hub-Signature-256、challenge 和错误签名拒绝。app/models/channel/facebook_page.rb 保存 Page 和用户 Token，订阅 messages、message_echoes、message_reads、message_deliveries、standby、messaging_handovers、messaging_postbacks 等。app/services/facebook/send_on_facebook_service.rb 通过 Bot.deliver 发送文本、快速回复和附件，保存 message_id 为 source_id，处理失败、失效及超时。不能将 HUMAN_AGENT 例外用于自动追销。
4. [Chatwoot 配置文档](https://developers.chatwoot.com/self-hosted/configuration/features/integrations/facebook-channel-setup)列出 pages_messaging、pages_show_list、pages_manage_metadata、pages_read_engagement 和 Business Asset User Profile Access 等，按实际用途申请最小集合。正式开放给非角色用户前核实 App Review、Advanced Access、企业验证、应用上线及数据使用检查。文档中的旧订阅版本不应照抄。[Meta 版本说明](https://developers.facebook.com/docs/graph-api/guides/versioning)及[发送文档](https://developers.facebook.com/docs/messenger-platform/send-messages/)本次显示 v27.0。Bridge 不直接指定 Graph 版本，上线前按 App Dashboard、SDK 与 Webhook 版本交集实测。平台首页本次直接加载失败，具体发送页可访问。
5. 普通窗口多数为用户动作后 24 小时。Meta 发送页说明部分点击广告后首次私信可长达 7 天，不能推及所有广告线索。Bridge 默认统一 86400 秒保守截止，独立于内部优先级目标。未实现例外标签。真实启用前补充自动化身份告知、地区合规与拒联处理。
6. 单个 AgentBot 连接目标 inbox。内网中继须先验证 Chatwoot 来源，再用独立 BOT_SECRET 对原始 JSON 算 HMAC-SHA256，十六进制放 X-Bridge-Signature。POST /agentbot 仅接收指定 ACCOUNT_ID、INBOX_ID 的 message_created，过滤私信备注和非联系人入站，人工 outgoing 触发接管。该签名是本项目中继协议，不能假设 Chatwoot 原生提供。尚需部署中继和验证真实字段、时间戳、防重放、接管状态回写。平台发送前还要查询最新会话、消息状态与分配人，超时先对账，禁止盲重试。

## 能力矩阵

所有行均未进行真实账号测试。读和回指可能的官方能力，当前程序全部禁止真实发送。费用栏不含服务器和模型。

|渠道|读|自动回|人工接管|审核|商业主体/主页|额外费用|实测|阻塞及备选|
|---|---|---|---|---|---|---|---|---|
|主页 Messenger|可|窗口内有条件|可|生产需核验|Page|费用待核|否|缺授权及中继，先用模拟|
|点击广告私信|收到私信后可|按实际窗口|可|同上|Page 与广告账户|广告投放|否|未验证广告归因，按普通窗口|
|公开评论|当前通道无|无|平台手工|另核|Page|待核|否|另评估 Graph Feed、评论权限和私回复规则|
|Lead Ads 表单|当前通道无|不能视为私信授权|销售手工|另核 leads_retrieval|需相关资产|广告投放|否|另接 leadgen Webhook 和线索读取，独立核同意范围|
|Marketplace 个人聊天|未证实通用接口|无|平台手工|合作能力待核|视渠道|未知|否|仅当前窗口插件草稿|
|个人 Messenger|无通用 Page API 授权|无|平台手工|不适用|个人|未核|否|手工或授权后插件辅助|
|Business Suite 主页收件箱|同一 Page 消息|沿用主页单通道|可|同主页|Page|待核|否|不得重复监听，插件仅辅助|

评论、线索广告、Marketplace 的独立权限和商业合作资质未完成逐项平台审核。上表不构成开放能力或价格保证。
