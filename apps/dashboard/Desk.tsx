import React, { useState as use, useEffect } from "react";
import {
  House,
  Users,
  Settings,
  BookOpen,
  Phone,
  MessagesSquare,
  Box,
  Copy,
  Clock3,
  GraduationCap,
  ClipboardPaste,
  ArrowRight,
  TriangleAlert,
  FileText,
  ChevronRight,
  ShieldCheck,
  Activity,
} from "lucide-react";
import { names } from "./Channel";
import "./desk.css";
const labels: any = {
  S: "重点大客户",
  A: "高价值客户",
  B: "值得跟进",
  C: "初步咨询",
  D: "低优先级客户",
  U: "暂时缺少信息",
  P0: "必须立即回复",
  P1: "请尽快联系",
  P2: "优先跟进",
  P3: "正常跟进",
  P4: "稍后处理",
  V1: "企业信息已核实",
  V2: "企业信息基本匹配",
  V3: "暂时无法核实",
  V4: "客户资料存在矛盾",
  V5: "存在明确风险，请人工确认",
  L0: "新客户",
  L1: "正在了解需求",
  L2: "需求已明确",
  L3: "正在讨论方案",
  L4: "已进入报价阶段",
  L5: "正在谈价格",
  L6: "正在确认合同或付款",
  L7: "已成交",
  L8: "暂停跟进",
};
const example =
  "Hi, we need 100 container houses for a construction project in Saudi Arabia. Could you send us your best price?";
const date = (x: number) => new Date(x * 1000).toLocaleDateString("zh-CN");
const pretty = (x: any) => JSON.stringify(x, null, 2);
function Links({ s, request, tip }: any) {
  const wa = s.channel === "whatsapp";
  return (
    <div className="sheet">
      <h3>在聊天页面使用助手</h3>
      <p>先打开一个客户的对话。登录状态请在聊天页面确认，助手不会读取密码。</p>
      {s.channel !== "demo" && (
        <a
          href={
            wa
              ? "https://web.whatsapp.com/"
              : "https://www.facebook.com/messages/"
          }
          target="_blank"
          rel="noreferrer"
        >
          打开 {wa ? "WhatsApp" : "Facebook"} ↗
        </a>
      )}{" "}
      <button
        onClick={async () => {
          const x = await request("/v2/check", { service: "plugin" });
          tip(
            x?.status === "connected"
              ? "最近 90 秒内助手已连接"
              : "暂未连接，请点击插件的开始辅助。仍可手动粘贴消息。",
          );
        }}
      >
        检查插件是否连接
      </button>
      <details>
        <summary>如何安装插件？</summary>
        <p>
          ① 点击下方按钮复制位置。② 在 Chrome 地址栏输入
          chrome://extensions，打开右上角「开发者模式」。③
          点击「加载已解压的扩展程序」，选择复制的位置。Mac 按 ⌘⇧G
          粘贴位置，Windows 粘贴到地址栏。④ 在聊天页点拼图图标，选择
          JHHY，点击开始辅助。
        </p>
        <button
          onClick={() =>
            navigator.clipboard
              .writeText(s.home + "/extension")
              .then(() => tip("已复制本机插件位置"))
          }
        >
          复制插件位置
        </button>
      </details>
      <p>
        聊天读取以侧栏识别结果为准 · 可用本地摘要与草稿 ·{" "}
        {s.auto ? "自动回复需逐项审批" : "自动发送未开启"}
      </p>
    </div>
  );
}
function Tutorial({ end, tip }: any) {
  const [step, S] = use(0);
  const lessons = [
    "这是虚构客户发来的消息",
    "先看中文翻译",
    "核对客户的需求",
    "为什么要优先跟进？",
    "检查建议回复",
    "复制后回到聊天页",
    "查看背景与接管",
  ];
  const reply =
    "Could you share your preferred layout, destination port and company name so we can prepare a quote?";
  return (
    <div className="intro">
      <div className="sheet">
        <b>新手教学 · 模拟练习　{step + 1} / 7</b>
        <button className="right" onClick={end}>
          跳过教学
        </button>
        <h1>{lessons[step]}</h1>
        <div className="bubble">{example}</div>
        <p>
          {
            [
              "本练习不会发给客户，也不会写入客户档案。",
              "您好，我们在沙特的建筑项目需要 100 套集装箱房，能给我们最优惠的价格吗？",
              "100 套集装箱房 · 沙特阿拉伯 · 建筑项目",
              "采购量大且正在询价，请在 15 分钟内联系。正式报价由负责人确认。",
              "先问布局、目的港和公司名称，暂不承诺价格。",
              "复制不会自动发送。先在聊天页核对客户及内容。",
              "在客户详情展开「客户背景」。遇到付款、投诉或合同问题，点击「我来接管」，暂停当前会话的自动回复。",
            ][step]
          }
        </p>
        {step >= 4 && step <= 5 && <div className="bubble">{reply}</div>}
        <button
          className="primary"
          onClick={async () => {
            if (step === 5) {
              await navigator.clipboard.writeText(reply);
              tip("练习回复已复制");
            }
            step === 6 ? end() : S(step + 1);
          }}
        >
          {step === 5 ? "复制回复" : step === 6 ? "完成教学" : "下一步"}{" "}
          <ArrowRight />
        </button>
      </div>
    </div>
  );
}
function FileRead({ api, fill, tip }: any) {
  const [lang, L] = use("eng"),
    [file, F] = use<File>(),
    [book, B] = use<any>(),
    [sheet, S] = use(0),
    [header, H] = use(1),
    [busy, W] = use(false);
  async function read(f: File, s = 0, h = 1) {
    W(true);
    B(null);
    try {
      if (f.size > 6000000) throw Error("文件超过 6 MB，请拆分后上传");
      if (f.type.startsWith("image/")) {
        const { createWorker } = await import("tesseract.js");
        const base = location.origin + "/ocr/";
        const w = await createWorker(lang, 1, {
          workerBlobURL: false,
          workerPath: base + "worker.min.js",
          corePath: base + "tesseract-core-lstm.wasm.js",
          langPath: base,
        });
        try {
          let r = await w.recognize(f);
          if (!r.data.text.trim()) throw Error("未识别到文字，请人工查看原图");
          fill(r.data.text);
          tip("识别置信度 " + r.data.confidence + "%，请逐项核对");
        } finally {
          await w.terminate();
        }
      } else {
        let form = new FormData();
        form.append("file", f);
        const r = await api("/v3/document?sheet=" + s + "&header=" + h, form);
        if (r.columns) B(r);
        fill(r.text);
      }
    } catch (e) {
      tip("未能读出文件。请查看原件，或换成文字粘贴。");
    } finally {
      W(false);
    }
  }
  return (
    <details>
      <summary>上传聊天截图、图片或询价单</summary>
      <p>
        本机识别文字，图纸和扫描件需人工核实。支持图片、文字
        PDF、Word、Excel、CSV、TXT 和 Markdown。表格最多预览 100 行。
      </p>
      <select value={lang} onChange={(e) => L(e.target.value)}>
        {Object.entries({
          eng: "英文",
          chi_sim: "中文",
          spa: "西班牙文",
          fra: "法文",
          ara: "阿拉伯文",
          por: "葡萄牙文",
          rus: "俄文",
        }).map(([k, v]) => (
          <option value={k} key={k}>
            {v}
          </option>
        ))}
      </select>
      <input
        type="file"
        disabled={busy}
        accept="image/*,.xlsx,.csv,.txt,.md,.docx,.pdf"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) {
            F(f);
            H(1);
            S(0);
            read(f);
          }
        }}
      />
      {busy && "正在本机识别…"}
      {book && (
        <>
          <select value={sheet} onChange={(e) => S(+e.target.value)}>
            {book.sheets.map((x: string, i: number) => (
              <option key={i} value={i}>
                {x}
              </option>
            ))}
          </select>{" "}
          表头行{" "}
          <input
            type="number"
            style={{ width: 72 }}
            min="1"
            value={header}
            onChange={(e) => H(+e.target.value)}
          />
          <button onClick={() => read(file!, sheet, header)}>刷新预览</button>
          <p>
            {book.columns.filter(Boolean).join(" · ")}　{book.rows.length} 行
          </p>
        </>
      )}
    </details>
  );
}
export function Desk({ d, api, load, advanced, save, tip }: any) {
  const s = d.local,
    [page, P] = use("今日工作"),
    [stage, G] = use(2),
    [mode, U] = use(d.default_mode || "Copilot"),
    [tutorial, T] = use(false),
    [choice, C] = use(""),
    [id, I] = use(""),
    [text, X] = use(""),
    [name, N] = use(""),
    [q, Q] = use(""),
    [reply, R] = use(""),
    [doctor, D] = use<any>(),
    [result, Y] = use("直接采用"),
    [reason, H] = use(""),
    [target, J] = use(""),
    [busy, W] = use(false);
  useEffect(() => {
    G(2);
    C("");
    P("今日工作");
  }, [s.channel]);
  const all: any[] = Object.values(d.chats);
  const pending = (c: any) => !c.ack && (c.unread || c.follow);
  all.sort(
    (a, b) =>
      Number(!pending(a)) - Number(!pending(b)) ||
      a.priority.localeCompare(b.priority) ||
      a.due - b.due,
  );
  const c = d.chats[id],
    f = c?.profile,
    report = d.reports.find((x: any) => x.id === c?.report);
  useEffect(() => {
    R(c?.draft || "");
    H("");
    Y("直接采用");
  }, [id, c?.revision, c?.draft]);
  async function request(path: string, body: any = {}) {
    W(true);
    try {
      let a = await api(path, body);
      await load();
      return a;
    } catch (e: any) {
      tip(
        /[\u4e00-\u9fff]/.test(e.message)
          ? e.message
          : "连接中断，请刷新重试。发送状态不明时请先核对聊天记录。",
      );
    } finally {
      W(false);
    }
  }
  const call = (op: string, b: any = {}) => request("/v3/" + op, b);
  const act = async (op: string, b: any = {}) => {
    if (await call(op, { id, ...b })) tip("已保存");
  };
  const alpha = { d, api, call, request, tip, save };
  const now = Date.now() / 1000;
  const due = (v: any) =>
    v.due < now
      ? "已超时 " + Math.ceil((now - v.due) / 60) + " 分钟"
      : "还剩 " + Math.ceil((v.due - now) / 60) + " 分钟";
  const urgent = (x: any) => ["P0", "P1"].includes(x.priority);
  const open = (v: any) => {
    I(v.id);
    P("客户详情");
  };
  const today = all.filter((x) => date(x.created) === date(now));
  const tasks = all.filter(pending);
  const nav: any = [
    ["今日工作", House],
    ["粘贴客户消息", ClipboardPaste],
    ["客户档案", Users],
    ["公司资料", BookOpen],
    ["话术与反馈", MessagesSquare],
    ["使用帮助", GraduationCap],
    ["高级设置", Settings],
  ];
  const brand = (
    <div className="brand">
      <Box /> JHHY <span>智能销售助手</span>
    </div>
  );
  if (tutorial)
    return (
      <div className="v3">
        <Tutorial tip={tip} end={() => T(false)} />
      </div>
    );
  if (!s.channel || !d.guided || page === "工作方式")
    return (
      <div className="v3">
        <div className="intro">
          {brand}
          <div className="sheet">
            <b>首次设置　{!s.channel ? 1 : stage} / 3</b>
            <button className="right" onClick={() => T(true)}>
              查看操作示例
            </button>
            {!s.channel ? (
              <>
                <h1>你主要在哪个平台接待客户？</h1>
                <p>选择这台电脑使用的平台。两台电脑的客户资料分别保存。</p>
                <div className="pair">
                  {["whatsapp", "facebook"].map((k) => (
                    <button
                      key={k}
                      className={"platform " + (choice === k ? "on" : "")}
                      onClick={() => C(k)}
                    >
                      {k === "whatsapp" ? (
                        <Phone color="#05966b" />
                      ) : (
                        <MessagesSquare color="#2563eb" />
                      )}
                      {names[k]}
                    </button>
                  ))}
                </div>
                <div className="bar">
                  <button
                    onClick={() => request("/v2/choose", { channel: "demo" })}
                  >
                    先用模拟客户体验
                  </button>
                  <button
                    className="primary"
                    disabled={busy || !choice}
                    onClick={async () => {
                      if (await request("/v2/choose", { channel: choice }))
                        window.open(
                          choice === "whatsapp"
                            ? "https://web.whatsapp.com/"
                            : "https://www.facebook.com/messages/",
                          "_blank",
                          "noopener,noreferrer",
                        );
                    }}
                  >
                    确定平台并继续 <ArrowRight />
                  </button>
                </div>
              </>
            ) : stage === 2 ? (
              <>
                <h1>
                  {s.channel === "demo"
                    ? "先练习，不会发送真实消息"
                    : "连接 " + names[s.channel]}
                </h1>
                {s.channel !== "demo" ? (
                  <Links s={s} request={request} tip={tip} />
                ) : (
                  <p>
                    使用虚构询盘体验分析、跟进和复制回复。之后可在使用帮助中开始正式设置。
                  </p>
                )}
                <button className="primary" onClick={() => G(3)}>
                  继续，也可稍后连接 <ArrowRight />
                </button>
              </>
            ) : (
              <>
                <h1>希望助手怎样帮你？</h1>
                {[
                  ["Manual", "只分析客户", "看需求、背景和跟进建议"],
                  ["Copilot", "帮我写回复 · 推荐", "先看草稿，核对后自己发送"],
                  [
                    "Auto",
                    "自动回复简单问题",
                    "需要负责人授权和审核通过的场景",
                  ],
                ].map(([k, v, h]) => (
                  <button
                    key={k}
                    disabled={k === "Auto" && !s.auto}
                    className={"option " + (mode === k ? "on" : "")}
                    onClick={() => U(k)}
                  >
                    {v}
                    <small>{h}</small>
                  </button>
                ))}
                <button onClick={() => G(2)}>上一步</button>{" "}
                <button
                  className="primary"
                  onClick={async () => {
                    if (await call("preferences", { mode })) {
                      P("今日工作");
                      tip("准备完成，可以粘贴客户消息了");
                    }
                  }}
                >
                  开始使用 <ArrowRight />
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    );
  function card(a: any) {
    const wait = pending(a),
      red = urgent(a) && wait;
    return (
      <div className="lead" key={a.id}>
        <div className={"badge " + (red ? "hot" : "")}>
          {red ? <TriangleAlert /> : a.name.slice(0, 1)}
        </div>
        <div className="grow">
          <b>{a.name}</b>　
          <span className={red ? "red" : ""}>
            {labels[a.priority]} · {labels[a.grade]}
          </span>
          <p>
            {a.gloss || a.messages.at(-1)?.gloss || a.messages.at(-1)?.text}
          </p>
          <small>
            {date(a.last)}　
            {a.example
              ? "模拟练习"
              : a.source === "paste"
                ? "手动粘贴"
                : a.source === "mock"
                  ? "模拟客户"
                  : names[a.source]}
            　{a.blocked ? "需人工确认" : a.draft ? "回复已准备" : "查看需求"}　
            {a.reason}
          </small>
        </div>
        <span className={red ? "red" : ""}>{wait ? due(a) : "已处理"}</span>
        <button onClick={() => open(a)}>
          立即查看 <ChevronRight />
        </button>
      </div>
    );
  }
  return (
    <div className="v3">
      <div className="rail">
        {brand}
        {nav.map(([t, Icon]: any) => (
          <button
            className={t === page ? "sel" : ""}
            key={t}
            onClick={() => {
              P(t);
              J("");
              Q("");
            }}
          >
            <Icon />
            {t}
          </button>
        ))}
        <div className="foot">
          {s.channel === "demo" ? "模拟体验" : names[s.channel]} ·{" "}
          {s.send ? "已授权" : "辅助模式"}
          <p>电脑休眠时无法持续接收消息</p>
        </div>
      </div>
      <div className="work">
        <div className="bar">
          <h1>{page}</h1>
          <div>
            {busy && "正在处理… "}
            {s.auto && (
              <button onClick={() => act("pause")}>暂停全部自动回复</button>
            )}{" "}
            <button onClick={() => T(true)}>新手教学</button>{" "}
            <button
              className="primary"
              onClick={() => {
                P("粘贴客户消息");
                J("");
              }}
            >
              <ClipboardPaste />
              粘贴客户消息
            </button>
          </div>
        </div>
        {page === "今日工作" && (
          <>
            <div className="numbers">
              {[
                ["今日新客户", today.length],
                [
                  "必须立即回复",
                  tasks.filter((x) => x.priority === "P0").length,
                ],
                ["待跟进客户", tasks.length],
                ["已完成跟进", all.filter((x) => x.ack).length],
              ].map(([k, n]) => (
                <div key={k}>
                  <small>{k}</small>
                  <strong>{n}</strong>
                </div>
              ))}
            </div>
            <div className="sheet">
              <div className="bar">
                <h2>
                  <Clock3 /> 现在要跟进
                </h2>
                <button onClick={() => P("客户档案")}>
                  全部客户 <ChevronRight />
                </button>
              </div>
              {tasks.slice(0, 10).map(card)}
              {!tasks.length && (
                <div className="empty">
                  <MessagesSquare />
                  <h2>从一条客户消息开始</h2>
                  <p>
                    粘贴询盘，就能查看需求、紧急程度和建议回复。无需连接聊天账号。
                  </p>
                  <button className="primary" onClick={() => P("粘贴客户消息")}>
                    分析第一条询盘
                  </button>
                </div>
              )}
            </div>
            <div className="pair">
              <div className="sheet">
                <h3>高价值客户</h3>
                {all
                  .filter((x) => ["A", "S"].includes(x.grade))
                  .map((a) => (
                    <button key={a.id} onClick={() => open(a)}>
                      {a.name} · {labels[a.grade]}
                    </button>
                  ))}
                <p>资料不全的客户会继续保留，等你补充信息。</p>
              </div>
              <div className="sheet">
                <h3>需要人工确认</h3>
                {tasks
                  .filter((x) => x.blocked)
                  .map((a) => (
                    <button key={a.id} onClick={() => open(a)}>
                      {a.name}
                    </button>
                  ))}
                <p>涉及报价、付款和合同，请先核实再回复。</p>
              </div>
            </div>
          </>
        )}
        {page === "客户档案" && (
          <div className="sheet">
            <input
              placeholder="搜索姓名、国家、日期、标签或需求"
              value={q}
              onChange={(e) => Q(e.target.value)}
            />{" "}
            <button onClick={() => Q(date(now - 86400))}>昨天联系</button>{" "}
            <button onClick={() => Q("")}>全部</button>
            {all
              .filter((a) =>
                (a.name + date(a.last) + a.tags + pretty(a.profile))
                  .toLowerCase()
                  .includes(q.toLowerCase()),
              )
              .map(card)}
          </div>
        )}
        {page === "粘贴客户消息" && (
          <div className="sheet">
            <h2>
              {target
                ? "继续和 " + d.chats[target]?.name + " 沟通"
                : "客户发来了什么？"}
            </h2>
            <p>只粘贴客户说的话，可以有多条。内容保存在本机，不会对外发送。</p>
            {!target && (
              <input
                placeholder="客户称呼（可选）"
                value={name}
                onChange={(e) => N(e.target.value)}
              />
            )}
            <textarea
              rows={7}
              value={text}
              placeholder="在这里粘贴客户消息…"
              onChange={(e) => X(e.target.value)}
            />
            <FileRead api={api} tip={tip} fill={X} />
            <p>
              请核对识别结果。图片仅识别文字，图纸由工程师复核。
              {d.provider === "mock" &&
                "当前使用本地摘要，完整翻译需负责人连接翻译服务。"}
            </p>
            <button
              disabled={!text.trim() || busy}
              className="primary"
              onClick={async () => {
                let r = await call("paste", {
                  text,
                  name,
                  id: target,
                  example: text === example,
                });
                if (r) {
                  open(r);
                  X("");
                  N("");
                  J("");
                }
              }}
            >
              分析客户消息 <ArrowRight />
            </button>{" "}
            <button onClick={() => X(example)}>填入模拟示例</button>
          </div>
        )}
        {page === "客户详情" && c && (
          <>
            <div className="sheet">
              <div className="bar">
                <h2>
                  {c.name} · {f.country || "国家待确认"}
                </h2>
                {c.human && (
                  <button
                    onClick={() =>
                      confirm("恢复辅助草稿？此操作不自动发送。") &&
                      request("/action", {
                        op: "edit",
                        id,
                        patch: { human: false, mode: "Copilot" },
                      })
                    }
                  >
                    恢复辅助
                  </button>
                )}
                <button onClick={() => act("take")}>
                  {c.human ? "已人工接管" : "我来接管"}
                </button>
              </div>
              <div className="tags">
                {[c.priority, c.grade, c.risk, c.stage].map((k) => (
                  <b
                    key={k}
                    className={k === c.priority && urgent(c) ? "red" : ""}
                  >
                    {labels[k]}
                  </b>
                ))}
              </div>
              <p>
                {pending(c) ? due(c) : "已跟进"}　{c.reason}　
                {c.example
                  ? "模拟练习"
                  : c.source === "paste"
                    ? "粘贴内容 · 不会自动发送"
                    : c.source === "mock"
                      ? "模拟客户"
                      : ""}
              </p>
              <details>
                <summary>查看评级依据</summary>
                {c.grade} · 已知 {c.score} 至 {c.upper} 分，信息覆盖{" "}
                {c.coverage}%　{c.priority} · {c.minutes} 分钟内联系　{c.risk} ·{" "}
                {labels[c.risk]}　{c.stage} · {labels[c.stage]}
                <p>
                  依据客户提供的数量、用途、产品匹配、采购计划和决策信息。资料不全时保留未知分值。
                </p>
                {Object.entries(c.detail).map(([k, v]: any) => (
                  <span key={k}>
                    {(
                      {
                        quantity: "数量",
                        purchase_intent: "采购意向",
                        application: "用途",
                        product_interest: "产品匹配",
                        repeat: "长期潜力",
                        decision_role: "决策能力",
                        purchase_timeline: "时间",
                      } as any
                    )[k] || k}{" "}
                    · {v == null ? "未知" : v + " 分"}　
                  </span>
                ))}
                <p>
                  变化记录　
                  {c.history
                    .filter((h: any) => h.grade)
                    .map(
                      (h: any) => labels[h.grade] + " / " + labels[h.priority],
                    )
                    .join(" → ")}
                </p>
              </details>
            </div>
            <div className="pair">
              <div>
                <div className="sheet">
                  <h2>客户想要什么</h2>
                  <p>{c.gloss || c.messages.at(-1)?.gloss}</p>
                  {Object.entries(c.specs || {}).map(([k, v]: any) => (
                    <span key={k}>
                      {k} · {v}　
                    </span>
                  ))}
                  {c.messages.slice(-8).map((m: any) => (
                    <div key={m.mid} className="bubble">
                      <small>
                        {m.out ? "我方" : "客户"}　{date(m.time)}
                      </small>
                      <br />
                      {m.text}
                      {!m.out && (
                        <p>{m.translation || "中文摘要 · " + m.gloss}</p>
                      )}
                      {!m.out && d.provider !== "mock" && (
                        <button
                          onClick={() =>
                            confirm(
                              "把此条消息交给已配置的翻译服务？可能产生费用。",
                            ) && request("/translate", { id, mid: m.mid })
                          }
                        >
                          翻译这条消息
                        </button>
                      )}
                    </div>
                  ))}
                  {c.source === "paste" && (
                    <button
                      onClick={() => {
                        J(id);
                        X("");
                        P("粘贴客户消息");
                      }}
                    >
                      补充客户消息
                    </button>
                  )}{" "}
                  <button onClick={() => advanced(1, id)}>完整聊天记录</button>
                </div>
                <div className="sheet">
                  <h3>客户背景</h3>
                  <p>
                    {c.research_status || "仅依据客户自述"} · {labels[c.risk]}
                  </p>
                  {f.company_name || "企业名称待提供"}　{f.company_website}
                  <p>
                    {report?.status || "尚未联网核实，先确认公司名称及官网。"}
                  </p>
                  <details>
                    <summary>查看详细背调</summary>
                    <p>{report?.summary}</p>
                    {report?.sources.map((u: string, i: number) => (
                      <p key={i}>{u}</p>
                    ))}
                    {report?.progress && <p>任务进度　{report.progress}</p>}
                    {report?.advice && <p>{report.advice}</p>}
                    {report && (
                      <button onClick={() => save("企业报告", report)}>
                        导出报告
                      </button>
                    )}
                    <button
                      onClick={() =>
                        confirm(
                          "将企业名称和已审核网址用于联网调查，可能产生费用。继续？",
                        ) && act("again")
                      }
                    >
                      重新背调
                    </button>
                    <button
                      onClick={() =>
                        confirm("已核实企业身份，并授权深度背调费用？") &&
                        act("again", { deep: true })
                      }
                    >
                      深度调查
                    </button>
                  </details>
                  <details>
                    <summary>备注与客户标签</summary>
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        act(
                          "notes",
                          Object.fromEntries(new FormData(e.currentTarget)),
                        );
                      }}
                    >
                      <input
                        name="tags"
                        placeholder="标签"
                        defaultValue={c.tags}
                      />
                      <textarea name="notes" defaultValue={c.notes} />
                      <button>保存备注</button>
                    </form>
                  </details>
                </div>
              </div>
              <div>
                <div className="sheet suggest">
                  <h3>建议下一步</h3>
                  {c.next || "核对需求再回复"}
                  {c.blocked && (
                    <p className="red">请人工确认，助手不会自动发送。</p>
                  )}
                </div>
                <div className="sheet">
                  <h2>建议回复</h2>
                  {c.gap && (
                    <p className="red">
                      缺少可靠的{c.topic}资料，请先向负责人核实。
                    </p>
                  )}
                  {c.stop ? (
                    <p>客户已要求停止联系。</p>
                  ) : (
                    <>
                      <textarea
                        aria-label="编辑回复"
                        placeholder="在这里写回复"
                        value={reply}
                        onChange={(e) => {
                          R(e.target.value);
                          Y("修改后采用");
                        }}
                      />
                      <p>
                        {reply === c.draft ? c.zh : "已编辑，请核对最终内容。"}
                      </p>
                      <small>{c.basis && "资料来源 · " + c.basis}</small>
                      <div>
                        <button
                          disabled={!reply}
                          className="primary"
                          onClick={() =>
                            navigator.clipboard
                              .writeText(reply)
                              .then(() => tip("已复制，请回聊天页核对后发送"))
                          }
                        >
                          <Copy />
                          复制回复
                        </button>{" "}
                        <button
                          onClick={() =>
                            document
                              .querySelector<HTMLTextAreaElement>(
                                '[aria-label="编辑回复"]',
                              )
                              ?.focus()
                          }
                        >
                          编辑回复
                        </button>{" "}
                        {d.provider === "mock" && !c.blocked && c.draft && (
                          <button
                            onClick={async () => {
                              const r = await call("alternative", {
                                id,
                                revision: c.revision,
                              });
                              if (r) {
                                R(r.draft);
                                Y("修改后采用");
                              }
                            }}
                          >
                            换一个回复
                          </button>
                        )}
                        {d.provider !== "mock" && !c.blocked && (
                          <button
                            onClick={() =>
                              confirm(
                                "向配置的模型提供近期询盘和公开资料，可能产生费用。继续？",
                              ) &&
                              request("/compose", {
                                id,
                                revision: c.revision,
                                context: true,
                              })
                            }
                          >
                            换一个回复
                          </button>
                        )}
                        {s.send && s.verified && c.source === s.channel && (
                          <button
                            onClick={async () => {
                              if (
                                confirm(
                                  "确认真实发送给 " + c.name + "？\n" + reply,
                                )
                              ) {
                                let a = await request("/v2/send", {
                                  id,
                                  text: reply,
                                  revision: c.revision,
                                  confirm: s.channel,
                                });
                                tip(
                                  a?.status === "accepted"
                                    ? "已受理，请等候送达回执"
                                    : "发送未确认，请先核对官方收件箱，切勿重发",
                                );
                              }
                            }}
                          >
                            确认发送
                          </button>
                        )}
                      </div>
                      <details>
                        <summary>确认采用或反馈问题</summary>
                        <p>仅复制不会记录为采用。请在实际处理后确认。</p>
                        <select
                          value={result}
                          onChange={(e) => Y(e.target.value)}
                        >
                          {[
                            "直接采用",
                            "修改后采用",
                            "完全重写",
                            "没有采用",
                            "转交人工",
                            "无需回复",
                          ].map((x) => (
                            <option key={x}>{x}</option>
                          ))}
                        </select>
                        <input
                          placeholder="修改原因或发现的问题"
                          value={reason}
                          onChange={(e) => H(e.target.value)}
                        />
                        {[false, true].map((v) => (
                          <button
                            key={String(v)}
                            onClick={() =>
                              confirm("确认实际处理结果？每轮只计一次。") &&
                              act("feedback", {
                                revision: c.revision,
                                result,
                                reason,
                                final: reply,
                                suggest: v,
                              })
                            }
                          >
                            {v ? "保存为标准话术 · 待审核" : "确认反馈"}
                          </button>
                        ))}
                      </details>
                    </>
                  )}
                </div>
                <div className="sheet">
                  <button onClick={() => act("later")}>十分钟后提醒</button>{" "}
                  <button onClick={() => act("ack")}>已跟进</button>{" "}
                  <button onClick={() => P("今日工作")}>返回今日工作</button>
                </div>
              </div>
            </div>
          </>
        )}
        {["公司资料", "话术与反馈"].includes(page) && (
          <Library key={page} {...alpha} templates={page === "话术与反馈"} />
        )}
        {page === "使用帮助" && (
          <>
            <Links s={s} request={request} tip={tip} />
            <div className="sheet">
              <button onClick={() => P("工作方式")}>修改工作方式</button>{" "}
              <button onClick={() => T(true)}>重新查看使用教程</button>{" "}
              <button onClick={() => P("系统自检")}>一键检查故障</button>{" "}
              {s.channel === "demo" && (
                <button
                  onClick={() =>
                    confirm("将模拟会话归档并返回平台选择？") &&
                    call("leaveDemo")
                  }
                >
                  开始正式设置
                </button>
              )}
            </div>
          </>
        )}
        {page === "高级设置" && (
          <div className="sheet">
            <h2>负责人设置</h2>
            <p>修改连接或业务规则会影响这台电脑。请确认你有权限操作。</p>
            <button onClick={() => P("系统自检")}>
              <Activity />
              系统自检
            </button>{" "}
            <button
              onClick={() =>
                confirm("进入渠道、模型和背调设置？") && advanced(6)
              }
            >
              连接服务
            </button>{" "}
            <button onClick={() => confirm("进入管理工作台？") && advanced(5)}>
              通知、预算与规则
            </button>{" "}
            <button onClick={() => advanced(4)}>官网资料与历史版本</button>
            <h3>真实模型测试</h3>
            <p>
              先在连接服务中保存配置。测试使用固定虚构询盘，不会发送客户消息。
            </p>
            <button onClick={async () => D(await call("models"))}>
              可用模型列表
            </button>{" "}
            <button
              onClick={async () =>
                confirm(
                  "调用一次已配置的模型测试提取、回复及翻译。确认授权本次费用？",
                ) && D(await call("probe"))
              }
            >
              测试真实模型
            </button>
            <details>
              <summary>导入脱敏历史询盘 · 离线回放</summary>
              <p>
                请选择最多 20 条的 JSON 数组，字段为
                text（客户原文）、reply（历史回复）。只在本机比较，不发送、不计入审核样本。
              </p>
              <input
                type="file"
                accept=".json"
                onChange={async (e) => {
                  try {
                    D(
                      await call("replay", {
                        items: JSON.parse(await e.target.files![0].text()),
                      }),
                    );
                  } catch {
                    tip("请检查脱敏文件格式");
                  }
                }}
              />
            </details>
            {doctor && <pre>{pretty(doctor)}</pre>}
          </div>
        )}
        {page === "系统自检" && (
          <div className="sheet">
            <button
              className="primary"
              onClick={async () => {
                let r = await call("diagnose");
                if (r)
                  D({
                    ...r,
                    桌面提醒: window.Notification?.permission || "不可用",
                    网络: navigator.onLine
                      ? "设备联网，服务需单独测试"
                      : "离线",
                  });
              }}
            >
              一键检测
            </button>{" "}
            {doctor?.版本 && (
              <>
                <button
                  onClick={() =>
                    navigator.clipboard
                      .writeText(pretty(doctor))
                      .then(() => tip("已复制脱敏诊断"))
                  }
                >
                  复制故障信息
                </button>{" "}
                <button onClick={() => save("诊断", doctor)}>导出诊断</button>
                {Object.entries(doctor).map(([k, v]: any) => (
                  <div className="lead" key={k}>
                    <b className="grow">{k}</b>
                    <span
                      style={{
                        color: /failed|离线/.test(v)
                          ? "#c43232"
                          : /connected|正常|granted/.test(v)
                            ? "#07825e"
                            : /demo/.test(v)
                              ? "#2563eb"
                              : /未|unconfigured/.test(v)
                                ? "#996400"
                                : "#667",
                      }}
                    >
                      {(
                        {
                          connected: "连接通过",
                          failed: "连接失败，请检查授权和网络",
                          demo: "仅模拟",
                          unconfigured: "尚未配置",
                          default: "未允许",
                          denied: "已拒绝",
                          granted: "已允许",
                        } as any
                      )[v] || (/最近/.test(k) && v ? date(v) : (v ?? "未收到"))}
                    </span>
                  </div>
                ))}
              </>
            )}
            <p>
              未连接聊天服务时无法自动收信。请检查插件并打开客户聊天，也可以继续粘贴消息。联网翻译和背调请联系负责人到高级设置中连接。
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
function Library({ d, api, call, request, tip, save, templates }: any) {
  const { fields, topics, week, coverage, scores } = d.center;
  const [q, Q] = use(""),
    [category, C] = use(""),
    [item, K] = use<any>(),
    [pack, B] = use<any>(),
    [select, S] = use<number[]>([]),
    [query, Z] = use(""),
    [test, Y] = use<any>();
  const all = d.kb.filter(
    (x: any, i: number) =>
      d.kb.findIndex((a: any) => a.source === x.source) === i,
  );
  const rows = all.filter(
    (x: any) =>
      x.category &&
      x.status !== "删除" &&
      (!templates || x.category === "标准话术") &&
      (!category || x.category === category) &&
      (x.title + x.content + x.product).toLowerCase().includes(q.toLowerCase()),
  );
  const patch = (k: string, v: any) => K({ ...item, [k]: v });
  const blank = {
    title: "",
    product: "",
    category: templates ? "标准话术" : "产品资料",
    content: "",
    topic: "普通咨询",
    scope: "销售",
    fields: {},
    language: "en",
  };
  async function review(x: any, action: string, restore?: number) {
    if (
      !confirm(
        action + " · " + x.title + "？请核对差异、来源、有效期和公开权限。",
      )
    )
      return;
    if (
      await call("reviewitem", {
        source: x.source,
        version: x.version,
        action,
        restore,
        confirm: true,
      })
    )
      tip("已更新资料状态");
  }
  if (item)
    return (
      <div className="sheet">
        <h2>
          {item.version ? "编辑第 " + item.version + " 版" : "添加公司资料"}
        </h2>
        <div className="pair">
          {[
            ["title", "资料名称"],
            ["product", "适用产品（请与客户用词一致）"],
            ["origin", "信息来源"],
            ["author", "添加人"],
          ].map(([k, t]) => (
            <div key={k}>
              {t}
              <input
                disabled={k === "title" && !!item.version}
                value={item[k] || ""}
                onChange={(e) => patch(k, e.target.value)}
              />
            </div>
          ))}
        </div>
        <p>
          资料分类　
          <select
            disabled={!!item.version}
            value={item.category}
            onChange={(e) => patch("category", e.target.value)}
          >
            {Object.keys(fields).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          　使用范围{" "}
          <select
            value={item.scope}
            onChange={(e) => patch("scope", e.target.value)}
          >
            {["销售", "内部", "公开"].map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          　有效期{" "}
          <input
            type="date"
            value={
              item.expires
                ? new Date(item.expires * 1000).toISOString().slice(0, 10)
                : ""
            }
            onChange={(e) =>
              patch("expires", Date.parse(e.target.value) / 1000 || null)
            }
          />
        </p>
        <FileRead
          api={api}
          tip={tip}
          fill={(t: string) => patch("content", t)}
        />
        <textarea
          aria-label="资料正文"
          placeholder="粘贴资料或输入可供客户阅读的原文…"
          value={item.content}
          onChange={(e) => patch("content", e.target.value)}
        />
        <button
          onClick={async () => {
            const a = await call("parse", { text: item.content });
            if (a) {
              K({
                ...item,
                product: item.product || a.产品名称 || "",
                fields: { ...item.fields, ...a },
              });
              tip("请核对下方提取结果");
            }
          }}
        >
          提取字段并预览
        </button>
        <div className="pair">
          {fields[item.category]
            .split(" ")
            .filter(
              (k: string) => !["场景", "外语", "中文", "风格"].includes(k),
            )
            .map((k: string) => (
              <label key={k}>
                {k}
                <input
                  value={item.fields?.[k] || ""}
                  onChange={(e) =>
                    patch("fields", { ...item.fields, [k]: e.target.value })
                  }
                />
              </label>
            ))}
        </div>
        <h3>用于回复建议</h3>
        <p>
          审核通过的公开原文才可作为回复依据。价格、材料和内部规则始终内部保存。
        </p>
        <select
          value={item.topic}
          onChange={(e) => patch("topic", e.target.value)}
        >
          {topics.map((t: string) => (
            <option key={t}>{t}</option>
          ))}
        </select>{" "}
        <select
          value={item.language}
          onChange={(e) => patch("language", e.target.value)}
        >
          {Object.entries({
            en: "英语",
            zh: "中文",
            ar: "阿拉伯语",
            fr: "法语",
            es: "西班牙语",
            ru: "俄语",
            pt: "葡萄牙语",
          }).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>{" "}
        <select
          value={item.style}
          onChange={(e) => patch("style", e.target.value)}
        >
          {["即时聊天", "专业外贸", "正式商务", "友好回访"].map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
        <textarea
          placeholder="中文对照"
          value={item.zh || ""}
          onChange={(e) => patch("zh", e.target.value)}
        />
        {item.version && (
          <p>
            旧版正文　{all.find((x: any) => x.source === item.source)?.content}
          </p>
        )}
        <button
          className="primary"
          onClick={async () => {
            if (
              item.version &&
              !confirm("旧版本将保留，新版本需再次审核。继续？")
            )
              return;
            const r = await call("saveitem", item);
            if (r) {
              K(null);
              tip("已保存 · " + r.status);
            }
          }}
        >
          确认保存
        </button>{" "}
        <button onClick={() => K(null)}>暂不保存</button>
      </div>
    );
  return (
    <>
      <div className="sheet">
        <button className="primary" onClick={() => K(blank)}>
          ＋ {templates ? "添加标准话术" : "添加公司资料"}
        </button>{" "}
        <button onClick={() => K({ ...blank, category: "常见问题" })}>
          添加标准问答
        </button>{" "}
        <button
          onClick={async () => {
            if (await request("/refresh"))
              tip("官网更新已启动，请稍后到官网资料核对");
          }}
        >
          从官网更新
        </button>
        <details>
          <summary>导入和导出公司资料包</summary>
          <p>
            只选择审核过的公开资料。请检查正文是否含个人信息。导入时需重新审核，已有同名条目保留，更新请手动编辑。也可导入
            Chatwoot 共享快捷回复数组。
          </p>
          <button
            onClick={async () => {
              B(await call("package"));
              S([]);
            }}
          >
            预览可导出内容
          </button>
          <input
            type="file"
            accept=".json"
            onChange={async (e) => {
              try {
                let a = JSON.parse(await e.target.files![0].text());
                if (Array.isArray(a)) a = await call("canned", { rows: a });
                else if (a.format !== "jhhy-share-3") throw Error();
                if (
                  !Array.isArray(a.items) ||
                  a.items.some(
                    (x: any) =>
                      typeof x.title !== "string" ||
                      typeof x.content !== "string" ||
                      !Object.hasOwn(fields, x.category),
                  )
                )
                  throw Error();
                B({ ...a, incoming: true });
                S([]);
              } catch {
                tip("请选择有效的公司资料包");
              }
            }}
          />
          {pack && (
            <>
              <p>共 {pack.items.length} 条，请勾选需要的内容。</p>
              {pack.items.map((x: any, i: number) => {
                const same =
                  pack.incoming &&
                  all.find(
                    (v: any) =>
                      v.title === x.title && v.category === x.category,
                  );
                return (
                  <details key={i}>
                    <summary>
                      <input
                        type="checkbox"
                        disabled={!!same}
                        checked={select.includes(i)}
                        onChange={(e) =>
                          S(
                            e.target.checked
                              ? [...select, i]
                              : select.filter((j) => j !== i),
                          )
                        }
                      />
                      {x.title}{" "}
                      {same
                        ? x.content === same.content
                          ? "重复"
                          : "存在冲突，保留原版"
                        : ""}
                    </summary>
                    <pre>{pretty(x)}</pre>
                  </details>
                );
              })}
              <button
                disabled={!select.length}
                onClick={async () => {
                  let items = select.map((i) => pack.items[i]);
                  if (pack.incoming) {
                    if (await call("importpack", { items })) {
                      tip("已导入，请审核");
                      B(null);
                    }
                  } else if (confirm("确认所选资料可以公开，不含客户隐私？"))
                    save("JHHY公司资料包", { ...pack, items });
                }}
              >
                {pack.incoming ? "导入公司资料包" : "导出所选资料"}
              </button>
            </>
          )}
        </details>
        <details>
          <summary>资料完整度和本周缺口</summary>
          <p>按已审核且在有效期内的字段计算。同一类别跨产品统计。</p>
          {Object.entries(coverage).map(([k, v]: any) => (
            <p key={k}>
              <b>
                {k}　{v.percent}%
              </b>
              　缺少 {v.missing.join("、") || "无"}
            </p>
          ))}
          <h3>近七天常见问题</h3>
          {Object.entries(week)
            .sort((a: any, b: any) => b[1][0] - a[1][0])
            .slice(0, 10)
            .map(([k, v]: any) => (
              <p key={k}>
                {k} · 询问 {v[0]} 次，缺资料 {v[1]} 次　
                <button onClick={() => K({ ...blank, topic: k })}>
                  补充资料
                </button>
              </p>
            ))}
          <h3>30 天内到期或已过期</h3>
          {all
            .filter(
              (x: any) => x.expires && x.expires < Date.now() / 1000 + 2592000,
            )
            .map((x: any) => (
              <p key={x.source}>
                {x.title || x.product} · {date(x.expires)}
              </p>
            ))}
        </details>
        <details>
          <summary>测试知识库</summary>
          <input
            placeholder="输入客户的问题"
            value={query}
            onChange={(e) => Z(e.target.value)}
          />
          <button
            onClick={async () => Y(await call("testquestion", { text: query }))}
          >
            试着回答
          </button>
          {test && (
            <>
              <p>{test.draft}</p>
              <p>{test.zh}</p>
              <p>
                {test.basis || "未采用固定答案"}　
                {test.gap ? "缺少已核实资料" : test.next}
              </p>
              <pre>{pretty(test.materials)}</pre>
            </>
          )}
        </details>
      </div>
      {templates && (
        <div className="sheet">
          <h2>采用反馈与影子测试</h2>
          <p>
            仅比较建议和确认稿，不发送。按同一版话术统计每轮一次的人工审核结果。
          </p>
          {d.feedback.map((r: any) => (
            <details key={r.id}>
              <summary>
                {r.topic} · {r.result} · {r.review || "等待审核"}{" "}
                {r.simulation && "模拟"}
              </summary>
              <p>原稿　{r.original}</p>
              <p>确认稿　{r.final}</p>
              <p>原因　{r.reason}</p>
              {["通过", "需修改", "严重错误"].map((k) => (
                <button
                  key={k}
                  onClick={() =>
                    confirm("确认评价为" + k + "？") &&
                    call("verifyreply", { id: r.id, review: k })
                  }
                >
                  {k}
                </button>
              ))}
            </details>
          ))}
        </div>
      )}
      <div className="sheet">
        <input
          placeholder="搜索名称、产品、正文"
          value={q}
          onChange={(e) => Q(e.target.value)}
        />{" "}
        <select value={category} onChange={(e) => C(e.target.value)}>
          <option value="">全部分类</option>
          {Object.keys(fields).map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
        {!rows.length && <p>暂无匹配的人工资料。</p>}
        {!templates && (
          <details>
            <summary>
              官网资料 · {all.filter((x: any) => x.crawl).length} 条
            </summary>
            <p>官网内容只供参考，需核对后再公开。可以摘录为公司资料。</p>
            {all
              .filter(
                (x: any) =>
                  x.crawl &&
                  (x.product + x.content)
                    .toLowerCase()
                    .includes(q.toLowerCase()),
              )
              .map((x: any) => (
                <details key={x.source}>
                  <summary>
                    {x.product} · {x.status}
                  </summary>
                  <p>{x.source}</p>
                  <div className="bubble">{x.content}</div>
                  <button
                    onClick={() =>
                      K({
                        ...blank,
                        title: x.product,
                        product: x.product,
                        content: x.content,
                        origin: x.source,
                      })
                    }
                  >
                    摘录并编辑
                  </button>
                </details>
              ))}
          </details>
        )}
        {rows.map((x: any) => {
          let a = scores[x.source];
          return (
            <details key={x.source}>
              <summary>
                {x.title}　{x.category} · {x.status} · {x.scope} · 第{" "}
                {x.version} 版 {x.conflict && "⚠ 存在差异"}
              </summary>
              <p>
                {x.origin} · {x.author} · {date(x.updated)} ·{" "}
                {x.expires ? date(x.expires) : "无固定期限"}
              </p>
              <div className="bubble">{x.content}</div>
              <p>{x.zh}</p>
              {Object.entries(x.fields).map(([k, v]: any) => (
                <span key={k}>
                  {k} · {String(v)}　
                </span>
              ))}
              {x.diff && <pre>{x.diff}</pre>}
              <div>
                <button onClick={() => K(x)}>编辑</button>
                {["已审核", "暂停", "已过期", "删除"].map((k) => (
                  <button key={k} onClick={() => review(x, k)}>
                    {k === "已审核" ? "审核通过" : k}
                  </button>
                ))}
              </div>
              {a && (
                <div>
                  <h3>自动回复成熟度</h3>
                  <p>
                    审核 {a.samples} 次 · 最近通过率{" "}
                    {a.rate === null ? "暂无" : a.rate + "%"} · 严重错误{" "}
                    {a.errors} 次 · 直接采用 {a.adopted} 次 · 修改 {a.edited} 次
                  </p>
                  <p>
                    只开放已审核首次欢迎。最近 30 条至少 95%
                    通过且无严重错误，还需平台授权和会话许可。
                  </p>
                  <button
                    disabled={
                      !a.eligible ||
                      a.enabled ||
                      !d.local.verified ||
                      !d.local.send
                    }
                    onClick={() =>
                      confirm(
                        "负责人确认允许该版本在已授权的自动会话中发送？",
                      ) &&
                      call("approveauto", {
                        source: x.source,
                        version: x.version,
                        confirm: true,
                      })
                    }
                  >
                    {a.enabled
                      ? "已批准"
                      : a.eligible
                        ? "建议负责人开启"
                        : "继续人工审核"}
                  </button>
                </div>
              )}
              {d.kb
                .filter(
                  (v: any) => v.source === x.source && v.version < x.version,
                )
                .map((v: any) => (
                  <p key={v.version}>
                    第 {v.version} 版　{v.content}{" "}
                    <button onClick={() => review(x, "恢复", v.version)}>
                      恢复此版
                    </button>
                  </p>
                ))}
            </details>
          );
        })}
      </div>
    </>
  );
}
