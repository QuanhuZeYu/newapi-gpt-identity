# New API 下游匿名身份 · 含渠道检测签名

## 交给 Agent

> 按本包说明安装或升级 New API。请保留旧程序、数据、API Key、透传和渠道策略。验证后告诉我在哪里开启。不要在聊天中索取或展示接入串。只在已授权范围内发布。

1. 核对运行版本和 ZIP 的 SHA-256。保留现有镜像或程序与配置，用对应版本的独立 Git 工作树。已验证官方 `v1.0.0-rc.53` 和 `b373c5fee`。
2. 在解压目录用 Python 3.9+ 和 Git 执行以下命令，替换源码路径。新站安装完整补丁，已装 v2.0.0 的站点只升级渠道检测。重复安装无副作用。如有冲突请停止，保留本地修改。

~~~sh
python3 install.py check /path/to/new-api
python3 install.py apply /path/to/new-api
python3 install.py verify /path/to/new-api
~~~

3. 所有下游节点使用相同的持久密钥。依次选择 `NEW_API_IDENTITY_SECRET`、`CRYPTO_SECRET`、`SESSION_SECRET` 中第一个非空值，至少 32 字节。不满足时单独配置 `NEW_API_IDENTITY_SECRET`，保持原会话密钥不变。更换本地密钥会改变匿名编号，需重新填写接入串。
4. 按原方式构建独立镜像或程序，检查 `/api/status`、渠道和日志后按授权切换。安装器只修改源码。二进制部署可在源码目录执行以下命令，沿用站点原有构建参数。

~~~sh
cd web
bun install --frozen-lockfile
bun run typecheck
bun run build
cd ..
go build -o new-api-identity .
~~~

## 站长操作

1. 上游开通后，登录上游的 **个人设置 → 下游站点接入**，验证后复制接入串。同一账户的多个 API Key 和渠道可共用。重置会立即废止旧串，需更新所有相关渠道。
2. 在下游 **网关 → New API** 渠道填写 HTTPS 地址及该账户的 API Key。在 **连接与模型 → 身份验证** 打开 **发送匿名身份**，粘贴接入串并保存。多渠道需逐条配置，修改上游地址需要重新填写。已配好且接入串未变的渠道可直接验证。
3. 先用兼容模式运行渠道检测，再用普通令牌发一次 Chat 或 Responses。所有节点升级后再启用强制模式并复测。检测使用独立匿名身份，也可能计费。自动恢复沿用下游的异常禁用、定期检测与成功后重新启用设置。

支持 Chat、Completions、Responses、Responses Compact、图片生成和编辑的 HTTP 请求。操练场和 WebSocket 不签名。不要在聊天、命令、工单或仓库中放入密钥或接入串。

## 回退

先让上游改回兼容模式，或切到备用渠道。紧急情况切回保留的程序或镜像。源码回退请按原来状态二选一，然后重新构建，不回滚业务数据。

- 退到原版 v2.0.0，保留渠道开关。执行 `python3 install.py revert /path/to/new-api --to-v2`。
- 完整撤销本包，移除渠道开关。执行 `python3 install.py revert /path/to/new-api`。

本包修改了 [New API](https://github.com/QuantumNous/new-api) 的渠道身份及内置检测流程。按 [AGPLv3](LICENSE) 分发，保留原作者署名与[附加声明](NOTICE)。
