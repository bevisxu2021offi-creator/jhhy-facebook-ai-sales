# JHHY 智能外贸销售助手 V3

**3.0.0-rc.1 · 内部试用**。同一个安装包可安装在两台电脑上。每位员工选择自己的平台，账号、客户、聊天和密钥互相独立。默认生成草稿。粘贴和浏览器插件不发送真实消息。

## 发给员工

把[V3 安装页面](https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/tree/feature/v3-sales-intelligence)或负责人提供的 jhhy-desktop.zip 交给能操作自己电脑的 AI 助手，附上下面一句话。

> 请帮我安装这个项目。我负责 WhatsApp 销售，安装好后打开软件并检查能用的功能。

Facebook 同事把平台名称改成 Facebook。当前代码位于 feature/v3-sales-intelligence，尚未发布稳定版。[下载 V3 源码及预构建组件](https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/archive/refs/heads/feature/v3-sales-intelligence.zip)。不要从 main 或 V2 链接安装 V3。不要转发自己的工作台网址。

[图解操作手册](docs/employee.md) · [安装说明](INSTALL.md) · [升级与恢复](UPDATE.md) · [验收和限制](docs/v3-report.md)

## 先试一条询盘

首次打开可先看「查看操作示例」。正式平台也可以稍后连接。在「粘贴客户消息」点「填入模拟示例」，再点「分析客户消息」。复制后请回到聊天软件核对收件人。系统不会把复制记为发送。

![模拟客户的需求和建议回复](docs/screens/reply.png)

## 负责人

- 在「公司资料」添加资料和标准问答，在「话术与反馈」审核员工建议。销售资料不进入公开回复。内部成本和报价明细只在本机保存。
- 在「高级设置 → 连接服务」填写模型、背调及平台凭据。「通知、预算与规则」设置预算。「系统自检」检查本机状态。无需将任何凭据交给安装助手。
- [WhatsApp 授权](docs/whatsapp-integration.md) · [Facebook 授权](docs/facebook-integration.md) · [真实回复步骤](QUICKSTART.md) · [常见故障](TROUBLESHOOTING.md)
- 自动回复只在已授权官方渠道、经审核且满足质量门槛的首次欢迎场景开放。真实收发尚待验证。电脑关机、休眠或断网会中断本机接待。

## 开发与验证

Python 3.12、Node 22，安装 requirements.txt 到 .venv。分别运行 npm ci、npm ci --prefix apps/dashboard，在 apps/dashboard 安装 Playwright Chromium。python scripts/pack.py 生成前端及扩展包。bash scripts/test.sh 跑回归，python scripts/smoke.py 验证安装回滚，.venv/bin/python scripts/experience.py 运行员工路径。测试使用合成资料，不要指向员工数据目录。python scripts/release.py 从受 Git 跟踪的文件生成内部 ZIP。

[上游复用清单](docs/open-source-reuse-matrix.md) · [知识来源](docs/knowledge.md) · [变更记录](docs/development-log.md)
