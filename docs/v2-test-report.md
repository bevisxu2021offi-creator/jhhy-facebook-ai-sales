# V2.0 RC1 验收 · 2026-12-23

V1 未改动前 37 个 Python 用例全部通过。V2 新增 14 个用例，最后一次 ./scripts/test.sh 共 51 passed，保留一条 Starlette/httpx 弃用警告。Vite 忽略 lucide-react 的 use client 指令，构建、两组 TypeScript 检查完成。浏览器执行了模拟收发、三种 Facebook 页面、WhatsApp Web 样本、英文 OCR、扩展加载、草稿及清空。

PASS 指该项在列明环境实际执行，MOCK ONLY 仅指合成数据或替代服务，BLOCKED 表示缺少外部条件，NOT TESTED 表示未实测，FAIL 表示已知缺口。不能以接口测试代替真实消息送达。

|编号|项目|结论|依据与边界|
|---|---|---|---|
|1|全新 Mac 安装|PASS|macOS 15 arm64，Python 3.12.4，空用户数据目录，非重装操作系统|
|2|全新 Windows 10/11|NOT TESTED|提供脚本和 Windows CI 配置，尚无实体设备验收|
|3|无 Docker|PASS|本机无 Docker|
|4|无 Node 安装|PASS|PATH 去掉 Node，解包预构建静态资源并启停|
|5|中文与空格|PASS|两个独立测试目录，程序目录也含中文|
|6|8765 占用|PASS|保留旧实例，新端口与扩展 local.json 一致|
|7|重复安装|PASS|控制地址、配置和实例复用|
|8|旧库迁移|PASS|SQLite 复制、校验，旧库 12 个会话可读取，正式模式收件箱隔离|
|9|更新失败恢复|PASS|故意缺失新版入口，旧库和旧版重新健康；真实 Release 在线全链路未测|
|10|停止与重启|PASS|受签名保护的本机控制入口|
|11|Facebook 模式|PASS|Playwright 选择后进入正式配置和空收件箱|
|12|WhatsApp 模式|PASS|同上，未使用真实账号|
|13|独立配置|PASS|两个独立用户目录、各自配置及密钥|
|14|WhatsApp 官方收发|BLOCKED|缺已授权 WABA、号码、签名事件与测试接收人|
|15|Facebook 官方收发|BLOCKED|缺主页授权、签名事件与测试接收人|
|16|Facebook 网页|MOCK ONLY|三个独立 DOM 样本，缺登录态|
|17|WhatsApp Web|MOCK ONLY|单会话方向、时间、重复 ID、混合会话暂停|
|18|连续消息|MOCK ONLY|V1 连续五条，V2 多轮发送限额|
|19|重复 Webhook|MOCK ONLY|两渠道正确/错误签名、重复十次、过期和跨渠道过滤|
|20|人工接管|MOCK ONLY|先人工回复及官方接口模拟受理后接管|
|21|发送失败与对账|MOCK ONLY|模拟受理、400、超时未知、禁止重发、送达回执；线上未测|
|22|设备真实断网再恢复|NOT TESTED|有超时测试，未中断员工网络|
|23|重启任务恢复|MOCK ONLY|发送中记录改为待对账，不盲重发|
|24|会话隔离|MOCK ONLY|按渠道、资产、客户构造标识|
|25|一套立即付款 P0|PASS|本地规则，虚构询盘|
|26|100 套营地 P1|PASS|本地规则，虚构询盘|
|27|真实联网背调|BLOCKED|上游真实安装、启动、GET / 和 /openapi.json 已测，缺 Tavily 和模型账户|
|28|同名与矛盾|PASS|V4 待复核，不确认主体|
|29|模型真实推理|BLOCKED|四种兼容协议及上下文输出只做模拟|
|30|多语真实翻译|BLOCKED|七语模板与摘要可用，未测真实模型|
|31|知识检索|PASS|审核、过期、关键词与本地向量|
|32|内部底价保护|PASS|模拟内部条目检索隔离及导出分区|
|33|数量更正|PASS|50 改 20，日期、币种、多个产品|
|34|桌面实际通知可见|NOT TESTED|通知请求和浏览器授权代码已写，未验证操作系统展示|
|35|另一台电脑知识互导|NOT TESTED|已通过单机公开与内部隔离、导出后再导入；实体跨机待验|

运行 scripts/smoke.py 会故意启动一个不存在的升级入口，日志中的该错误是回滚注入，须同时观察 PASS failed update recovery。Mac Intel、无 Python 的下载分支、密钥凭据库及正式 HTTPS 隧道均需单独实测。暂可受控试装，不能据此宣布生产验收。
