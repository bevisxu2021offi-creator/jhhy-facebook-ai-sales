import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  PanelsTopLeft,
  MessagesSquare,
  Building2,
  Users,
  BookOpen,
  Settings,
  Plus,
  Search,
  Send,
  Hand,
  Copy,
  Clock3,
  Sparkles,
  Bell,
  Box,
  ChevronRight,
  Download,
  RefreshCw,
} from "lucide-react";
import "./style.css";
let key = "",
  asked = false;
async function api(path = "/state", data?: any) {
  let r = await fetch("/api" + path, {
    headers: {
      "x-local": "1",
      "x-key": key,
      ...(data instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
    },
    method: data ? "POST" : "GET",
    body: data instanceof FormData ? data : JSON.stringify(data),
  });
  if (r.status === 401) {
    if (!asked) {
      asked = true;
      key = prompt("访问密钥，取消后可刷新重试") || "";
      asked = !key;
    }
    throw Error("等待登录");
  }
  let x = await r.json();
  if (!r.ok) throw Error(x.detail);
  return x;
}
const pages = [
    "工作概览",
    "智能聊天",
    "企业背调",
    "客户管理",
    "产品知识库",
    "系统设置",
  ],
  icons = [PanelsTopLeft, MessagesSquare, Building2, Users, BookOpen, Settings];
const time = (s: number) =>
  new Date(s * 1000).toLocaleString("zh-CN", {
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
function save(name: string, v: any) {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(v, null, 2)]));
  a.download = name + ".json";
  a.click();
  URL.revokeObjectURL(a.href);
}
const labels: any = {
  customer_name: "客户",
  company_name: "公司",
  company_website: "官网",
  business_email: "邮箱",
  customer_type: "客户类型",
  country: "国家",
  product_interest: "采购产品",
  quantity: "采购数量",
  application: "用途",
  destination_port: "目的港",
  delivery_country: "目的国",
  purchase_timeline: "采购时间",
  customization: "配置",
  dimensions: "尺寸",
  budget: "预算",
  purchase_intent: "采购意向",
  repeat: "长期合作",
  decision_role: "决策角色",
  language: "语言",
  stage: "阶段",
  risk: "风险",
  priority: "优先级",
  grade: "等级",
  owner: "负责人",
  last: "最后联系",
  due: "跟进时间",
};
function Tag({ v }: { v: string }) {
  return <em className={v}>{v}</em>;
}
function Avatar({ c }: any) {
  return (
    <i
      style={{
        background: ["#dbeafe", "#ffebd4", "#d5f2e9", "#e8e2ff"][
          c.name.charCodeAt(0) % 4
        ],
      }}
    >
      {c.name
        .split(" ")
        .map((s: string) => s[0])
        .join("")
        .slice(0, 2)}
    </i>
  );
}
function App() {
  const [d, D] = useState<any>(),
    [page, P] = useState(1),
    [id, I] = useState("0"),
    [q, Q] = useState(""),
    [draft, T] = useState(""),
    [modal, M] = useState(""),
    [toast, N] = useState(""),
    [item, K] = useState<any>(),
    [filter, F] = useState(""),
    [field, H] = useState("country");
  const load = () => api().then(D);
  useEffect(() => {
    load().catch(() => {});
    let t = setInterval(() => load().catch(() => {}), 3000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    if (toast) {
      let t = setTimeout(() => N(""), 3200);
      return () => clearTimeout(t);
    }
  }, [toast]);
  let all: any[] = Object.values(d?.chats || {});
  all.sort(
    (a, b) =>
      Number(!a.unread) - Number(!b.unread) ||
      a.priority.localeCompare(b.priority) ||
      a.due - b.due,
  );
  let c = d?.chats[id] || all[0],
    f = c?.profile,
    rep = d?.reports.find((r: any) => r.id === c?.report);
  useEffect(() => {
    T(c?.draft || "");
    document.getElementById("bottom")?.scrollIntoView();
  }, [c?.id, c?.revision, c?.draft]);
  if (!d) return <h2>正在连接本地工作台…</h2>;
  async function act(op: string, args: any = {}) {
    try {
      let r = await api("/action", { id: c?.id, op, ...args });
      await load();
      M("");
      if (op === "in") {
        I(r.id);
        P(1);
        Q("");
      }
      N(op === "send" ? "已模拟发送，已进入人工接管" : "已保存");
    } catch (e) {
      N(String(e));
    }
  }
  const edit = (patch: any) => act("edit", { patch }),
    open = (a: any) => {
      I(a.id);
      P(1);
    };
  const now = Date.now() / 1000,
    left = (a: any) =>
      !a.unread
        ? "已处理"
        : (a.due < now ? "超时 " : "剩余 ") +
          Math.ceil(Math.abs(a.due - now) / 60) +
          " 分";
  let msgs = all.flatMap((x) => x.messages.filter((m: any) => m.out)),
    today = all.filter(
      (x) => x.created * 1000 >= new Date().setHours(0, 0, 0, 0),
    );
  let stats: any = {
    今日新增询盘: today.length,
    今日有效询盘: today.filter((x) => x.priority != "P4" && x.risk != "V5")
      .length,
    "S 级客户": all.filter((x) => x.grade === "S").length,
    "A 级客户": all.filter((x) => x.grade === "A").length,
    "P0 待处理": all.filter((x) => x.unread && x.priority === "P0").length,
    "P1 待处理": all.filter((x) => x.unread && x.priority === "P1").length,
    超时未处理: all.filter((x) => x.unread && x.due < now).length,
    平均响应时间: msgs.length
      ? Math.round(
          msgs.reduce((s, m) => s + (m.seconds || 0), 0) / msgs.length,
        ) + " 秒"
      : "—",
    模拟自动回复: msgs.filter((x) => x.auto).length,
    人工接管: all.filter((x) => x.human).length,
    背调完成: d.reports.filter(
      (r: any) => /完成|待核实/.test(r.status) && r.status != "暂未完成",
    ).length,
    "API 预留 / USD": d.costs.reduce((s: number, x: any) => s + x.usd, 0),
  };
  const events = d.events.slice(0, 50).map((x: any, i: number) => (
    <button
      key={i}
      className="line"
      onClick={() => {
        if (d.chats[x.id]) open(d.chats[x.id]);
        M("");
      }}
    >
      <small>{time(x.time)}</small> {d.chats[x.id]?.name}　{x.msg}
      <ChevronRight />
    </button>
  ));
  const list = all.filter(
    (x) =>
      JSON.stringify(x.profile).toLowerCase().includes(q.toLowerCase()) ||
      x.priority === q.toUpperCase(),
  );
  return (
    <>
      <aside>
        <h2>
          <Box /> JHHY <span>HOUSE</span>
        </h2>
        <small>Facebook 销售助手</small>
        {pages.map((v, i) => {
          let Icon = icons[i];
          return (
            <button
              className={page === i ? "selected" : ""}
              key={i}
              onClick={() => {
                P(i);
                Q("");
              }}
            >
              <Icon />
              {v}
            </button>
          );
        })}
        <footer>
          <i>J</i>
          {d.admin ? "本地管理员" : "销售人员"}
        </footer>
      </aside>
      <main>
        <header>
          <h2>{pages[page]}</h2>
          <em>●　模拟模式 · 无真实发送</em>
          <b style={{ flex: 1 }} />
          <button onClick={() => M("提醒")}>
            <Bell /> {d.events.length}
          </button>
          <button className="primary" onClick={() => M("新建模拟询盘")}>
            <Plus />
            模拟询盘
          </button>
        </header>
        {page === 1 ? (
          <div className="chat">
            <section>
              <div className="pad">
                <h3>
                  全部会话　<small>{all.length}</small>
                </h3>
                <label>
                  <Search />
                  <input
                    placeholder="搜索客户或优先级"
                    value={q}
                    onChange={(e) => Q(e.target.value)}
                  />
                </label>
              </div>
              {list.map((a) => (
                <button
                  key={a.id}
                  className={"contact " + (a.id === c.id ? "active" : "")}
                  onClick={() => open(a)}
                >
                  <Avatar c={a} />
                  <div>
                    <strong>{a.name}</strong>
                    <small style={{ float: "right" }}>
                      {time(a.last).split(" ").pop()}
                    </small>
                    <p>
                      {a.profile.country || "地区待确认"} ·{" "}
                      {a.messages.at(-1).text}
                    </p>
                    <Tag v={a.priority} /> <Tag v={a.grade} />{" "}
                    <small>{left(a)}</small>
                    {!!a.unread && <u>{a.unread}</u>}
                  </div>
                </button>
              ))}
            </section>
            {c ? (
              <>
                <article>
                  <header>
                    <Avatar c={c} />
                    <div>
                      <strong>{c.name}</strong>
                      <br />
                      <small>
                        {c.source === "mock"
                          ? "模拟 Messenger"
                          : "Chatwoot 只读"}{" "}
                        · {f.language.toUpperCase()}
                      </small>
                    </div>
                    <button
                      style={{ marginLeft: "auto" }}
                      onClick={() => edit({ human: !c.human })}
                    >
                      <Hand />
                      {c.human ? "解除接管" : "人工接管"}
                    </button>
                  </header>
                  <div className="thread">
                    {c.messages.map((m: any) => (
                      <div key={m.mid} className={m.out ? "out" : ""}>
                        <small>
                          {m.out ? "我 · 模拟" : c.name}　{time(m.time)}
                        </small>
                        <div className="bubble" dir="auto">
                          {m.text}
                        </div>
                        {!m.out && (
                          <small>
                            {m.translation
                              ? "中文译文 · " + m.translation
                              : "中文摘要 · " + (m.gloss || "待提取")}
                            {d.provider !== "mock" && d.admin && (
                              <button
                                onClick={async () => {
                                  if (
                                    confirm(
                                      "将本条消息交由 " +
                                        d.provider +
                                        " 翻译？",
                                    )
                                  )
                                    try {
                                      await api("/translate", {
                                        id: c.id,
                                        mid: m.mid,
                                      });
                                      load();
                                    } catch (e) {
                                      N(String(e));
                                    }
                                }}
                              >
                                翻译
                              </button>
                            )}
                          </small>
                        )}
                      </div>
                    ))}
                    <div id="bottom" />
                  </div>
                  <div className="compose">
                    <header>
                      <b>
                        <Sparkles /> 回复草稿
                      </b>
                      <select
                        value={c.mode}
                        onChange={(e) => edit({ mode: e.target.value })}
                      >
                        {["Manual", "Copilot", "Auto"].map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                      {d.admin &&
                        d.provider !== "mock" &&
                        c.mode === "Copilot" &&
                        !c.human &&
                        !c.blocked &&
                        c.unread > 0 && (
                          <button
                            onClick={async () => {
                              if (
                                !confirm(
                                  "仅向 " +
                                    d.provider +
                                    " 提交客户类型、语言、产品类别和候选问题编号，用于选择草稿。继续？",
                                )
                              )
                                return;
                              try {
                                await api("/compose", {
                                  id: c.id,
                                  revision: c.revision,
                                });
                                await load();
                                N("已生成待审核草稿");
                              } catch (e) {
                                N(String(e));
                              }
                            }}
                          >
                            模型建议
                          </button>
                        )}
                      <button
                        disabled={c.source !== "mock"}
                        onClick={() => M("追加客户消息")}
                      >
                        + 客户消息
                      </button>
                    </header>
                    <p>
                      {c.stop
                        ? "客户要求停止沟通"
                        : now - c.last >= d.window
                          ? "窗口已过期，请按平台规则处理"
                          : c.human
                            ? "已暂停 AI · 人工处理中"
                            : c.blocked
                              ? "需人工确认 · " + c.reason
                              : c.mode === "Manual"
                                ? "AI 已暂停"
                                : "请核对草稿后模拟发送"}
                    </p>
                    <textarea
                      dir="auto"
                      value={draft}
                      onChange={(e) => T(e.target.value)}
                      placeholder="输入回复…"
                    />
                    <small>
                      {draft === c.draft ? c.zh : "已编辑，请核对译文"}
                    </small>
                    <header>
                      <button onClick={() => edit({ mode: "Manual" })}>
                        暂停 AI
                      </button>
                      <button
                        onClick={() =>
                          navigator.clipboard
                            .writeText(draft)
                            .then(() => N("已复制"))
                        }
                      >
                        <Copy />
                        复制
                      </button>
                      <button
                        className="primary"
                        style={{ marginLeft: "auto" }}
                        disabled={
                          !draft ||
                          c.stop ||
                          !c.unread ||
                          now - c.last >= d.window ||
                          c.source != "mock"
                        }
                        onClick={() =>
                          act("send", { revision: c.revision, text: draft })
                        }
                      >
                        <Send />
                        模拟发送
                      </button>
                    </header>
                  </div>
                </article>
                <section className="profile">
                  <h3>客户洞察</h3>
                  <div className="score">
                    <Tag v={c.grade} />
                    <strong>
                      商业价值 · {c.grade === "U" ? "信息不足" : "暂估"}
                    </strong>
                    <h2>
                      {c.score} – {c.upper} <small>/ 100</small>
                    </h2>
                    <progress value={c.coverage} max={100} />
                    <small>证据覆盖率 {c.coverage}%</small>
                  </div>
                  {["priority", "risk", "stage", "grade"].map((k) => (
                    <div className="row" key={k}>
                      {labels[k]}
                      <button
                        onClick={() => {
                          let v = prompt("人工修订 " + labels[k], c[k]);
                          if (v) edit({ [k]: v });
                        }}
                      >
                        <Tag v={c[k]} /> ›
                      </button>
                    </div>
                  ))}
                  <p>
                    {c.reason} · {left(c)}
                  </p>
                  <details>
                    <summary>评分明细</summary>
                    {Object.keys(c.detail).map((k) => (
                      <div key={k} className="row">
                        {labels[k]}
                        <b>{c.detail[k] ?? "待核实"}</b>
                      </div>
                    ))}
                  </details>
                  <h3>采购需求</h3>
                  {Object.keys(labels)
                    .slice(1, 16)
                    .map((k) => (
                      <div className="row" key={k}>
                        {labels[k]}
                        <b>{String(f[k] || "") || "待确认"}</b>
                      </div>
                    ))}
                  <h3>背调与跟进</h3>
                  {rep && (
                    <small>
                      {rep.status} · {rep.confidence} · {rep.sources.join(" ")}
                    </small>
                  )}
                  <details>
                    <summary>快速核对</summary>
                    <pre>{JSON.stringify(c.quick, null, 2)}</pre>
                  </details>
                  <p>{rep?.summary || "企业资料不足或待复核"}</p>
                  <p>{c.zh}</p>
                  <small>
                    待收集 ·{" "}
                    {f.missing_information
                      .map((x: string) => labels[x])
                      .join("、")}
                  </small>
                  <p>知识来源 · {c.refs.join("、") || "无审核匹配，仅模板"}</p>
                  <details>
                    <summary>证据与评级历史</summary>
                    <pre>
                      {JSON.stringify([f.evidence, c.history], null, 2)}
                    </pre>
                  </details>
                </section>
              </>
            ) : (
              <h3>请新建模拟询盘</h3>
            )}
          </div>
        ) : (
          <div className="scroll">
            {page === 0 && (
              <>
                <div className="grid">
                  {Object.keys(stats).map((k) => (
                    <section key={k}>
                      {k}
                      <h1>{stats[k]}</h1>
                    </section>
                  ))}
                </div>
                <section>
                  <h3>最新提醒</h3>
                  {events}
                </section>
              </>
            )}
            {page === 2 && (
              <>
                <section>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      let v: any = Object.fromEntries(
                        new FormData(e.currentTarget),
                      );
                      act("research", {
                        ...v,
                        company: v.company.split("@").pop() || v.url,
                      });
                    }}
                  >
                    <input name="company" placeholder="企业名称或企业邮箱" />
                    <input name="url" placeholder="官网 https://…" />
                    <button className="primary">快速背调</button>
                    <button type="button" onClick={() => window.print()}>
                      打印 / PDF
                    </button>
                    <button
                      type="button"
                      onClick={() => locationWithKey("/reports.xlsx")}
                    >
                      导出 Excel
                    </button>
                  </form>
                </section>
                {d.reports.map((r: any) => (
                  <section key={r.id}>
                    <button
                      style={{ float: "right" }}
                      onClick={() =>
                        act("research", {
                          company: r.company,
                          url: r.url,
                          level: 2,
                        })
                      }
                    >
                      <RefreshCw />
                      详细背调
                    </button>
                    <h3>
                      {r.company}　<Tag v={r.status} />
                    </h3>
                    <small>
                      {time(r.time)} · Level {r.level} · 可信度 {r.confidence}
                    </small>
                    <pre>{r.summary}</pre>来源 ·{" "}
                    {r.sources.join(", ") || "无公开核实来源"}
                  </section>
                ))}
              </>
            )}
            {page === 3 && (
              <section>
                <select value={field} onChange={(e) => H(e.target.value)}>
                  {Object.keys(labels).map((k) => (
                    <option value={k} key={k}>
                      {labels[k]}
                    </option>
                  ))}
                </select>
                <input
                  placeholder="输入筛选关键词"
                  value={filter}
                  onChange={(e) => F(e.target.value)}
                />
                {all
                  .filter((a) =>
                    String(
                      ["last", "due"].includes(field)
                        ? time(a[field])
                        : a[field] || a.profile[field],
                    )
                      .toLowerCase()
                      .includes(filter.toLowerCase()),
                  )
                  .map((a) => (
                    <div key={a.id} className="line">
                      <button onClick={() => open(a)}>
                        <Avatar c={a} />
                        {a.name}
                      </button>
                      {a.profile.country} {a.profile.quantity}{" "}
                      <Tag v={a.grade} />
                      <Tag v={a.priority} />
                      {a.risk} · {a.stage}　{time(a.last)}　{left(a)}
                      <button
                        onClick={() => {
                          let owner = prompt("负责人");
                          if (owner)
                            act("edit", { id: a.id, patch: { owner } });
                        }}
                      >
                        {a.owner || "分配"}
                      </button>
                      <button onClick={() => save(a.id, a)}>
                        <Download />
                      </button>
                      {d.admin && (
                        <button
                          onClick={() =>
                            confirm("确认删除客户及其会话？") &&
                            act("delete", { id: a.id })
                          }
                        >
                          删除
                        </button>
                      )}
                    </div>
                  ))}
              </section>
            )}
            {page === 4 && (
              <section>
                <header>
                  <button
                    onClick={() => {
                      api("/refresh", {}).catch((e) => N(String(e)));
                      N("后台刷新中");
                    }}
                  >
                    <RefreshCw />
                    刷新官网
                  </button>
                  <button
                    onClick={() => {
                      K({
                        source: "话术/" + Date.now(),
                        product: "销售话术",
                        content: "",
                        scope: "销售",
                        status: "待审核",
                        public: false,
                      });
                      M("知识审核");
                    }}
                  >
                    添加话术
                  </button>
                  <input
                    type="file"
                    onChange={async (e) => {
                      let file = e.target.files?.[0];
                      if (!file) return;
                      let fd = new FormData();
                      fd.append("file", file);
                      try {
                        await api(
                          "/import?internal=" +
                            !confirm(
                              "是否属于可对外审核的产品资料？价格表请点取消并保持内部。",
                            ),
                          fd,
                        );
                        load();
                      } catch (e) {
                        N(String(e));
                      }
                    }}
                  />
                </header>
                {d.kb.map((x: any, i: number) => (
                  <button
                    key={i}
                    className="line"
                    onClick={() => {
                      K(x);
                      M("知识审核");
                    }}
                  >
                    {x.product}{" "}
                    <small>
                      v{x.version} · {time(x.updated)} · {x.scope}
                    </small>
                    <Tag v={x.status} />
                    <ChevronRight />
                  </button>
                ))}
              </section>
            )}
            {page === 5 && (
              <>
                <section>
                  <h3>本地策略</h3>
                  {Object.entries({
                    cache: "背调缓存天数",
                    limit: "每日调查上限",
                    budget: "24 小时预算 USD",
                    retention: "会话保留天数",
                    auto: "模拟自动回复",
                  }).map(([k, v]) => (
                    <div key={k} className="row">
                      {v}
                      <button
                        onClick={() => {
                          let n =
                            k === "auto"
                              ? !d.settings[k]
                              : prompt(v, d.settings[k]);
                          if (n !== null)
                            act("settings", {
                              settings: { [k]: k === "auto" ? n : Number(n) },
                            });
                        }}
                      >
                        {String(d.settings[k])}　修改
                      </button>
                    </div>
                  ))}
                </section>
                <section>
                  <h3>连接与权限</h3>Facebook 未授权 · Chatwoot 仅支持签名入站 ·
                  模型 {d.provider} · 凭证和员工密钥仅在服务端 .env 配置。
                  <h3>评分及响应规则 · config/*.yaml</h3>
                  <pre>{JSON.stringify(d.rules, null, 2)}</pre>
                </section>
              </>
            )}
          </div>
        )}
      </main>
      {modal && (
        <div className="shade" onClick={() => M("")}>
          <section onClick={(e) => e.stopPropagation()}>
            <button style={{ float: "right" }} onClick={() => M("")}>
              关闭
            </button>
            <h3>{modal}</h3>
            {modal === "提醒" ? (
              events
            ) : modal === "知识审核" ? (
              <>
                <p>{item.source}</p>
                <input
                  value={item.product}
                  onChange={(e) => K({ ...item, product: e.target.value })}
                />
                {item.content.startsWith("data:image/") ? (
                  <img width="300" src={item.content} />
                ) : (
                  <textarea
                    style={{ height: 270 }}
                    value={item.content}
                    onChange={(e) => K({ ...item, content: e.target.value })}
                  />
                )}
                <pre>{item.diff}</pre>有效期至{" "}
                <input
                  type="date"
                  value={
                    item.expires
                      ? new Date(item.expires * 1000).toISOString().slice(0, 10)
                      : ""
                  }
                  onChange={(e) =>
                    K({
                      ...item,
                      expires: e.target.value
                        ? Date.parse(e.target.value) / 1000
                        : null,
                    })
                  }
                />
                <label>
                  <input
                    type="checkbox"
                    disabled={item.scope === "内部"}
                    checked={item.public}
                    onChange={(e) => K({ ...item, public: e.target.checked })}
                  />
                  允许公开
                </label>
                <button
                  onClick={() =>
                    act("knowledge", {
                      item: { ...item, status: "待审核", public: false },
                    })
                  }
                >
                  撤回公开
                </button>
                <button
                  className="primary"
                  onClick={() =>
                    act("knowledge", { item: { ...item, status: "已审核" } })
                  }
                >
                  审核并保存新版本
                </button>
              </>
            ) : (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  act("in", {
                    id: modal.startsWith("新") ? "" : c.id,
                    ...Object.fromEntries(new FormData(e.currentTarget)),
                  });
                }}
              >
                {modal.startsWith("新") && (
                  <input name="name" placeholder="模拟客户名称" />
                )}
                <textarea required name="text" placeholder="粘贴客户询盘…" />
                <button className="primary">接收并分析</button>
              </form>
            )}
          </section>
        </div>
      )}
      {toast && <div className="toast">{toast}</div>}
    </>
  );
}
async function locationWithKey(path: string) {
  let r = await fetch("/api" + path, {
    headers: { "x-local": "1", "x-key": key },
  });
  let a = document.createElement("a");
  a.href = URL.createObjectURL(await r.blob());
  a.download = "reports.xlsx";
  a.click();
}
createRoot(document.getElementById("root")!).render(<App />);
