# V2 基线审核 · 2026-12-23

执行 git fetch origin main、git status --porcelain 和 git rev-parse。工作区初检干净，81 个跟踪文件与 origin/main 逐字节一致，基线 adc54ecf09cec9d70de998c021020d796c4ff434。独立分支 feature/v2-dual-channel-local。核对 README、docs 全部九份说明及静态接口、应用、依赖、配置、数据库与知识目录。修改前重新执行 scripts/test.sh，37 个 Python 测试和两组类型检查、浏览器及插件合成样本均通过。

|V1 模块|状态|证据及差距|
|---|---|---|
|FastAPI、React 六页、SQLite、备份|实际运行|Mac 本机 8765，JSON 工作区，业务数据留在源码树|
|评分、提取、话术、提醒|实际运行|规则和七语模板；只在工作台提醒，无系统通知|
|官网采集、版本、审核、文档导入|实际运行|18 个条目，未审公开资料，不能据此承诺参数|
|Chatwoot AgentBot、模型、背调协议|MOCK ONLY|签名模拟、MockTransport，未连接真实服务|
|Chatwoot 发送、PostgreSQL、Compose|有代码未实测|未接发送按钮，缺 Docker|
|系统设置连接说明|仅显示|依赖手工改环境变量|
|插件|MOCK ONLY|Chromium 打包加载通过，截图接口替换，缺真实站点授权|
|WhatsApp、官方 Meta 直连、桌面安装与自动升级|未开发|需新建|
|账号审核、真实模型、真实搜索、Windows、Intel Mac|阻塞或未测|无授权、无对应环境|

## 选型

|方案|安装、维护与资源|稳定性及能力|费用|
|---|---|---|---|
|A 每台完整 Chatwoot|Rails、Sidekiq、Redis、Postgres，多容器，内存磁盘最高，升级复杂|成熟收件箱与团队功能，本地休眠仍中断|模型另计，商业组件另核|
|B 轻量直连|FastAPI、SQLite，预构建前端，无 Docker|签名和对账自管，需独立 HTTPS 回调，依赖设备在线|渠道和模型按实际用量|
|C 当前会话插件|资源最少，依赖 Chrome 和网页结构|无需回调，能人工复制，不能后台自动发送|可完全离线使用规则|

选择 B 加 C。A 仅保留兼容入口，未启动上游，不宣称验证。设备独立，每个安装只选择一个渠道。保留原始数据库，不把真实账号授权或云端费用作为本地测试条件。
