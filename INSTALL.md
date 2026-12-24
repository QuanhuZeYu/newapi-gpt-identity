# New API 下游匿名身份补丁

把这个包交给能访问下游源码的 Agent。安装完成后，站长只需在 **渠道 → 编辑 → 连接与模型 → 身份验证** 打开 **发送匿名身份**，粘贴上游接入串并保存。无须安装插件。

![渠道中的匿名身份开关](channel-ui.png)

## 发给 Agent

> 请按本包 INSTALL.md 给我的 New API 下游安装原生渠道开关。先确认运行版本和回退方式，在独立源码树应用补丁、构建并验证。保留现有业务数据、API Key、透传和渠道策略。不要让我把密钥贴进聊天。仅在已有发布授权范围内切换服务，最后告诉我去哪里开启。

## Agent 操作

1. 核对接流版本和部署方式，保留原程序或镜像及配置。使用当前版本的干净 Git 工作树。只有容器时，先取得与镜像匹配的源码。不要在运行中的容器里直接改文件。已实测官方 [rc.53](https://github.com/QuantumNous/new-api/releases/tag/v1.0.0-rc.53) 和 [b373c5fee](https://github.com/QuantumNous/new-api/commit/b373c5feed4867f920b82c325d2a5cbe8bea603e)。
2. 用发布页的 SHA-256 核对下载包。解压并进入包含 `install.py` 的目录。用 Python 3.9+、Git 执行以下命令，把路径改成实际源码根目录。

~~~sh
python3 install.py check /path/to/new-api
python3 install.py apply /path/to/new-api
python3 install.py verify /path/to/new-api
~~~

安装器校验两份补丁并自动选一份。重复安装无副作用。冲突或命中多份就停止，保留本地改动。`verify` 只检查源码。安装器不联网、不改数据库、不启动或替换服务。

3. 确认所有下游节点有一致且持久的本地密钥，按 `NEW_API_IDENTITY_SECRET`、`CRYPTO_SECRET`、`SESSION_SECRET` 顺序使用第一个非空值，至少 32 字节。若现有密钥不满足要求，单独生成 32 字节安全随机数，将十六进制文本通过密钥管理系统配置为 `NEW_API_IDENTITY_SECRET`。不得输出密钥或改动原有会话密钥。妥善备份，换本地密钥会改变匿名编号，还需要重新填写接入串。
4. 在源码根目录按原项目方式重建前后端。Docker 部署用原 Dockerfile 构建独立镜像标签，保留原挂载、网络及环境。二进制部署可用以下命令，沿用原发布的版本和构建参数。两个基线使用 Bun 1.4.4、Go 1.26.12。

~~~sh
docker build -t new-api:identity-v2 .
~~~

或在源码根目录构建独立程序。

~~~sh
cd web
bun install --frozen-lockfile
bun check -b
bun run build
cd ..
go build -o new-api-identity .
~~~

5. 依照该站原有发布方式验证候选程序及 `/api/status`，确认版本、数据库及挂载无误，按授权切换。多节点先全部更新再开功能。没有发布权限时交付候选产物和回退位置。

## 站长验收

- 选「网关 → New API」专用渠道。填 HTTPS 地址和上游 API Key，保留原有透传及优先级。开关默认关闭。每个上游单独开通，批量创建多渠道时不可共用接入串。
- 旧插件用户先在目标渠道解除旧身份实例，删除手动设置的 `X-Newapi-Identity` 头规则，再启用原生开关。新旧匿名编号不同。修改上游地址需要重新填写接入串。复制受保护渠道时，新副本默认手动停用且没有身份配置。
- 用普通令牌发一次 Chat 或 Responses 请求，让上游超管在用量详情确认匿名用户和令牌。内置测试只看连通性。需要原生定时检测与自动恢复，请上游启用兼容模式，并在下游启用异常自动禁用、定期渠道测试及成功后重新启用。测试或业务请求可能消耗额度。
- 若上游尚未安装接收端或未分配专用令牌和接入串，保持开关关闭。接入串只在本站后台填写，禁止放进命令行、仓库、工单或聊天。

## 回退

先确认上游允许无签名请求，或把业务切到备用渠道。关闭开关并保存会清除这条渠道的签名密钥。紧急回退优先切回已保留的旧程序或镜像。在源码树撤回时，从本包目录运行以下命令，再按原流程重建。不要覆盖后续改动或回滚在线数据库。

~~~sh
python3 install.py revert /path/to/new-api
~~~

此包仅包含下游改动。保留 New API 原项目署名、[许可](LICENSE)与[附加声明](NOTICE)。
