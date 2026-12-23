# JHHY Sales Copilot

执行 ./scripts/extension.sh 后，在 chrome://extensions 打开开发者模式，加载已解压的 apps/chrome-extension/dist。打开 http://127.0.0.1:8765/mock，点击工具栏图标获得 activeTab，在侧边栏点开始辅助，再分析当前会话。若服务设置 ADMIN_KEY，插件需单独 EXT_KEY。停止或切换后重新启动。禁止把真实客户资料用于模拟测试。

Manifest V3 使用 scripting 动态注入、MutationObserver、Side Panel 和 storage.session。存储仅记录最后动作，消息快照保留在内存。只分析可见、带名称、方向可判断的行。用消息 ID 或时间、文本和方向组合去重，无 ID 且完全相同的两条可能合并。结构不明确即暂停，切换标签页或来源变更会清理；不读取 Cookie 或模拟发送。重新背调只重新提取本次快照的企业线索，人工接管只暂停插件，不回写 Chatwoot。服务端 /assist 无状态，因此不会形成第二条发送链，跨渠道同一消息没有统一 ID 匹配。

|测试|结果|
|---|---|
|Messenger main/grid、Business Suite main/log、Marketplace dialog/grid|三种独立合成页面通过，均未实测登录页|
|新增、连续五条、重复 ID、方向和时间、切换、结构失效|Playwright 通过|
|加载 MV3、注入、调用本地草稿、切换清除|Chromium 测试配置通过，打开 panel.html 测试|
|本地 Tesseract 英文 Need 100 units|单个合成样本完全匹配，置信度 96，不能当作总体准确率|
|鼠标框选、裁剪、扩展本地 OCR|合成截图通过。无头环境未获工具栏 activeTab，真实 captureVisibleTab 被拒绝，此项仅替换截图返回值|
|真实网站、原生侧栏点击、真实标签截图、多语言 OCR|未验收|

OCR 在独立触发后要求唯一聊天容器，遇密码框或 iframe 拒绝。captureVisibleTab 的浏览器接口先产生整个可视区内存图像，仅裁剪结果进入识别，不写截图文件。操作时保持前台和窗口稳定，避免任何非业务内容进入视口。所有结果均需人工校对再分析。真实部署前仍需核验标签页竞争、遮挡、同名客户和站点 DOM 变更。
