# Facebook AI Sales Assistant · Facebook 智能外贸销售助手

本地销售演示版。默认使用 12 条虚构询盘、规则提取、模拟背调和 Copilot 草稿。所有“发送”只写入本地模拟会话。Chatwoot 通道只读。没有真实账号、模型密钥或 Docker 也能运行。

## 在 Mac 打开

已启动时直接访问 [工作台](http://127.0.0.1:8765)。重启或首次在新 Mac 安装时，在项目目录执行以下命令。开发机使用 Python 3.14、Node 26 和 npm。

```bash
./scripts/start.sh
open http://127.0.0.1:8765
```

首次启动需联网安装 Python 和前端依赖。只在 127.0.0.1 监听。停止用 `./scripts/stop.sh`。要查看前台日志，在停止后执行 `./scripts/serve.sh`。无 .env 的 Mac 后台任务使用 launchctl，本次会话有效。数据保存在 data/local.db，重启保留。配置 SEED=0 只影响首次初始化。

## 三分钟体验

1. 打开“智能聊天”，点击“模拟询盘”。输入虚构客户名称和以下询盘。
   > Company: Horizon Demo LLC. https://horizon.example.com We need 100 container houses for a construction camp in Saudi Arabia. Please send your quotation.
2. 确认右侧提取了 100 套、沙特、建筑营地，紧急程度为 P1。工作台显示待人工确认和英文追问，企业背调页稍后显示模拟结果，证据没有被当作已核实信息。
3. 编辑并点“模拟发送”。会话进入人工接管，记录保存在本地。“+ 客户消息”可追加询盘。另建一位客户输入 `I only need one unit and I am ready to pay today.`，核对 P0 通知。
4. “客户管理”支持筛选、分配、导出 JSON、删除。“企业背调”可生成模拟报告，下载 Excel 或使用系统打印另存 PDF。“产品知识库”仅管理员可审核，初始官网内容全部待审核。内部文件导入时保持内部选项。
5. 如需观察自动回复机制，在模拟库审核一条包含 Expandable 的公开产品条目，开启系统设置中的模拟自动回复，切换未接管的低风险会话到 Auto，再追加单独一条 `Expandable`。约 3 秒后核对。每个会话最多一次自动回复，报价、付款、风险或拒联会话不执行。Manual 停止生成草稿，Copilot 由人工点击。已接管须手动解除。

## 测试与插件

```bash
./scripts/extension.sh
(cd apps/dashboard && ./node_modules/.bin/playwright install chromium)
./scripts/test.sh
```

新机器需先运行一次 start.sh。测试使用独立临时库和端口 8766，屏蔽外部服务配置。Chrome 开发者模式加载 apps/chrome-extension/dist，进入[模拟聊天](http://127.0.0.1:8765/mock)，点插件图标再点开始辅助。见[插件测试及限制](docs/chrome-extension-test.md)。

## 安全与配置

无 .env 时同机能访问该端口的程序拥有演示管理员权限。只适合单用户虚构数据。接触任何内部资料前请先停止服务，执行 `.venv/bin/python scripts/configure.py` 生成权限为 0600 的 .env，再启动。已有 .env 不会覆盖。管理员、员工、插件使用各自的 ADMIN_KEY、STAFF_KEY、EXT_KEY。请使用不同的随机十六进制值。密钥只存服务端配置，登录时临时输入。不要把页面、API 或数据目录直接暴露到局域网或公网。真实数据上线仍需完成[未完成清单](docs/remaining.md)。

配置位于 config/。scoring.yaml 管理分值和覆盖门槛，priority.yaml 管理优先级和时限，reply-policy.yaml 管理窗口和敏感规则，models.yaml 定义模型地址。系统设置页可改缓存、保留期限、滚动 24 小时预算、调查数量和模拟自动回复。历史评分不会因改配置而重算。设置保留期限前务必备份，过期数据会被清除。

## 文档导航

- [上游版本和许可](docs/upstream-audit.md) · [Facebook 接入矩阵](docs/facebook-integration-audit.md)
- [官网知识与抓取清单](docs/knowledge.md) · [模型、成本及部署迁移](docs/operations.md)
- [测试报告](docs/tests.md) · [开发日志](docs/development-log.md) · [剩余功能](docs/remaining.md)

上游均在 upstream/，不混合源码。核心实现在 services/bridge/，React 在 apps/dashboard/，独立 MV3 在 apps/chrome-extension/。升级前先备份并验证恢复。
