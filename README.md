# New API 下游渠道匿名身份

**已装 v2.0.0 可以直接接入。** 用充值时的账户登录上游，在 **个人设置 → 下游站点接入** 验证后点 **复制接入串**。找不到入口时，请上游给这个账户开通「下游兼容」。无需把 API Key 或接入串发给别人。

1. 在下游编辑 **网关 → New API** 渠道，填写上游 HTTPS 地址和同一账户的 API Key。
2. 在 **连接与模型 → 身份验证** 打开 **发送匿名身份**，粘贴接入串并保存。
3. 运行渠道检测，再用普通令牌发一次 Chat 或 Responses。检测也可能计费。

[下载 v2.1.0 安装包](https://github.com/QuanhuZeYu/newapi-gpt-identity/releases/download/v2.1.0/newapi-gpt-identity-downstream-v2.1.0.zip) · [SHA-256](https://github.com/QuanhuZeYu/newapi-gpt-identity/releases/download/v2.1.0/newapi-gpt-identity-downstream-v2.1.0.zip.sha256) · [安装与回退](INSTALL.md) · [上游说明](UPSTREAM.md)

**把 ZIP 和这句话交给 Agent**

> 按 INSTALL.md 安装或升级下游渠道开关。保留现有 API Key、透传和渠道策略。不要让我在聊天里提供密钥或接入串。

![渠道里的匿名身份开关](channel-ui.png)

## 什么时候需要升级

| 下游版本 | 兼容模式 | 强制模式 |
| --- | --- | --- |
| 官方原版 | 可用 API Key 调用，无法识别终端身份 | 支持范围内的请求会被拒绝 |
| v2.0.0 | 可发送终端身份，内置检测不签名 | 内置检测可能被拒绝，请先升级 |
| v2.1.0 | 正常调用，内置检测使用独立签名 | 全部节点升级并开启身份后再切换 |

从原版 v2.0.0 升级只更新渠道检测签名，保留原渠道和接入串。按下游现有策略配置自动禁用、定期检测和恢复。请求体透传、渠道优先级及备用上游由下游管理。

## 接入串怎么用

API Key 负责权限和计费。接入串用于签发匿名身份，包含独立密钥，请按密码保管。账户版上游允许同一账户的多把 Key 共用一个接入串。换 Key 无须换串，重置后要更新所有使用旧串的渠道。文件版上游的接入方式见[上游说明](UPSTREAM.md)。

适配官方 v1.0.0-rc.53 和 b373c5fee。支持 Chat、Completions、Responses、Responses Compact、图片生成和编辑的 HTTP 请求，含 Chat 和 Responses 流式请求。操练场和 WebSocket 不签名。兼容模式只接受完全无签名或签名有效的请求，错误签名仍会被拒绝。

依照 [AGPLv3](LICENSE) 分发，保留 [New API](https://github.com/QuantumNous/new-api) 的署名与[附加声明](NOTICE)。
