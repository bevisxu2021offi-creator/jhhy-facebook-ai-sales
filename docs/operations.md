> V1 历史文档。V2 请使用仓库根目录的 INSTALL.md 和 QUICKSTART.md。
# 本地部署、迁移与维护

## 运行边界

默认由 FastAPI 单进程提供静态前端及 API，后台线程轮询持久化任务，SQLite 或 PostgreSQL 中的 workspace 表按单工作区保存 JSON。只启动一个实例、一个 worker。进程中断后调查显示“中断待复核”，避免自动重复扣费。当前适合小规模试用。不同公司须用不同实例、库和独立密钥。默认本机演示不设登录密钥，不要导入敏感资料。文件上传限制 10 MB，只接受可信管理员提供的文件。请启用主机磁盘加密。

本机启动见 [README](../README.md)。首次生成 .env 用 python3 scripts/configure.py，生成管理员、业务员、插件及两个数据库账户的不同密钥。已有文件不会被覆盖。API 请求需要 X-Local 值为 1，启用登录后还需要 X-Key。GET /api/schema 返回提取格式，GET /api/state 是工作台数据，POST /api/action 用于模拟接收、编辑和管理。角色验证在服务端。/agentbot 使用独立签名，见 [Facebook 报告](facebook-integration-audit.md)。密钥更改后重启。不要提交 .env、数据目录、快照、价格和日志。

## Docker 部署

本机无 Docker，以下命令仅供部署验证。用于新环境、全新 PostgreSQL 卷。若是同机，先停止原生服务。复制可信项目源码及公开知识目录，排除 data、.env、node_modules、.venv、upstream、knowledge/internal、dist。服务器准备 Docker Compose v2。仅从内网或受控 SSH 转发访问，不调整公网绑定。

```bash
python3 scripts/configure.py
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose logs --tail 60 bridge
curl -fsS http://127.0.0.1:8765/
```

生产演练前将 .env 中 SEED 改成 0。PostgreSQL 没有映射宿主机端口，首次初始化运行 002.sql 与 003.sh，创建 vector 扩展和独立 sales_bridge 用户。已有卷更改 .env 不会自动改数据库密码。使用随机十六进制密码，避免 URL 特殊字符。Compose 只启动数据库与 Bridge，上游独立部署。Docker 内 Ollama 不能用容器自己的回环地址访问宿主模型，需要单独指定受控内网地址并重建。卷 publickb 保存抓取文件，数据库保存审核及文档版本。更新镜像不会重置卷。停止用 docker compose down，不加 -v。

## 迁移与恢复

原生库先停写。执行以下命令，终端只显示快照路径。

```bash
./scripts/stop.sh
.venv/bin/python scripts/backup.py backup data/sales-backup.json
```

快照明文含聊天、报告、内部知识及事件，限制权限，经批准的加密通道转移。不要连同 Git 或镜像分发。另行备份自定义配置和公开知识文件。恢复仅允许空库。SQLite 恢复演练可指定新路径，不影响原库。

```bash
DB=data/rehearsal.db .venv/bin/python scripts/backup.py restore data/sales-backup.json
```

迁移到新 PostgreSQL 时在第一次启动 Bridge **之前** 导入。先创建独立的 .env 和新卷。以下命令在目标项目目录执行，容器内使用受限用户。

```bash
docker compose build bridge
docker compose up -d --wait db
docker compose run --rm -T bridge python scripts/backup.py restore /dev/stdin < data/sales-backup.json
docker compose up -d bridge
```

对比客户、消息、知识版本、人工接管和报告数。不要将模拟数据混入业务库。若迁移失败，保留原库和快照，停新实例，回原机运行 ./scripts/start.sh。PostgreSQL 例行备份可从受控终端运行 docker compose exec -T db pg_dump -U postgres -Fc sales 并将输出写到受保护的备份文件。定期演练恢复。服务端迁移路径尚未实测。

## 模型、调查与费用

保持 PROVIDER=mock、空 RESEARCH_URL 和零预算即可离线使用本地规则，模拟模型和背调费用均为 0。网站刷新与第一次安装依赖需要网络。启用任何付费接口前须取得授权。服务端 .env 配置 PROVIDER 为 openai、deepseek、openrouter 或 ollama，MODEL 为服务端实际已开通的模型标识，MODEL_KEY 为服务器密钥，MODEL_CAP 为单次预留美元。管理员在设置中设滚动 24 小时预算。只有管理员主动点击翻译或模型建议才会请求模型。翻译提交选中消息最多 2000 个字符，可能含个人信息。草稿只传枚举类型、产品类别、语言和允许的问题列表，模型只能选择编号，输出重新检查会话和接管状态。中文离线摘要不保证逐字准确。

自动快速背调只做本地核对与模拟。详细调查需要人工触发、RESEARCH_URL、受控代理的 RESEARCH_TOKEN、RESEARCH_CAP 和预算。REVIEWED_URLS 为逗号分隔的企业官网精确白名单。不要填写未核实、重定向至内部或用户临时提供的新地址。上游搜索服务还须配置独立出口策略。缓存按企业和网址，默认 7 天，滚动 24 小时默认最多 20 份，失败任务可能占用额度。没有自动核实登记、信用和财务。

成本公式为输入百万 token 数乘输入单价，加输出百万 token 数乘输出单价，加搜索次数乘搜索单价，再加上游独立模型、托管与广告费用。示例假设每次模型预留 0.002 美元、完整调查预留 0.10 美元，每天 100 次模型调用和 5 份调查对应每天 0.70 美元、30 天 21 美元。数字仅用于预算演练，不代表供应商报价。工作台记录预留值及可得的 usage，失败也可能保留预留。上游每次搜索的实际账单、模型计费与跨服务硬限额需要供应商账单及网关配合。

## 升级

先备份，在测试副本中检查 git status 和 git rev-parse HEAD。保留上游两个独立仓库，按指定 tag 或 SHA 拉取，检查 LICENSE、应用字段、消息状态、OAuth 与权限变化。Chatwoot 需要完整源码时在其仓库执行 git sparse-checkout disable。重新执行 .venv/bin/python scripts/audit_api.py、./scripts/test.sh 和分角色测试。依赖使用 requirements.txt、两个 package-lock.json，更新后在新环境 npm ci 并核对构建。Docker 版本上线前验证镜像标签、架构与镜像摘要。回滚时恢复对应的代码和数据库快照。没有上游补丁。
