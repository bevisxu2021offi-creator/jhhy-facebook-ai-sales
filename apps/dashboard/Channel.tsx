import React, { useState } from "react";
import {
  Phone,
  MessageCircle,
  FlaskConical,
  LockKeyhole,
  ArrowRight,
  Box,
  ShieldCheck,
} from "lucide-react";
export const teamURL =
  "https://github.com/bevisxu2021offi-creator/jhhy-facebook-ai-sales/tree/feature/v3-sales-intelligence";
export function Share({ channel }: { channel: string }) {
  const [message, set] = useState("");
  const prompt =
    "请在运行你的这台电脑上，为当前登录用户安装 JHHY AI Sales Assistant V3。项目地址 " +
    teamURL +
    " 。使用 feature/v3-sales-intelligence 分支，先读 AGENTS.md 和 INSTALL.md。请用本机用户目录，全新安装不要连接其他人的电脑。" +
    (channel && channel !== "demo"
      ? "选择 " + names[channel] + "，"
      : "让我选择渠道，") +
    "启动并检查工作台，真实外发等我另行授权。";
  async function copy(t: string, success: string) {
    try {
      await navigator.clipboard.writeText(t);
      set(success);
    } catch {
      set("请手动复制下方内容");
    }
  }
  if (!(import.meta as any).env?.VITE_PUBLISHED)
    return <p>V3 内测版，请向负责人获取安装包。</p>;
  return (
    <div className="share">
      <div>
        <strong>给同事安装</strong>
        <p>
          把链接交给同事电脑上的
          AI，程序会下载到同事自己的电脑。账号、密钥和客户记录不会随链接共享。
        </p>
      </div>
      <div>
        <button onClick={() => copy(teamURL, "已复制 GitHub 安装链接")}>
          复制安装链接
        </button>
        <button onClick={() => copy(prompt, "已复制完整安装指令")}>
          复制 AI 安装指令
        </button>
      </div>
      <small role="status">{message}</small>
      <details>
        <summary>查看链接与安装指令</summary>
        <a href={teamURL} target="_blank" rel="noreferrer">
          {teamURL}
        </a>
        <p>{prompt}</p>
      </details>
    </div>
  );
}
export const names: any = {
  facebook: "Facebook",
  whatsapp: "WhatsApp",
  demo: "Demo",
};
const options: any[] = [
  [
    "whatsapp",
    Phone,
    "通过 WhatsApp Cloud API 收发客户消息",
    "也可在 WhatsApp Web 复制草稿",
  ],
  [
    "facebook",
    MessageCircle,
    "通过 Messenger 收发主页私信",
    "也可在 Business Suite 辅助回复",
  ],
  ["demo", FlaskConical, "使用 12 条虚构客户询盘", "无需账号，消息仅写入本机"],
];
export function Wizard({ run }: any) {
  const [choice, set] = useState("");
  return (
    <div className="wizard">
      <div>
        <b>
          <Box /> JHHY HOUSE　/　SALES ASSISTANT 2.0
        </b>
        <h1>这台电脑主要处理哪个渠道？</h1>
        <p>
          客户资料保存在当前员工的电脑上。接通官方 API
          后，可以直接向客户发送真实消息。
        </p>
        <div className="options">
          {options.map(([k, Icon, t, h]) => (
            <button
              key={k}
              className={choice === k ? "chosen" : ""}
              onClick={() => set(k)}
            >
              <Icon />
              <strong>
                {names[k]} {k === "demo" ? "模拟体验" : "Sales Assistant"}
              </strong>
              <span>{t}</span>
              <small>{h}</small>
            </button>
          ))}
        </div>
        <div className="row">
          <small>
            <LockKeyhole />{" "}
            {choice === "demo"
              ? "Demo 只模拟，不会发送真实消息"
              : "首次使用为草稿模式，授权后可人工发送或开启自动回复"}
          </small>
          <button
            className="primary"
            disabled={!choice}
            onClick={() => run("choose", { channel: choice })}
          >
            确认并进入 <ArrowRight />
          </button>
        </div>
        <Share channel={choice} />
      </div>
    </div>
  );
}
export function Setup({ d, run, api, save }: any) {
  const s = d.local,
    wa = s.channel === "whatsapp",
    demo = s.channel === "demo";
  const [result, R] = useState("");
  async function command(op: string, body: any = {}) {
    try {
      let a = await api("/v2/" + op, body);
      R(a.status === "saved" ? "已保存" : JSON.stringify(a, null, 2));
    } catch (e) {
      R(String(e));
    }
  }
  const test = (key: string, title: string) => {
    let state = s.checks[key] || "unconfigured";
    if (key === "official" && demo) state = "demo";
    return (
      <div className="row">
        <span>{title}</span>
        <button
          disabled={state === "demo"}
          onClick={() => command("check", { service: key })}
        >
          <span className={"state " + state}>●</span>
          {{
            connected: "已验证",
            unconfigured: "待验证",
            failed: "连接失败",
            expired: "授权已失效",
            denied: "权限不足",
            demo: "Demo",
            requested: "已请求系统通知",
          }[state as string] || state}{" "}
          · 测试
        </button>
      </div>
    );
  };
  const field = (k: string, title: string, secret = false) => (
    <label key={k}>
      {title}
      <input
        name={k}
        defaultValue={secret ? "" : (s[k] ?? "")}
        type={secret ? "password" : "text"}
        autoComplete="off"
        placeholder={secret ? "留空保留已存密钥" : title}
      />
    </label>
  );
  const enabled = (k: string, t: string) => (
    <label>
      <input type="checkbox" defaultChecked={s[k]} name={k} />
      {t}
    </label>
  );
  return (
    <div className="setup">
      <section>
        <h3>
          <ShieldCheck /> {names[s.channel]} · 业务接入
        </h3>
        <p>
          {demo
            ? "Demo 仅使用模拟收件箱，不接入真实账户。"
            : wa
              ? "Cloud API 使用已授权的 Phone Number ID。现有手机号码先验证共存资格，切勿直接迁移。"
              : "主页自动化需要 Messenger 应用和 Page 授权。个人聊天仅可手工辅助。"}
        </p>
        {!demo && (
          <ol className="steps">
            <li>填写官方 API 资料并保存，测试账号读取权限。</li>
            <li>将独立回调地址接入 Meta，并接收一条已签名的客户测试消息。</li>
            <li>
              启用人工发送，在智能聊天核对客户并确认发送。自动发送需额外授权。
            </li>
          </ol>
        )}
        <div className="share">
          <strong>Chrome 辅助模式 · 仅草稿</strong>
          <p>
            在当前员工电脑打开 Chrome
            扩展管理，启用开发者模式并加载已解压的扩展。
          </p>
          <button
            onClick={async () => {
              await navigator.clipboard.writeText(s.home + "/extension");
              R("已复制当前电脑插件目录，请勿当作安装链接分享");
            }}
          >
            复制这台电脑的插件路径
          </button>
        </div>
        <p>
          点击插件图标并分析一条当前会话，然后测试连接。更改端口后请重新加载插件。
        </p>
        {test("plugin", "Chrome 辅助")}
        {test("official", "官方资产读取")}
        {test("model", "模型列表")}
        {test("research", "深度背调接口")}
        {test("desktop", "桌面通知")}
        <p>
          知识库 · {d.kb.length} 个版本，最近更新{" "}
          {d.kb[0] ? new Date(d.kb[0].updated * 1000).toLocaleString() : "—"}
        </p>
        <p>另一渠道未启用。电脑休眠、关机或断网会中断收件。</p>
        {!demo && (
          <>
            <h3>独立回调端口</h3>
            <code>http://127.0.0.1:{s.hook}/webhook</code>
            <p>
              仅将上述端口接到 HTTPS
              隧道，工作台地址不能用于回调或分发。回调验证{" "}
              {s.checks.callback === "connected" ? "已收到" : "待完成"}
              ，最近签名事件{" "}
              {s.last_event
                ? new Date(s.last_event * 1000).toLocaleString()
                : "暂无"}
            </p>
            <button
              onClick={async () => {
                let v = await api("/v2/verify", {});
                await navigator.clipboard.writeText(v.verify);
                R("验证字符串已复制");
              }}
            >
              复制回调验证字符串
            </button>
            <h3>
              真实发送 ·{" "}
              {s.send && s.verified ? (s.auto ? "允许自动" : "仅人工") : "关闭"}
            </h3>
            <button onClick={() => command("permissions", { send: false })}>
              停止真实发送
            </button>
            {[false, true].map((v) => (
              <button
                key={String(v)}
                disabled={
                  !s.verified ||
                  !s.last_event ||
                  s.checks.callback !== "connected"
                }
                onClick={() => {
                  if (
                    confirm(
                      "授权本机通过 " +
                        names[s.channel] +
                        (v
                          ? " 在 Auto 会话自动发送低风险消息？"
                          : " 进行人工确认发送？"),
                    )
                  )
                    command("permissions", {
                      send: true,
                      auto: v,
                      confirm: s.channel,
                    });
                }}
              >
                {v ? "启用 Auto 权限" : "仅启用人工发送"}
              </button>
            ))}
          </>
        )}
        <h3>数据及版本 · {s.version}</h3>
        <button onClick={() => command("backup")}>备份数据库</button>
        <button onClick={() => command("doctor")}>故障诊断</button>
        <button onClick={() => command("update")}>检查更新</button>
        <pre aria-live="polite">{result}</pre>
        <Share channel={s.channel} />
      </section>
      <section>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            let form = e.currentTarget,
              body: any = Object.fromEntries(new FormData(form));
            for (let k in body) if (body[k] === "") delete body[k];
            for (let k of ["desktop", "sound", "autostart"])
              body[k] = !!body[k];
            body.minutes = body.minutes.split(",").map(Number);
            await command("settings", body);
            form
              .querySelectorAll("input[type=password]")
              .forEach((x) => ((x as HTMLInputElement).value = ""));
          }}
        >
          {!demo && (
            <>
              <h3>官方 API</h3>
              {field("account", wa ? "Phone Number ID" : "Facebook Page ID")}
              {wa && field("waba", "WhatsApp Business Account ID")}
              {field("graph", "Graph 版本（以应用后台为准）")}
              {field("token", "Access Token", true)}
              {field("secret", "Meta App Secret", true)}
              {field("callback", "HTTPS 回调地址")}
            </>
          )}
          <h3>模型与调查</h3>
          <label>
            模型服务
            <select name="PROVIDER" defaultValue={s.PROVIDER || "mock"}>
              {[
                "mock",
                "openai",
                "deepseek",
                "openrouter",
                "ollama",
                "custom",
              ].map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </label>
          {field("endpoint", "自定义兼容服务地址（仅 custom）")}
          {field("timeout", "超时秒数（5 到 180）")}
          {field("MODEL", "模型名称")}
          {field("MODEL_KEY", "模型密钥", true)}
          {field("MODEL_CAP", "模型每次预留 USD")}
          {!demo && (
            <>
              {field("TAVILY_API_KEY", "Tavily 密钥", true)}
              {field("RESEARCH_URL", "深度调查本机地址")}
              {field("RESEARCH_TOKEN", "调查代理令牌", true)}
              {field("REVIEWED_URLS", "已核准官网，逗号分隔")}
              {field("RESEARCH_CAP", "调查每次预留 USD")}
            </>
          )}
          <small>
            密钥通过系统凭据库保存。非零费用还需在系统设置中配置预算。提交密钥前请先取得授权。
          </small>
          <h3>提醒与安全</h3>
          {field("limit", "连续自动回复上限")}
          {field("cooldown", "自动回复间隔（秒）")}
          {field("repeat", "重复提醒间隔（秒）")}
          <label>
            P0–P4 分钟
            <input
              name="minutes"
              defaultValue={d.rules.priority.minutes.join(",")}
            />
          </label>
          {enabled("desktop", "系统桌面通知")}
          {enabled("sound", "浏览器声音")}
          {enabled("autostart", "登录电脑后启动")}
          <button
            type="button"
            onClick={() => window.Notification?.requestPermission()}
          >
            授权浏览器通知
          </button>
          <button className="primary">保存渠道设置</button>
          <p role="status">
            {result.startsWith("{") ? "查看左侧诊断结果" : result}
          </p>
        </form>
      </section>
    </div>
  );
}
