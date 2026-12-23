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
function clear() {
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
    status.textContent = "结构不明，已暂停";
    return;
  }
  data = m.data;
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
async function analyze() {
  const v = rev;
  let messages = area.value.trim()
    ? [area.value.trim()]
    : data?.messages.filter((m: any) => !m.out).map((m: any) => m.text);
  if (!active || !messages?.length || (await tab()).id !== id)
    throw Error("请启动辅助并核对客户消息");
  const r = await fetch(local.base + "/assist", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-local": "1",
      "x-key": local.key || document.querySelector("input")!.value,
    },
    body: JSON.stringify({ messages, channel: local.channel }),
  });
  if (!r.ok) throw Error("本地服务拒绝访问");
  const a = await r.json();
  if (v !== rev) return;
  draft = a.draft;
  info.textContent = [
    data.name + " · " + a.profile.language,
    "中文摘要 · " + a.gloss,
    "需求 · " +
      [
        a.profile.product_interest.join(" / "),
        a.profile.quantity,
        a.profile.country,
        a.profile.application,
      ]
        .filter(Boolean)
        .join(" · "),
    a.priority,
    a.grade,
    a.risk,
    a.profile.company_name,
    a.profile.company_website,
    a.summary,
    draft,
    a.zh,
  ].join("\n");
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
  const worker = await createWorker("eng", 1, {
    workerPath: url + "worker.min.js",
    workerBlobURL: false,
    corePath: url + "tesseract-core-lstm.wasm.js",
    langPath: url,
    cacheMethod: "none",
  });
  try {
    const res = await worker.recognize(c);
    if (v === rev) {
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
  重新背调: analyze,
  生成回复: analyze,
  复制回复: () => draft && navigator.clipboard.writeText(draft),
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
    } catch (e) {
      status.textContent = String(e);
    }
  };
  document.getElementById("buttons")!.append(b);
}
