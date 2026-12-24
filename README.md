# GPT 下游身份插件

**只区分站点**，每站用一把专用 API Key 即可。要区分站内用户和令牌，先向上游领取接入串，再按下面三步操作。下游可用官方 New API。

## 下游接入

1. **建渠道**　选「网关 → New API」，填上游 HTTPS 地址（不带 `/v1`）、专用 API Key 和 GPT 模型。
2. **装插件**　在「插件管理」上传并启用 [plugin.js](https://github.com/QuanhuZeYu/newapi-gpt-identity/releases/download/v1.1.0/plugin.js)。在「请求处理」添加「GPT 下游身份签名」，选 **「只在渠道添加」**，粘贴接入串并保存。
3. **绑渠道**　回到这条渠道，在「请求插件」里选中刚建的实例，保存后点「测试」。

需要透传或自动恢复时，请上游开启兼容模式。**透传和渠道测试只能识别站点。**

<details>
<summary>怎么确认已识别用户？</summary>

用普通令牌发一次非透传的 Chat 或 Responses 请求，让上游超管在「用量详情」查看匿名用户和令牌。不要把实例绑定到其他上游，也不要转发、覆盖或记录 `X-Newapi-Identity`。

</details>

<details>
<summary>怎样自动禁用、恢复和更新余额？</summary>

先在渠道里打开「异常自动禁用」。再在「系统设置 → 请求策略 → 渠道健康」开启「失败时禁用」「定期渠道测试」「成功后重新启用」。测试模式选「主动检查已开启自动禁用的渠道」。若只想复查已经停用的渠道，选「仅检查被自动禁用的渠道」。按需设置优先级和备用渠道。

- 单个测试按钮只检测。批量或定期检测可在超出响应阈值时停用渠道。真实请求按官方错误来源、状态码和关键词规则处理。默认状态码范围为 401，403、429、500 不保证停用。手动停用的渠道不会被自动打开。
- 余额更新建议使用单把有额度上限的上游令牌。确认 `/api/status` 和 `/api/usage/token/` 可用。如需周期更新，在下游设置 `CHANNEL_UPDATE_FREQUENCY`，单位为正整数分钟。渠道测试可能正常消耗上游额度。

</details>

<details>
<summary>上游站长如何开通接入串？</summary>

下载 [upstream.patch](upstream.patch)。要兼容透传和渠道检测，请为对应站点设置 `allow_unsigned: true`。

补丁基于官方 [b373c5fee](https://github.com/QuantumNous/new-api/commit/b373c5feed4867f920b82c325d2a5cbe8bea603e)，也已核对 [v1.0.0-rc.53](https://github.com/QuantumNous/new-api/releases/tag/v1.0.0-rc.53)。先在对应源码根目录检查并应用补丁，再按官方方式重建前端和后端。其他版本先核对差异。

~~~sh
git apply --check /path/to/upstream.patch
git apply /path/to/upstream.patch
~~~

每个站点独立分配普通账户和专用令牌。配置共享 Redis，把环境变量 `NEW_API_DOWNSTREAM_IDENTITY_FILE` 指向应用账号独占可读的 JSON 文件，Linux 权限设为 `0600`。配置在启动时加载，所有接流节点使用同一份绑定。以下编号和密钥占位符必须替换。

~~~json
[
  {
    "site": "partner-a",
    "user_id": 42,
    "token_ids": [101],
    "allow_unsigned": true,
    "signing_key": "替换为独立生成的64位小写十六进制随机串"
  }
]
~~~

- `user_id` 和 `token_ids` 取上游本地编号。站点代号最长 48 位，以小写字母或数字开头，其余可含 `-`、`_`。每站用安全随机数生成 32 字节密钥并转成 64 位小写十六进制文本。不要复用 API Key。
- 将 `site` 与 `signing_key` 用一个英文句点拼成 `站点代号.签名密钥`，通过安全渠道交给下游。专用 API Key 单独填写在渠道里。不要把接入串放进仓库、工单、截图或访问日志。
- `allow_unsigned: true` 接受完全没带身份头的正常调用。省略或设为 `false` 时保留严格模式，缺签名的生成请求及内置测试会失败。启用插件前先更新全部接收节点。
- 签名覆盖匿名标识、站点、请求路径、签发时间和随机数，正文由 HTTPS 保护。允许过去 60 秒至未来 15 秒，Redis 原子占用随机数 90 秒。空头、重复头、错误签名、重复签名和未绑定令牌自报身份均拒绝。签名校验的 Redis 不可用时返回 503。

</details>

<details>
<summary>隐私、支持范围、旧版升级与撤回</summary>

- 身份由下游站长签发，只代表其站内编号。默认从接入串派生匿名密钥，持有共享密钥的人可能枚举编号。需要隔离时，在高级选项填写独立的本地匿名密钥，仅由下游保管。密码框只遮盖显示，需保护后台和备份。
- 多条专用渠道可以共用同一站点配置。高级选项可限制本地渠道编号。旧版四项配置继续有效。迁移至接入串时保留 `identityKey` 和 `channelId`，清空 `site` 和 `signingKey`。没有独立匿名密钥时，轮换签名密钥会改变匿名标识。
- 支持签名的路径有 Chat Completions、Completions、Responses、Responses Compact、JSON 图片生成和编辑。兼容官方 Chat 转 Responses。原生 WebSocket、Realtime、multipart 等路径不承诺逐用户识别。兼容模式下，缺签名的请求只能应用站点级限制。
- 撤回增强时先确认上游允许无签名调用，再解绑实例。需要终止合作时先撤销专用 API Key，再移除站点绑定。停用脚本不会删除历史日志。

已在本机用官方 `rc.53` 下游、补丁上游、固定响应和 Redis 兼容服务核对单项配置、两名用户与三把令牌、Chat、Responses、透传、单次与批量测试、余额更新、自动禁用及恢复、日志可见性。未调用付费模型。

</details>

本项目采用 [AGPLv3](LICENSE)。接收端是对上游官方源码的修改，保留其[附加声明](NOTICE)和[原项目](https://github.com/QuantumNous/new-api)归属。
