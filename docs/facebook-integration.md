# Facebook 主页与两种渠道的独立回调

使用 [Meta Messenger 发送文档](https://developers.facebook.com/docs/messenger-platform/send-messages/) 和 [版本策略](https://developers.facebook.com/docs/graph-api/guides/versioning)核对应用版本。审核时文档显示 v27.0，程序仅使用员工为自己应用确认的版本。Page 所属企业和开发者应按后台核验 pages_messaging、pages_manage_metadata 等实际权限、App Review、Advanced Access、企业验证、隐私政策和数据删除流程。测试身份与生产用户权限不同。

1. 在 Meta Developer App 中配置 Messenger，关联目标 Page，取得 Page ID、该页访问令牌、应用密钥，在“渠道设置”私下输入。业务员先测试读取主页 ID。官方服务只处理这个主页的消息，私信通过 Page 作用域用户 ID 关联。
2. 给该电脑单独建立下述回调，在 Page 订阅 messages、message_echoes、message_deliveries 等，并绑定正确 Page。收件会核对 object、entry.id、recipient.id、事件时间和消息 mid，忽略重复。回声消息不进入客户提取逻辑，无法匹配的外部回复暂停自动发送。
3. 先由已获准的测试用户发消息。接收可验签的消息后，点击“仅启用人工发送”。智能聊天核对目标及内容，再确认真实发送。工作台调用独立 POST /api/v2/send，渠道适配器请求 Graph POST /{page_id}/messages，messaging_type=RESPONSE。消息 ID 代表已受理，等待送达回调；超时不自动重试。真实 Auto 另需员工确认并切换特定会话，连续次数、冷却、最新消息、窗口和人工状态独立检查。
4. 仅使用普通 24 小时窗口。广告引导产生的主页私信沿用同一收件箱，不自动延长。广告表单、评论没有接入。Business Suite、Marketplace、个人 Messenger 不通过个人账号发 API 消息。Chrome 辅助在已授权页面手工复制。平台接管、跨设备状态与消息补录仍需人工对账。
5. 对照 Chatwoot v4.21.0 的 app/listeners/agent_bot_listener.rb 和 app/models/message.rb。事件为 message.webhook_data.merge(event: ...)，有独立 inbox、conversation、sender、status、source_id、attachments 等，投递作业带 agent_bot.secret 和 delivery_id。V1 测试只包含必要字段，自定义 X-Bridge-Signature 不能视作上游原生签名。V2 桌面入口关闭 AgentBot，仅旧开发模式保留。Chatwoot 没有实际运行，见 [V1 审核](facebook-integration-audit.md)。

## 无公司服务器时的 HTTPS

两台电脑各一个入口和凭据。**禁止将仪表板端口、数据库、整个 localhost 或整个工程目录暴露到公网。** 工作台和独立回调服务使用不同回环端口。回调端口只接受 GET 与 POST /webhook，无后台和 OpenAPI。配置中的公网 URL 用于记录，不能替代实际隧道或 Meta 的订阅操作。

- 临时演练可在批准后用 [Cloudflare Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)，命令为 cloudflared tunnel --url http://127.0.0.1:HOOK_PORT，替换为“渠道设置”显示的独立回调端口。随机 HTTPS 主机加 /webhook，停机再开地址可能改变。没有在开发机创建公网隧道。
- 长期运营建议采用受控固定主机名。Cloudflare 命名隧道通常需要账号和可管理的 DNS 域名；其他固定转发服务也可能需要订阅。固定域名不是本地安装条件。参考 [Cloudflare ingress 配置](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/local-management/configuration-file/)。示意中 8767 仅在与界面完全相同时使用。

```yaml
ingress:
  - hostname: hook.example.com
    path: ^/webhook$
    service: http://127.0.0.1:8767
  - service: http_status:404
```

- 在 Meta 配置复制验证字符串和 HTTPS URL。GET challenge 通过后仍需 POST 的 X-Hub-Signature-256，使用应用密钥对原始 body 校验。过滤明显未来事件和超过七天的旧事件，真实普通回复窗口仍只有 24 小时。签名事件时间只反映最近接收，不能证明隧道一直在线。
- 关机、断网、休眠或应用退出时无法保证收件。恢复后核对平台收件箱、最近签名事件、丢失回执与授权状态。平台重投会按 ID 去重。发送中断时标为未知并暂停，不自动重发；重启后需重新验证并授权。
