# 更新、备份与恢复

- 渠道设置 → 备份数据库。将用户目录 backups 下的 .db 文件加密保存在受控位置。密钥留在对应员工系统凭据库；local.json、extension 和 runtime.json 包含本机私密信息，也不要发给同事。升级前检查没有处于“发送中”或“结果不明”的消息。
- 从 V1 迁移时，在同一台电脑停止 V1，先保留原始工作目录，确认数据文件为 data/local.db。若 V2 位于另一个目录，只将自己已停写的数据库备份复制到新的 V2 目录 data/local.db，禁止传到 GitHub。第一次初始化会用 SQLite backup、integrity_check 及工作区结构校验，迁移后仍保留旧库。选择正式渠道会把旧会话与报告归档在库内，避免模拟消息进入真实收件箱。真实员工请从新库开始。旧版 .env 不自动导入，模型密钥需重新存入本机凭据库。
- 渠道设置 → 检查更新读取 GitHub 最新稳定 Release 与更新内容。Mac 运行 bash scripts/update.sh，Windows 运行 .\scripts\update.ps1。只处理官方仓库的 v数字.数字.数字 稳定版本、jhhy-desktop.zip、GitHub 资产 digest 和包内 VERSION 一致的构建。当前分支为候选版，不会作为稳定更新自动分发。
- 下载校验后独立解压，停止已签名验证的实例，备份数据库，在新版本目录准备依赖和迁移，检查健康后写 active.txt。失败恢复旧数据、配置和程序。禁止以 git reset --hard 或 git clean 更新。没有稳定 Release 时，先将新分支代码下载到另一目录，在副本中演练，不要覆盖工作目录或主动删除 active.txt。
- 人工恢复需停服、保留当前库副本，校验正确的备份，确认后替换同一用户数据目录的 local.db。重新启动，核对会话数、历史、知识及接管状态。不要删除回滚所需的原程序目录。系统密钥须在同一系统账户下读取。
- 维护者运行 python scripts/pack.py 后检查 bundle/desktop.zip 和 desktop.sha256，提交并测试，再运行 python scripts/release.py。CI 产出候选构建，正式发布需要维护者复核版本号、依赖授权和全部阻塞项。不要把 CI 外层压缩文件直接作为资产。

## V3 内测升级

从 V2 升级时，停止正在进行的发送、完成对账并保存编辑内容。保留原目录，解压新包到另一个固定目录，执行新版 Install。升级器仅对同用户的 V2 配置自动切换，先停服备份，成功后检查运行版本。Chrome 重新加载扩展，重新核对官方授权，默认关闭外发。

维护者切换 V3 目录前先确认两个目录的程序包来源和校验值。在当前有效程序根目录，用本机 Python 导入 scripts/local.py 和 scripts/upgrade.py，执行 upgrade.deploy(local, 新目录的绝对 Path)。失败请查看用户数据目录 service.log，保留原始目录和备份。本机未签名候选包不通过稳定版检查分发。
