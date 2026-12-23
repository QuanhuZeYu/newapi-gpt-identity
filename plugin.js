// 新建实例默认作用于所有请求。务必改选「只在渠道添加」，再绑定合作站的专用渠道。
export const meta = {
  apiVersion: 1,
  key: "gpt-downstream-identity",
  name: "GPT 下游身份签名",
  description: "选择「只在渠道添加」，为合作站的 New API 专用渠道附加签名身份。请求体透传和渠道检测沿用原生流程",
  version: "1.1.0",
  author: { name: "QuanhuZeYu" },
  optional: true,
  configSchema: {
    type: "object",
    properties: {
      accessCode: {
        type: "string",
        format: "password",
        title: "上游接入串",
        description: "粘贴上游分配的「站点代号.签名密钥」，范围选「只在渠道添加」。旧版实例沿用原配置时留空",
      },
      advanced: {
        type: "boolean",
        title: "显示高级选项和旧版配置",
        description: "默认由接入串派生匿名密钥，上游站长可枚举编号。可另设本地密钥、限定渠道。收起后设置仍有效",
        default: false,
      },
      identityKey: {
        type: "string",
        format: "password",
        title: "本地匿名密钥（可选）",
        description: "在下游独立生成并保管 64 位小写十六进制随机串。留空时，轮换签名密钥会改变匿名标识",
        pattern: "^[0-9a-f]{64}$",
        visibleWhen: { advanced: true },
      },
      channelId: {
        type: "integer",
        title: "限定本地渠道编号（可选）",
        description: "填写后仅向该编号的渠道发送身份头。旧版配置必须保留此项",
        minimum: 1,
        maximum: 9007199254740991,
        visibleWhen: { advanced: true },
      },
      site: {
        type: "string",
        title: "旧版站点代号",
        description: "使用接入串时留空",
        pattern: "^[a-z0-9][a-z0-9_-]{0,47}$",
        visibleWhen: { advanced: true },
      },
      signingKey: {
        type: "string",
        format: "password",
        title: "旧版两站签名密钥",
        description: "使用接入串时留空",
        pattern: "^[0-9a-f]{64}$",
        visibleWhen: { advanced: true },
      },
    },
  },
};

const paths = [
  "/v1/chat/completions",
  "/v1/completions",
  "/v1/responses",
  "/v1/responses/compact",
  "/v1/images/generations",
  "/v1/images/edits",
];

function validId(id) {
  return Number.isSafeInteger(id) && id > 0;
}

function credentials(config) {
  let { site, signingKey } = config;
  const accessCode = (config.accessCode || "").trim();
  if (accessCode) {
    if (site || signingKey) {
      throw new Error("使用接入串时，请在高级选项中清空旧版站点代号和两站签名密钥");
    }
    const parts = /^([a-z0-9][a-z0-9_-]{0,47})[.]([0-9a-f]{64})$/.exec(accessCode);
    if (!parts) {
      throw new Error("接入串格式应为站点代号、英文句点和 64 位小写十六进制签名密钥");
    }
    site = parts[1];
    signingKey = parts[2];
  } else if (!site || !signingKey || !config.identityKey || !validId(config.channelId)) {
    throw new Error("请填写上游接入串，或在高级选项中保留完整的旧版四项配置");
  }
  if (config.identityKey === signingKey) {
    throw new Error("本地匿名密钥和两站签名密钥必须分别生成");
  }
  return { site, signingKey };
}

export function validateConfig(config) {
  credentials(config);
}

export function outbound(ctx) {
  const config = ctx.config;
  const channel = ctx.channel;
  if (!channel || channel.type !== 60 || !validId(channel.id) || !paths.includes(ctx.path)) {
    return { action: "continue" };
  }
  if (config.channelId !== undefined && channel.id !== config.channelId) {
    return { action: "continue" };
  }

  // 试运行只有管理员编号。身份只来自网关认证，缺少真实主体时保持原请求。
  if (!ctx.user || !validId(ctx.user.id) || !ctx.token || !validId(ctx.token.id)) {
    return { action: "continue" };
  }

  const { site, signingKey } = credentials(config);
  // 派生用途与请求签名分开。要防止持有共享密钥的站长枚举编号，请另填本地匿名密钥。
  const identityKey = config.identityKey || utils.hmacSHA256(
    "newapi-gpt-identity\nanonymous-key-v1\n" + site,
    signingKey
  );
  const user = String(ctx.user.id);
  const token = String(ctx.token.id);
  const subject = utils.hmacSHA256(["user-v1", site, user].join("\n"), identityKey);
  const keyId = utils.hmacSHA256(["token-v1", site, user, token].join("\n"), identityKey);
  // 时间和随机数按转发尝试生成。站点、身份、路径和时间全部纳入签名。
  const claims = ["v1", site, subject, keyId, utils.unixNow(), utils.uuid(), ctx.path].join(".");
  const signature = utils.hmacSHA256("newapi-gpt-identity\nPOST\n" + claims, signingKey);
  return {
    action: "continue",
    effects: [
      {
        type: "header.patch",
        set: { "X-Newapi-Identity": claims + "#" + signature },
      },
    ],
  };
}
