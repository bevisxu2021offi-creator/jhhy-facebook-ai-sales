import { createWorker } from "tesseract.js";
const area = document.querySelector("textarea")!,
  info = document.querySelector("pre")!,
  status = document.getElementById("status")!;
let local = { base: "http://127.0.0.1:8765", channel: "demo", key: "" };
const loaded = fetch(chrome.runtime.getURL("local.json"))
  .then((r) => r.json())
  .then((c) => {
    if (/^http:\/\/127\.0\.0\.1:\d+$/.test(c.base)) local = c;
  })
  .catch(() => {});
async function allowed(url: string) {
  await loaded;
  if (url.startsWith(local.base + "/mock")) return true;
  if (local.channel === "whatsapp")
    return url.startsWith("https://web.whatsapp.com/");
  if (local.channel === "facebook")
    return /^https:\/\/(www\.facebook\.com\/(messages|marketplace)|business\.facebook\.com\/latest\/inbox|www\.messenger\.com\/)/.test(
      url,
    );
  return false;
}
let id = -1,
  data: any = null,
  rev = 0,
  draft = "",
  active = false;
async function tab() {
  return (await chrome.tabs.query({ active: true, currentWindow: true }))[0];
}
const answer = document.getElementById("answer") as HTMLTextAreaElement;
const detail = document.getElementById("detail")!;
const translated = document.getElementById("translated")!;
let controller: AbortController | undefined;
function clear() {
  controller?.abort();
  detail.textContent = answer.value = translated.textContent = "";
  status.className = "";
  rev++;
  data = null;
  info.textContent = area.value = draft = "";
  status.textContent = "已暂停";
}
async function stop() {
  active = false;
  clear();
  if (id >= 0)
    await chrome.scripting
      .executeScript({
        target: { tabId: id },
        func: () => (window as any).jhhy?.disconnect(),
      })
      .catch(() => {});
  id = -1;
}
chrome.tabs.onActivated.addListener(() => stop());
chrome.tabs.onUpdated.addListener((t, c) => {
  if (t === id && (c.url || c.status === "loading")) stop();
});
chrome.runtime.onMessage.addListener((m, s) => {
  if (!active || s.tab?.id !== id || m.type !== "snapshot") return;
  clear();
  if (!m.data) {
    stop();
    status.className = "bad";
    status.textContent = "暂时无法识别，请打开单个客户对话，或粘贴客户消息。";
    return;
  }
  data = m.data;
  status.className = "ok";
  status.textContent = data.name + " · " + data.messages.length + " 条可见消息";
});
async function start() {
  await stop();
  let t = await tab();
  if (!(await allowed(t.url || "")))
    throw Error("请点击插件图标授权当前聊天页");
  id = t.id!;
  active = true;
  await chrome.scripting.executeScript({
    target: { tabId: id },
    files: ["content.js"],
  });
}
async function analyze(suggest = "", variant = false) {
  await loaded;
  controller?.abort();
  controller = new AbortController();
  const v = rev;
  let messages = area.value.trim()
    ? [area.value.trim()]
    : data?.messages.filter((m: any) => !m.out).map((m: any) => m.text);
  if (!active && area.value.trim()) {
    active = true;
    id = (await tab()).id!;
    data = { name: "手动粘贴", messages: [] };
  }
  if (!active || !messages?.length || (await tab()).id !== id)
    throw Error("请启动辅助并核对客户消息");
  const r = await fetch(local.base + "/assist", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-local": "1",
      "x-key": local.key || document.querySelector("input")!.value,
    },
    signal: controller.signal,
    body: JSON.stringify({
      messages,
      channel: local.channel,
      suggest,
      variant,
      content: answer.value,
    }),
  });
  if (!r.ok) throw Error("本地服务拒绝访问");
  const a = await r.json();
  if (v !== rev) return;
  if (suggest) {
    status.textContent = "已提交待审核，尚未对外公开";
    return;
  }
  const f = a.profile;
  draft = answer.value = a.draft;
  const meanings: any = {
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
    V1: "已核实",
    V2: "基本匹配",
    V3: "暂时无法核实",
    V4: "资料矛盾",
    V5: "存在风险，请人工确认",
  };
  const stage = [
    "新客户",
    "正在了解需求",
    "需求已明确",
    "正在讨论方案",
    "已报价",
    "商务谈判",
    "合同付款",
    "已成交",
    "暂停跟进",
  ][+a.stage.slice(1)];
  info.textContent = [
    "当前客户　" + data.name,
    [f.company_name, f.country, meanings[a.grade]].filter(Boolean).join(" · "),
    meanings[a.priority] + " · " + a.minutes + " 分钟内处理",
    "客户想要什么",
    a.gloss,
    "客户背景",
    meanings[a.risk] + " · " + stage,
    "建议下一步",
    a.next || a.zh,
    "推荐回复",
    draft,
  ].join("\n");
  translated.textContent = a.zh;
  detail.textContent = [
    a.grade,
    a.priority,
    a.risk,
    a.stage,
    a.reason,
    a.summary,
    "客户原文",
    ...messages,
  ].join("\n");
  status.className = a.blocked ? "warn" : "ok";
  status.textContent = a.blocked
    ? "请人工确认，禁止自动发送"
    : "已分析 · 本地摘要，完整翻译需在工作台配置";
}
async function ocr() {
  if (!active || !data) {
    // Read only an unambiguous chat title when message direction cannot be determined.
    const t = await tab();
    if (!(await allowed(t.url || ""))) throw Error("请先确认当前会话");
    const [{ result: name }] = await chrome.scripting.executeScript({
      target: { tabId: t.id! },
      func: () => {
        const roots = document.querySelectorAll("[role=log],[role=grid]");
        if (roots.length !== 1) return null;
        const root = roots[0],
          name = root.getAttribute("aria-label");
        if (!name) return null;
        const monitor = new MutationObserver(() => {
          if (!root.isConnected || root.getAttribute("aria-label") !== name) {
            monitor.disconnect();
            chrome.runtime.sendMessage({ type: "snapshot", data: null });
          }
        });
        monitor.observe(document.body, {
          subtree: true,
          childList: true,
          attributes: true,
          attributeFilter: ["aria-label"],
        });
        (window as any).jhhy = { disconnect: () => monitor.disconnect() };
        return name;
      },
    });
    if (!name) throw Error("无法确定会话边界，已暂停");
    active = true;
    id = t.id!;
    data = { name, messages: [] };
  }
  if ((await tab()).id !== id) return;
  const v = rev;
  const [{ result: r }] = await chrome.scripting.executeScript({
    target: { tabId: id },
    func: async () => {
      if (
        document.querySelector("input[type=password],iframe") ||
        document.hidden
      )
        return null;
      let el = document.createElement("div");
      el.style.cssText =
        "position:fixed;inset:0;cursor:crosshair;background:#1685ff22;z-index:2147483647";
      document.body.appendChild(el);
      return await new Promise<any>((resolve) => {
        el.onpointerdown = (a) => {
          el.onpointerup = (b) => {
            el.remove();
            const x = Math.min(a.clientX, b.clientX),
              y = Math.min(a.clientY, b.clientY),
              w = Math.abs(a.clientX - b.clientX),
              h = Math.abs(a.clientY - b.clientY);
            let root = document
              .querySelector("[role=log],[role=grid]")
              ?.getBoundingClientRect();
            requestAnimationFrame(() =>
              requestAnimationFrame(() =>
                resolve(
                  root &&
                    x >= root.left &&
                    y >= root.top &&
                    x + w <= root.right &&
                    y + h <= root.bottom &&
                    w * h > 100
                    ? { x, y, w, h, W: innerWidth }
                    : null,
                ),
              ),
            );
          };
        };
        setTimeout(() => {
          el.remove();
          resolve(null);
        }, 20000);
      });
    },
  });
  if (!r || v !== rev || (await tab()).id !== id) {
    status.textContent = "框选已取消或区域不安全";
    return;
  }
  const [{ result: safe }] = await chrome.scripting.executeScript({
    target: { tabId: id },
    func: () =>
      !document.hidden &&
      !document.querySelector("input[type=password],iframe"),
  });
  if (!safe || v !== rev || (await tab()).id !== id) return;
  const src = await chrome.tabs.captureVisibleTab({ format: "png" });
  if (v !== rev || (await tab()).id !== id) return;
  const img = new Image();
  img.src = src;
  await img.decode();
  const c = document.createElement("canvas"),
    k = img.width / r.W;
  c.width = r.w * k;
  c.height = r.h * k;
  c.getContext("2d")!.drawImage(img, -r.x * k, -r.y * k);
  const url = chrome.runtime.getURL("");
  const worker = await createWorker(
    (document.querySelector("select") as HTMLSelectElement).value,
    1,
    {
      workerPath: url + "worker.min.js",
      workerBlobURL: false,
      corePath: url + "tesseract-core-lstm.wasm.js",
      langPath: url,
      cacheMethod: "none",
    },
  );
  try {
    const res = await worker.recognize(c);
    if (v === rev) {
      status.className = res.data.confidence < 85 ? "warn" : "ok";
      area.value = res.data.text;
      status.textContent =
        "OCR " + Math.round(res.data.confidence) + "% · 请核对后点分析";
    }
  } finally {
    await worker.terminate();
  }
}
const buttons: any = {
  开始辅助: start,
  暂停辅助: stop,
  分析当前会话: analyze,
  粘贴客户消息: async () => {
    await stop();
    area.focus();
    status.textContent = "请粘贴客户说的话，再点分析当前会话";
  },
  换一个回复: () => analyze("", true),
  编辑回复: () => answer.focus(),
  保存为标准话术: () =>
    answer.value &&
    confirm("已去除客户隐私并确认最终文本，提交审核？") &&
    analyze("template"),
  补充公司资料: () =>
    answer.value &&
    confirm("确认将编辑框文字作为待审核资料？") &&
    analyze("material"),
  我来接管: stop,
  生成回复: analyze,
  复制回复: async () => {
    if (answer.value) {
      await navigator.clipboard.writeText(answer.value);
      status.textContent = "已复制，请核对后自行发送";
    }
  },
  人工接管: stop,
  清除本次数据: async () => {
    await stop();
    await chrome.storage.session.clear();
    document.querySelector("input")!.value = "";
  },
  "框选 OCR · 英文": ocr,
};
for (const [name, fn] of Object.entries(buttons)) {
  let b = document.createElement("button");
  b.textContent = name;
  b.onclick = async () => {
    try {
      await chrome.storage.session.set({ action: name });
      await (fn as any)();
    } catch (e: any) {
      if (e.name === "AbortError") return;
      status.className = "bad";
      status.textContent = /[一-鿿]/.test(e.message)
        ? e.message
        : "请重新打开桌面助手并重试，也可直接在工作台粘贴。";
    }
  };
  const group = [
    "开始辅助",
    "暂停辅助",
    "粘贴客户消息",
    "分析当前会话",
  ].includes(name)
    ? "buttons"
    : ["复制回复", "换一个回复", "编辑回复", "我来接管"].includes(name)
      ? "actions"
      : "more";
  document.getElementById(group)!.append(b);
  if (name === "框选 OCR · 英文")
    document.querySelector("select")!.onchange = () => {
      b.textContent =
        "框选 OCR · " +
        document.querySelector("select")!.selectedOptions[0].text;
    };
}
answer.oninput = () => {
  translated.textContent = "已编辑，请核对最终内容";
};
area.oninput = () => {
  controller?.abort();
  rev++;
  info.textContent =
    answer.value =
    detail.textContent =
    translated.textContent =
    draft =
      "";
};
loaded.then(() => {
  if (local.key)
    fetch(local.base + "/assist", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-local": "1",
        "x-key": local.key,
      },
      body: JSON.stringify({ ping: true, channel: local.channel }),
    }).catch(() => {});
});
