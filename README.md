# JHHY AI Sales Assistant V2.0

外贸销售人员在各自电脑处理 WhatsApp 或 Facebook 客户询盘，查看采购需求、客户优先级和建议回复。**正式渠道接通 Meta 官方 API 后，可以从工作台向真实客户发送消息。** 浏览器辅助用于复制草稿，Demo 用于培训。

## 给同事安装

**[复制这个 GitHub 页面链接](https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/tree/feature/v2-dual-channel-local)**，交给同事电脑上能运行本机命令的 AI。也可以直接复制下面对应的一段。不要分享工作台地址、个人文件路径、登录链接或令牌。

### WhatsApp 员工

```text
请在你当前运行的这台电脑上为当前用户安装 JHHY AI Sales Assistant V2。
https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/tree/feature/v2-dual-channel-local
请下载 feature/v2-dual-channel-local 分支，先读 AGENTS.md 和 INSTALL.md，检查环境、执行安装并选择 WhatsApp，启动并验证本机工作台，帮我打开官方 API 接入页。不要连接分享人的电脑或迁移我的号码。启用真实发送、付费或系统授权前先让我确认。
```

### Facebook 员工

```text
请在你当前运行的这台电脑上为当前用户安装 JHHY AI Sales Assistant V2。
https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/tree/feature/v2-dual-channel-local
请下载 feature/v2-dual-channel-local 分支，先读 AGENTS.md 和 INSTALL.md，检查环境、执行安装并选择 Facebook，启动并验证本机工作台，帮我打开主页 Messenger 官方 API 接入页。不要连接分享人的电脑。启用真实发送、付费或系统授权前先让我确认。
```

|需要做什么|入口|
|---|---|
|安装或重新启动|[安装说明](INSTALL.md) · Mac 双击 Install.command，Windows 双击 Install.cmd。以后使用桌面 JHHY Sales Assistant 或 Start.command / Start.cmd|
|选择渠道|首次向导选择 WhatsApp、Facebook 或 Demo，同一设备只启用一种。两台电脑互不依赖|
|接入客户消息|[WhatsApp](docs/whatsapp-integration.md) · [Facebook](docs/facebook-integration.md) · [实际工作流程](QUICKSTART.md)|
|配置 API 和费用|渠道设置填写凭据和模型，系统设置限制预算。模型、联网搜索、WhatsApp 消息、长期隧道或域名可能收费。默认不付费|
|升级和排错|[更新与恢复](UPDATE.md) · [常见问题](TROUBLESHOOTING.md)|
|保护数据|工作台只监听本机，消息通过独立官方接口收发。每台电脑独立保管密钥、SQLite 和备份。公开分享只用上方 GitHub 链接|

当前为 **2.0.0-rc.1 试用版**。尚未用公司 Meta 账号、真实客户或付费模型完成上线验收。请先用授权测试号码或测试主页验证收发。关机、休眠或断网会影响收件，不能保证全天在线。无需安装 Docker、PostgreSQL、Redis、Chatwoot 或 Node.js。

## 功能与验证

继承 V1 中文工作台、七语模板、四维评级、知识库、草稿、人工接管和导出。新增独立 Meta 回调、发送状态、签名校验、授权开关、跨平台安装器、上下文追问及桌面提醒。自动回复严格限于白名单，复杂业务转人工。

[安装助手规范](AGENTS.md) · [审核](docs/v2-audit.md) · [实测矩阵](docs/v2-test-report.md) · [剩余事项](docs/remaining.md) · [更新日志](CHANGELOG.md) · [官网资料](docs/knowledge.md)

维护者使用 Python 3.12、Node 22 或本机已验证的 Node 26。执行 npm ci、npm ci --prefix apps/dashboard、python scripts/pack.py。开发测试先在 .venv 安装 requirements.txt，安装 Playwright Chromium 后运行 ./scripts/test.sh。scripts/smoke.py 用隔离目录验证无 Node 安装、重启及失败恢复。Docker Compose 和原有 V1 文档仅适用于旧版开发路径，不能用于启用 V2 官方外发。
