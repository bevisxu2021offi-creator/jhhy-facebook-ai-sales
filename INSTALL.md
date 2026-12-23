# 员工电脑安装 V3

当前为内部候选版。请从[V3 安装页面](https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/tree/feature/v3-sales-intelligence)获取程序，或[下载 V3 源码及预构建组件](https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/archive/refs/heads/feature/v3-sales-intelligence.zip)，解压到自己用户目录新建的 JHHY-Sales-V3 文件夹，保留该目录。不要打开旧分支的安装文件。普通员工可将安装包和 README 中的一句话交给本机 AI，或按下列步骤操作。

1. Mac 双击 Install.command，Windows 双击 Install.cmd。若操作系统因来源或签名阻止运行，请联系企业管理员核实，勿关闭系统安全保护。本版本没有商业签名或公证。
2. 打开后按向导选择平台和辅助方式。以后双击桌面的「JHHY 智能销售助手」。若没有快捷方式，使用解压目录的 Start.command 或 Start.cmd。Stop 用于停止，Doctor 用于检查，Update 只查已发布的稳定版本。
3. 插件由本人在 Chrome 中加载。桌面服务无需 Node、Docker 或另建服务器。网络不佳时保留原目录，恢复网络后重试。
4. 对应源码分支为 feature/v3-sales-intelligence。安装助手可用 git clone --depth 1 --branch feature/v3-sales-intelligence https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales.git 获取代码，必须核对 VERSION。旧安装在升级前完成备份，首次升级 V2 可执行新版 install，升级期间会短暂停止本机进程。V3 同版更换目录请使用 UPDATE.md 的维护流程，避免旧目录启动。

## 安装程序所做的事情

检查版本、CPU、磁盘、GitHub 连接、旧库、配置及可用端口。首选现有 Python 3.12–3.14，在专用虚拟环境安装依赖。没有合适版本时优先使用用户已有的 uv，否则 Mac 与 Windows 脚本尝试从 [Astral 官方发行页](https://github.com/astral-sh/uv/releases/tag/0.14.0) 下载固定版本、校验 SHA-256，按 [uv 的 Python 管理方式](https://docs.astral.sh/uv/guides/install-python/)获取独立 Python 3.12。未测试所有缺依赖组合。安装过程需要下载依赖，不覆盖已有 Python 或 Node。需要系统级安装时暂停并征得授权。

本机代码包含预构建的工作台与插件。首次校验 bundle/desktop.zip，初始化随机密钥及数据库，加载公司公开资料，尝试创建桌面快捷方式，打开带一次性登录票据的浏览器页面。首次使用向导由员工选择。默认端口 8765；冲突时自动切换，实际地址看安装报告。重启按钮和快捷方式会重新打开登录会话。若插件目录已被 Chrome 加载，在切换端口或渠道后点扩展管理的重新加载。

|员工系统|独立数据根目录|
|---|---|
|Mac|~/Library/Application Support/JHHY Sales Assistant/|
|Windows|%LOCALAPPDATA%\JHHY Sales Assistant\|

包含 local.db、backups、extension、local.json、runtime.json、installation.json 等。禁止上传或转发整个目录。旧版迁移仅检查**当前安装源码目录下**的 data/local.db。换目录安装前先按 UPDATE.md 备份和迁移。不要把个人库分发给其他员工。

运行 doctor 后确认 service 为 true。浏览器访问安装报告 URL 后加 /health 可检查版本，不含密钥。若需要停止，运行同目录 scripts/stop.sh 或 scripts/stop.ps1。不要用结束端口占用者的方式停止服务。
