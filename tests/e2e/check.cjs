const { chromium } = require("../../apps/dashboard/node_modules/playwright");
const assert = require("node:assert/strict"),
  fs = require("fs");
(async () => {
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    p.setDefaultTimeout(5000);
    const errors = [];
    p.on("pageerror", (e) => errors.push(String(e)));
    await p.goto("http://127.0.0.1:8766");
    await p.getByText("客户洞察").waitFor();
    await p.screenshot({ path: "data/check.png" });
    await p.getByText("模拟询盘", { exact: true }).click();
    await p.getByPlaceholder("模拟客户名称").fill("Demo QA");
    await p.getByPlaceholder("粘贴客户询盘…").fill("Hi, how much?");
    await p.getByText("接收并分析").click();
    await p.waitForFunction(() =>
      document.querySelector(".compose textarea")?.value.includes("How many"),
    );
    await p.getByText("模拟发送", { exact: true }).click();
    await p.getByText("解除接管").waitFor();
    for (const t of [
      "工作概览",
      "企业背调",
      "客户管理",
      "产品知识库",
      "系统设置",
    ])
      await p.locator("aside").getByText(t).click();
    assert.deepEqual(errors, []);
    console.log(
      "PASS dashboard receive / review / simulated reply / takeover / navigation",
    );
    for (const type of ["messenger", "business", "market"]) {
      await p.goto("http://127.0.0.1:8766");
      await p.setContent(fs.readFileSync("tests/fixtures/chat.html", "utf8"));
      await p.evaluate((t) => {
        document.body.dataset.type = t;
        if (t === "market") document.querySelector("main").role = "dialog";
        if (t === "business") document.querySelector("main div").role = "log";
        window.chrome ||= {};
        window.chrome.runtime = {
          sendMessage: async (m) => (window.snap = m.data),
        };
      }, type);
      await p.addScriptTag({ path: "apps/chrome-extension/dist/content.js" });
      let snap = () => p.evaluate(() => window.snap);
      let s = await snap();
      assert.equal(s.messages.length, 2);
      assert(s.messages[1].out);
      assert(s.messages[0].time);
      await p.evaluate(() => {
        let row = document.querySelector("[role=row]");
        row.parentNode.append(row.cloneNode(true));
        for (let i = 2; i < 7; i++) {
          let r = row.cloneNode(true);
          r.dataset.messageId = i;
          r.textContent = "msg " + i;
          row.parentNode.append(r);
        }
      });
      assert.equal((await snap()).messages.length, 7);
      await p.evaluate(() => {
        let r = document.querySelector("main div");
        r.setAttribute("aria-label", "B");
        r.innerHTML = '<div role="row" aria-label="B: only">only</div>';
      });
      s = await snap();
      assert.equal(s.name, "B");
      assert.equal(s.messages.length, 1);
      assert(!JSON.stringify(s).includes("Hello"));
      await p.evaluate(() =>
        document.querySelector("[role=row]").removeAttribute("aria-label"),
      );
      assert.equal(await snap(), null);
      console.log(
        "PASS " +
          type +
          " fixture direction, time, burst, duplicate, switch, isolation, structure failure",
      );
    }
    await p.goto("http://127.0.0.1:8766");
    await p.setContent(fs.readFileSync("tests/fixtures/whatsapp.html", "utf8"));
    await p.evaluate(() => {
      window.chrome ||= {};
      window.chrome.runtime = {
        sendMessage: async (m) => (window.snap = m.data),
      };
    });
    await p.addScriptTag({ path: "apps/chrome-extension/dist/content.js" });
    let snap = await p.evaluate(() => window.snap);
    assert.equal(snap.messages.length, 2);
    assert(snap.messages[1].out);
    assert.equal(snap.messages[0].time, "10:21");
    await p.evaluate(() => {
      let r = document.querySelector("[data-id]");
      r.parentNode.append(r.cloneNode(true));
    });
    assert.equal(await p.evaluate(() => window.snap.messages.length), 2);
    await p.evaluate(
      () =>
        (document.querySelector("[data-id]").dataset.id = "false_222@c.us_2"),
    );
    assert.equal(await p.evaluate(() => window.snap), null);
    console.log(
      "PASS WhatsApp Web fixture inbound/outbound/time/duplicate/mixed peers",
    );
    const png = await p.evaluate(() => {
      let c = document.createElement("canvas");
      c.width = 520;
      c.height = 110;
      let x = c.getContext("2d");
      x.fillStyle = "white";
      x.fillRect(0, 0, 520, 110);
      x.fillStyle = "black";
      x.font = "44px Arial";
      x.fillText("Need 100 units", 25, 70);
      return c.toDataURL().split(",")[1];
    });
    const w = await require("tesseract.js").createWorker("eng", 1, {
      langPath: "apps/chrome-extension/dist",
      cacheMethod: "none",
    });
    try {
      const r = await w.recognize(Buffer.from(png, "base64"));
      assert.match(r.data.text, /Need 100 units/);
      console.log(
        "PASS local OCR synthetic English, confidence " + r.data.confidence,
      );
    } finally {
      await w.terminate();
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
