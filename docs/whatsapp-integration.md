# WhatsApp 接入与员工操作

## 号码选择

普通个人 WhatsApp 不直接充当 Cloud API 业务号码。可先用 Web 辅助，不注销、不迁号。WhatsApp Business App 已有号码先查看官方 Embedded Signup 是否为当前国家、号码、应用版本、业务资产和服务商提供共存选项。未取得此公司账号，无法判定资格。如果界面要求删除旧账户、迁移或解绑，立即停止，先核实历史记录、设备和业务连续性。共存可能要求重新关联 Web、桌面等设备。不要假设所有聊天记录能同步，或 Cloud API 上线后手机一定能继续用。参考 [Meta 共存说明](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users) 与 [Chatwoot 快速接入及限制](https://app.chatwoot.com/hc/user-guide/articles/1752129193-how-to-use-whatsapp-embedded-signup)。

## Cloud API 实际工作路径

1. 先用 Meta 官方测试资产。管理员在 [WhatsApp Business Platform](https://developers.facebook.com/documentation/business-messaging/whatsapp/overview) 配置应用、业务组合、WABA 和可用测试号码。核实 whatsapp_business_messaging、whatsapp_business_management 及适用的应用审核、业务验证和资产分配。按后台实际版本填写 Graph 版本。
2. 本机“渠道设置”填写 Phone Number ID（非手机号或 WABA ID）、业务令牌和 App Secret。保存后测试官方资产读取。读取成功仅确认 GET /{phone_number_id} 返回匹配 ID。令牌与应用密钥存系统凭据库。
3. 按[回调隔离说明](facebook-integration.md)为此电脑独立建立 HTTPS /webhook，输入验证字符串，在 WhatsApp Business Account 订阅 messages，并确认应用已经订阅所选业务资产。文字以 messages[].from、id、timestamp 关联；图片及文件只呈现类型、说明或文件名并接管，不自动下载 PDF。状态从 statuses[] 合并。收到消息不等于可以向任意号码发送。
4. 从获准的测试号码主动发入文本，确认渠道与客户，再主动开启人工发送。服务端 POST /{phone_number_id}/messages，使用 Bearer 令牌和 messaging_product=whatsapp。成功时记录 messages[0].id 等待状态回调。仅支持已收到询盘的文字响应。已受理、已发送、已送达、已读、失败分别记录。人工回复后转接管。状态不明先人工对账。
5. [Meta 计费与服务窗口](https://whatsappbusiness.com/products/platform-pricing/)按消息类别、市场等区分。普通客服回复限制在最近客户消息后 24 小时，窗口外需要另行核实合规模板、同意及费用。本版不在窗口外发消息，未实现模板发送。业务应用内的消息不自动延长 API 窗口。
6. 仅使用 Web 辅助时，打开 [WhatsApp Web](https://web.whatsapp.com/)，点击插件图标，主动开始。读取单个前台会话的可见行、方向和时间，切换时清空旧草稿，方向不明或群组停止处理。由员工复制并在网页上手工发送，不需要业务号码迁移。

## Chatwoot 选项

对照 75a09870 的 app/services/whatsapp/providers/whatsapp_cloud_service.rb、incoming_message_whatsapp_cloud_service.rb，提供文字、媒体与模板相关方法，源码存在多处历史版本路径。本项目不照搬版本。参考 [手动 Cloud API 通道](https://www.chatwoot.com/hc/user-guide/articles/1756799850-how-to-setup-a-whats_app-channel-manual-flow)。未部署 Chatwoot，V2 选择直连；同一资产不应并行启用多个自动回复系统。
