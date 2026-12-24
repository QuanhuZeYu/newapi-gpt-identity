# New API 渠道匿名身份

**[下载下游补丁包 v2.0.0](https://github.com/QuanhuZeYu/newapi-gpt-identity/releases/download/v2.0.0/newapi-gpt-identity-downstream-v2.0.0.zip)** · [SHA-256](https://github.com/QuanhuZeYu/newapi-gpt-identity/releases/download/v2.0.0/newapi-gpt-identity-downstream-v2.0.0.zip.sha256) · [安装与回退](INSTALL.md) · [上游接收端](UPSTREAM.md)

1. 把 ZIP 交给能访问 New API 源码的 Agent，告诉它「按 INSTALL.md 安装下游渠道开关」。
2. 在 **渠道 → 编辑 → 连接与模型 → 身份验证** 打开 **发送匿名身份**，粘贴上游提供的接入串，保存。

![渠道里的匿名身份开关](channel-ui.png)

适用于「网关 → New API」渠道，无须安装插件。请求体透传、渠道优先级和备用上游由下游自行设置。要用内置检测自动恢复，请上游开启兼容模式。

<details>
<summary>接入串有什么用？</summary>

API Key 负责授权和计费。接入串由站点代号和独立签名密钥组成，用来证明匿名身份由下游签发。HTTPS 保护传输。下游用本地密钥生成匿名用户和令牌编号，同一站点可以识别重复调用。签名头不包含用户名、原始编号、终端令牌或接入串。业务正文仍按渠道配置转发。

</details>

<details>
<summary>怎么验收？旧版如何迁移？</summary>

旧版用户先解除该渠道的身份插件绑定，移除手动设置的 `X-Newapi-Identity` 头规则，再打开原生开关。迁移后匿名编号会变化。

用普通令牌发一次 Chat 或 Responses 请求，请上游超管在用量详情确认匿名用户和令牌。内置测试只看连通性。

</details>

<details>
<summary>版本与范围</summary>

基于官方 `v1.0.0-rc.53` 和 `b373c5fee`。已在本机验证 Chat、Responses 的 HTTP 和 SSE、同站重试与跨站切换。另处理 Completions、Responses Compact 和图片生成、编辑的 HTTP 路径。内置测试、无终端令牌的操练场及 WebSocket 不签名。兼容模式接受完全无签名的请求，只能识别到站点。

</details>

依照 [AGPLv3](LICENSE) 分发，保留 [New API](https://github.com/QuantumNous/new-api) 的署名与[附加声明](NOTICE)。
