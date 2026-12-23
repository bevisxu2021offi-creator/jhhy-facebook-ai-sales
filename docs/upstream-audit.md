# 上游审核 · 2026-12-23

环境为 macOS 15.0 (24A335)、arm64、16 GiB，初检 vm_stat 空闲 2360 页、非活跃 238793 页，每页 16 KiB。空闲页不等于全部可回收内存。磁盘可用 243 GiB。Git 2.54.0，Python 3.14.7，Node 26.0.0，Docker Desktop、Docker CLI、Compose、系统 Tesseract 均未安装。发现 5000、7000 等监听，使用初检空闲的 8765 和测试用 8766。两个 upstream 仓库互相独立，未改上游文件。

## Chatwoot

固定 [v4.21.0](https://github.com/chatwoot/chatwoot/releases/tag/v4.21.0)，提交 75a09870f9df4f885a09608ade7b6d524aa57c5a，提交时间 2026-12-17 16:26:44 +0530。取自 GitHub release。因整库传输缓慢使用浅克隆和稀疏检出，范围见 git sparse-checkout list，包括 Facebook 四个文件、说明、许可证、依赖清单、Swagger 和 Compose。可在该目录执行 git sparse-checkout disable 联网补齐。没有编译或启动 Chatwoot。

- .ruby-version 指定 3.4.13，.nvmrc 指定 24.22.1，packageManager 为 pnpm 10.2.0。生产 Compose 包含 Rails、Sidekiq、Redis 和带向量扩展的 PostgreSQL。生产还需随机密钥、SMTP、附件存储、域名和 TLS。上游生产模板存在浮动镜像，勿照搬。另建运维配置，核对镜像版本、架构与摘要后固定。桥接项目独立运行。
- [LICENSE](../upstream/chatwoot/LICENSE) 为分区许可，社区部分 MIT Expat，保留版权和许可声明。第三方按原许可。enterprise 目录有[单独条款](../upstream/chatwoot/enterprise/LICENSE)，生产需要符合订阅或另行协议，不推定有商业功能使用权。
- [Swagger](../upstream/chatwoot/swagger/swagger.json) 有 GET/POST /api/v1/accounts/{account_id}/conversations/{conversation_id}/messages。用最小权限服务账号的 api_access_token，按 inbox 隔离。独立适配器仅保留调用函数，工作台没有真实发送路径。Facebook 详见专项报告。

## Company Research Agent

固定 [8775c8b632a87d510bfbfd1fbe67c41193ea80b1](https://github.com/guy-hartstein/company-research-agent/tree/8775c8b632a87d510bfbfd1fbe67c41193ea80b1)，提交时间 2026-12-22 17:51:45 -0500。完整工作树浅克隆，按提交固定，未经运行稳定性认证。Apache-2.0，分发保留许可、变更说明及适用 NOTICE，商标和搜索结果另行审查。Dockerfile 使用 Python 3.11，Uvicorn application:app 端口 8000。上游另有 UI、Compose 和可选 MongoDB。需要 Tavily 搜索及模型服务，可用 OpenRouter 或上游 OpenAI/Gemini 回退，可能计费。上游开放 CORS、可传客户端密钥，须置于鉴权代理及出站网络限制之后，禁止公开。

核对 [application.py](../upstream/company-research-agent/application.py) 后运行 scripts/audit_api.py，生成[静态 OpenAPI 投影](research-openapi-static.json)。只提取声明，不执行上游代码。未从运行实例下载 /openapi.json，投影不含真实错误响应和 SSE 数据格式。

| 请求 | 源码行为 |
|---|---|
| POST /research | company 必填，company_url、industry、hq_location、model 和上游密钥可选。返回 accepted 和 job_id |
| GET /research/{job_id} | pending、processing、completed、failed 等状态，完成可带 report |
| GET /research/{job_id}/stream | SSE 进度，当前适配器用轮询 |
| GET /research/{job_id}/report | 依据任务状态获取报告 |
| GET /research/pdf/{filename} | 上游文件下载，未接到本工作台 |
| POST /generate-pdf | 上游生成 PDF，本地使用打印另存 PDF |

适配器仅把公司标识和已人工列入 REVIEWED_URLS 的网址交给服务，不传整段聊天、内部资料或支付信息。请求协议用 MockTransport 验证。鉴权、限额、搜索出口封锁内网和 DNS 重绑定防护仍须在隔离代理落实。没有真实 Tavily、模型、登记库调用。小满 CRM、飞书、钉钉可通过读取工作台事件对接，尚无交付到外部的连接器。
