# 开发日志 · 2026-12-23

## 1 环境及上游

运行 sw_vers、uname -m、sysctl hw.memsize、vm_stat、df -h .、lsof、docker version、docker compose version、git version、python3 -V、node -v。初始目录空。创建项目及 upstream/。执行 git clone --depth 1 下载 Company Research Agent。Chatwoot 整库传输过慢，改用 git clone --no-checkout --filter=blob:none --depth 1 -b v4.21.0 和 git sparse-checkout，补取文件核对 Git 对象。两个工作树最终 git status --short 均为空。未安装 Docker，下一步以原生服务为主。

## 2 官方接口及公司资料

读取四个 Facebook 文件、Swagger、平台文档和 application.py。新增 docs/upstream-audit.md、facebook-integration-audit.md、scripts/audit_api.py，运行 .venv/bin/python scripts/audit_api.py 生成 research-openapi-static.json。未接真实授权。创建 scripts/crawl.py，首次 urllib 证书验证失败，改为 httpx 保留 TLS 验证。运行 .venv/bin/python scripts/crawl.py，写入 knowledge/company 与 products 共 18 条待审公开内容。下一步构建规则及模拟服务。

## 3 业务服务及数据库

运行 python3 -m venv .venv、.venv/bin/pip install、.venv/bin/pip freeze。新增 requirements.txt、config/*.yaml、database/migrations、services/bridge 的 engine、store、workflow、main、adapters、translation。采用单 FastAPI 应用。首次启动发现正则捕获元组导致报错，改用匹配对象。新增 tests/fixtures/leads.json 并初始化 SQLite。完成 12 个模拟会话、评级、背调排队、审核和接管。下一步浏览器验收。

## 4 工作台及扩展

npm install 安装两套前端依赖，离线缓存版本不足后切换正常安装。创建 apps/dashboard 和 apps/chrome-extension、scripts/extension.sh、tests/e2e。执行 vite build、./scripts/extension.sh、./scripts/test.sh。首次浏览器测试缺 chrome.runtime，修复模拟环境。25 项 Python 测试及三种页面结构通过。真实 captureVisibleTab 缺工具栏授权，仅替换合成图输入后验证裁剪识别。新增 docs/chrome-extension-test.md。下一步增加权限和并发覆盖。

## 5 权限、部署及回归

新增 tests/integration/test_api.py、Dockerfile、docker-compose.yml、.env.example、脚本、上传及导出。签名及角色回归达 28 项。通过 launchctl 解决工具进程结束后 nohup 服务退出问题。调整启动命令去除不必要的 pid 写入。运行 scripts/stop.sh 和 scripts/start.sh，读回 12 个会话及 18 条知识。下一步完善模型约束、备份和文档。

## 6 交付核验

新增 planner.py、env.py、configure.py、backup.py 和数据库受限角色脚本。修正承包商误识别合同、具体产品名被覆盖、导入同名资料降级、模型返回时会话已变等情况。运行 .venv/bin/python scripts/backup.py backup、指定 DB 恢复并 cmp 校验。Compose 仅通过 YAML 读取。独立 tsc 检查发现扩展行类型不明确，显式限定 selector 类型并纳入 scripts/test.sh。最后一次 ./scripts/test.sh 通过 37 项 Python 测试、两组 TypeScript 检查及 Playwright 回归。再次停止、重启服务。新增 README、知识、运维、测试、剩余事项及本日志。下一步按 remaining.md 在隔离环境验证容器、上游与授权。

## V2.0 RC1 · 双渠道分支

- 基线 git fetch origin main，核对 81 个文件，切到 feature/v2-dual-channel-local，执行 scripts/test.sh 得到原 37 项通过。新增 docs/v2-audit.md。
- 新增 scripts/local.py、boot、install、doctor、start、stop、upgrade、update、pack、release 和 smoke。使用 Python 3.12.4 独立环境及预构建包，在中文、含空格、无 Node、端口冲突的环境验收，测试备份、故障回滚、密钥与端口复用。旧版数据目录保持不动。
- 新增 services/bridge/channels.py、desktop.py，调整 main、workflow、planner、engine、store，保留 V1 开发与合成测试路径。两个官方适配器接收独立 Meta 签名，分离真实发送、人工接管和模拟操作。tests/integration/test_v2.py 使用 MockTransport，未对客户外发。
- 独立安装上游 requirements，启动 uvicorn application:app 于回环测试端口，读取实际 OpenAPI 后停止。两次官网重读互补，三条产品详情补充官方图片链接。未购买模型或搜索服务。
- 工作台新增 Channel.tsx、配置与安装向导，扩展加 WhatsApp Web；scripts/pack.py 构建前端及插件，scripts/test.sh 验收 51 个 Python 用例、两组类型检查和 Playwright。修复同秒消息排序、插件配置跟随端口及旧库隔离。scripts/smoke.py 在两个独立目录走过两个正式渠道的首次向导。
- 按使用反馈重做向导和设置页，加入分享 GitHub 分支及 AI 安装指令；只在用户点击后复制自己的插件路径，隐藏开发机绝对路径。新增安装文档、集成说明和 CI 配置。限制和后续验收见 v2-test-report.md、remaining.md。

### V2 公开分发与跨平台构建

- 通过 gh api 创建独立分支，核对 Git tree 及提交 28bfa04，main 保持 adc54ec。通过 curl 从 codeload 获取公开源码，独立测试目录运行 python3.12 scripts/smoke.py。
- GitHub Actions 首轮 Linux 通过，Windows 安装测试通过，构建误用 WSL 入口。修改 scripts/pack.py 直接调用 Node esbuild 与 Python 文件复制。Mac 运行 python3.12 scripts/pack.py，逐项比较 ZIP 内容，与已发布包完全一致。继续复验 Windows CI 和 macOS CI，实体员工电脑及正式账号待验。

## 2026-12-23 V3 员工桌面版

1. GitHub 分支与本地 d126bfa 一致，git status -sb 干净。先运行 bash scripts/test.sh 通过 51 例。检查上游代码、测试、依赖，先提交 docs/open-source-reuse-matrix.md。Chatwoot 静态复用范围限社区版。上游 FastAPI 实机启动，GET /openapi.json 返回九条路径。
2. services/bridge 增加 business、desk 并连接 workflow、desktop、channels、模型适配与知识版本。scripts/crawl.py 在隔离目录抓取 18 个公开条目，与已存正文一致。Tavily 和真实业务消息待授权。
3. apps/dashboard 与 apps/chrome-extension 贯通员工模式、七语 OCR、教学、资料反馈。修复向导步骤残留、重复询问项目用途、双输入框定位问题。python3.12 scripts/pack.py、bash scripts/test.sh 及 .venv/bin/python scripts/experience.py 通过。测试截图保存在 docs/screens。
4. scripts/local.py、脚本入口和 CI 分支更新。python3.12 scripts/smoke.py 通过。实际 launchctl 曾复用旧服务，已修复并二次验证。README、AGENTS、INSTALL、QUICKSTART、UPDATE、docs/v3-report.md 及员工图解更新。python3.12 scripts/release.py 生成内测包。下一步需员工设备验收、真实第三方授权和受控试发，禁止公开客户配置。
