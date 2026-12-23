# V3 开发前复用决策 · 2026-12-23

本地及 GitHub V2 分支 d126bfa，无未提交改动。新分支 feature/v3-sales-intelligence。SQLite 旧库保留，独立安装 V2 新库 0 会话，未配置模型，离线规则，Ollama 未运行。Python 3.12.4，依赖见 requirements.txt 和两个 package-lock，pip check 正常。bash scripts/test.sh 得到 51 passed，浏览器与扩展模拟通过。前版 35 项详见 v2-test-report.md。

Chatwoot 发布 API 最新稳定版 v4.21.0，与 75a0987 一致。稀疏树按 git ls-tree 补读 30 份社区源码与 spec，放在忽略的 data/v3/cw，逐个校验 Git blob。未启动 Rails，未运行其 spec。C 路径相对 app/，依赖 Rails、ActiveRecord 和账号上下文，异步还需 Sidekiq 和 Redis，许可为社区 MIT，排除 enterprise。不具备独立嵌入 Python 的条件，整体部署成本高。R 为 8775c8b 的 Apache-2.0 背调服务，依赖 Python、LangGraph、Tavily、模型。复用边界为 HTTP，不打包上游源码。难度低指本地已有，中指需要字段转换，高指需要外部授权或额外运行时。

|功能|JHHY|Chatwoot|Research Agent|上游源码路径|许可|方式|连接代码及输入输出|自主开发|选择原因与难度|基线验证|
|---|---|---|---|---|---|---|---|---|---|---|
|Facebook 收发|Meta|主页|无|C models/channel/facebook_page.rb、services/facebook/send_on_facebook_service.rb、lib/integrations/facebook/webhook_server.rb（仓库根）|MIT|KEEP|签名事件到消息及回执|否|避免双发，高|MOCK ONLY|
|WhatsApp 收发|Cloud|Cloud、模板|无|C models/channel/whatsapp.rb、services/whatsapp/providers/whatsapp_cloud_service.rb|MIT|KEEP|业务号码到会话|否|模板需授权，高|MOCK ONLY|
|会话|SQLite|状态、未读|无|C models/conversation.rb|MIT|KEEP|会话 ID 到历史|否|无需数据库服务，低|PASS|
|附件|手工文件|媒体|无|C models/attachment.rb、services/whatsapp/incoming_message_whatsapp_cloud_service.rb|MIT|ADAPT|文件到人工复核|是|ActiveStorage 不独立，中|MOCK ONLY|
|客户标签|档案|标签、字段|无|C models/contact.rb|MIT|ADAPT|客户 ID 到标签|是|避免同名关联，中|NOT TESTED|
|快捷回复|规则问句|短码、共享|无|C models/canned_response.rb、controllers/api/v1/accounts/canned_responses_controller.rb、javascript/dashboard/api/cannedResponse.js|MIT|ADAPT|共享数组到待审核模板|是|兼容导入，中|NOT TESTED|
|自动化|配置|事件、动作|无|C models/automation_rule.rb、listeners/automation_rule_listener.rb、services/automation_rules/action_service.rb|MIT|ADAPT|事件到受控动作|是|不运行上游任意动作，高|MOCK ONLY|
|知识库|版本检索|草稿、发布、归档|无|C models/article.rb、models/article_version.rb|MIT|ADAPT|资料到版本|是|增加内部隔离，中|PASS|
|企业搜索|轻量 Tavily|无|搜索与筛选|R backend/nodes/researchers/base.py、curator.py（nodes 下）|Apache-2.0|KEEP|公司到证据|否|完整图需要模型，高|BLOCKED|
|调查|异步缓存|无|企业、行业、新闻、财务|R application.py、backend/graph.py、backend/nodes/researchers/{company,industry,news,financial}.py|Apache-2.0|API_REUSE|POST /research 到 job_id 再轮询|否|上游更完整，高|BLOCKED|
|报告|销售展示|无|报告、PDF|R backend/nodes/editor.py、application.py|Apache-2.0|API_REUSE|任务到报告、来源|是|保留本地打印，中|BLOCKED|
|分级|四维|无公司规则|无|无|自有|KEEP|询盘到等级|否|行业规则，低|PASS|
|话术积累|无|快捷回复|无|C models/canned_response.rb|MIT|SELF_BUILD|确认修改到候选|是|需显式反馈，中|NOT TESTED|
|接管|会话标识|AgentBot|无|C listeners/agent_bot_listener.rb|MIT|KEEP|人工回复到暂停|否|不增加第二发送路径，低|MOCK ONLY|
|公司资料|知识条目|文章|无|C models/article.rb|MIT|SELF_BUILD|参数到审核记录|是|成本隔离，中|NOT TESTED|
|成熟度|无|无|无|无|自有|SELF_BUILD|审核样本到权限|是|业务安全，高|NOT TESTED|

上游快捷回复的 API 返回裸数组，模型要求账号内 short_code 唯一，有 shared 和 personal 两种可见性。Vue 辅助依赖 ProseMirror 与 Chatwoot 工具包，直接提取不合适。背调的 EventQueue、LLMConfig、Graph 节点与 prompts 共同工作，独立复制研究员类不能减少模型依赖。接口及费用限制见 upstream-audit.md 和 v2-audit.md。
