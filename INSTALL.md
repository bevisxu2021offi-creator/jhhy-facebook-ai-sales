# 在收到链接的员工电脑安装

分享 [V2 GitHub 页面](https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/tree/feature/v2-dual-channel-local)。下列命令全部在收到链接的电脑执行。程序目录和数据目录均由该员工自己的系统决定。无需访问分享者的电脑。

## 获取程序

已有完整 V2 目录时直接进入。新安装选择以下一种方式。若目标目录已存在，请先检查 VERSION 和 Git 状态，不要覆盖。

**macOS Apple Silicon / Intel**

```bash
git clone --depth 1 --branch feature/v2-dual-channel-local https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales.git "$HOME/JHHY-Sales-V2"
cd "$HOME/JHHY-Sales-V2"
bash scripts/doctor.sh
bash scripts/install.sh
```

**Windows 10 / 11 PowerShell**

```powershell
git clone --depth 1 --branch feature/v2-dual-channel-local https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales.git "$HOME\JHHY-Sales-V2"
Set-Location "$HOME\JHHY-Sales-V2"
.\scripts\doctor.ps1
.\scripts\install.ps1
```

**没有 Git** 时使用[同一分支 ZIP](https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/archive/refs/heads/feature/v2-dual-channel-local.zip)，解压到员工自己的用户目录并保留此目录。打开包含 VERSION 的目录。Mac 可运行 bash Install.command，Windows 可双击 Install.cmd。请遵守系统对下载程序和 PowerShell 的签名策略。如果设备已有 Python 3.12–3.14，也可从项目根目录执行 python scripts/local.py install。

## 安装程序所做的事情

检查版本、CPU、磁盘、GitHub 连接、旧库、配置及可用端口。首选现有 Python 3.12–3.14，在专用虚拟环境安装依赖。没有合适版本时优先使用用户已有的 uv，否则 Mac 与 Windows 脚本尝试从 [Astral 官方发行页](https://github.com/astral-sh/uv/releases/tag/0.14.0) 下载固定版本、校验 SHA-256，按 [uv 的 Python 管理方式](https://docs.astral.sh/uv/guides/install-python/)获取独立 Python 3.12。未测试所有缺依赖组合。安装过程需要下载依赖，不覆盖已有 Python 或 Node。需要系统级安装时暂停并征得授权。

本机代码包含预构建的工作台与插件。首次校验 bundle/desktop.zip，初始化随机密钥及数据库，加载公司公开资料，尝试创建桌面快捷方式，打开带一次性登录票据的浏览器页面。首次使用向导由员工选择。默认端口 8765；冲突时自动切换，实际地址看安装报告。重启按钮和快捷方式会重新打开登录会话。若插件目录已被 Chrome 加载，在切换端口或渠道后点扩展管理的重新加载。

|员工系统|独立数据根目录|
|---|---|
|Mac|~/Library/Application Support/JHHY Sales Assistant/|
|Windows|%LOCALAPPDATA%\JHHY Sales Assistant\|

包含 local.db、backups、extension、local.json、runtime.json、installation.json 等。禁止上传或转发整个目录。旧版迁移仅检查**当前安装源码目录下**的 data/local.db。换目录安装前先按 UPDATE.md 备份和迁移。不要把个人库分发给其他员工。

运行 doctor 后确认 service 为 true。浏览器访问安装报告 URL 后加 /health 可检查版本，不含密钥。若需要停止，运行同目录 scripts/stop.sh 或 scripts/stop.ps1。不要用结束端口占用者的方式停止服务。
