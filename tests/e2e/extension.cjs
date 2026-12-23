const { chromium } = require("../../apps/dashboard/node_modules/playwright"),
  path = require("path"),
  assert = require("node:assert/strict");
(async () => {
  const ext = path.resolve("apps/chrome-extension/dist");
  const ctx = await chromium.launchPersistentContext("", {
    channel: "chromium",
    headless: true,
    args: ["--disable-extensions-except=" + ext, "--load-extension=" + ext],
  });
  try {
    const worker =
      ctx.serviceWorkers()[0] ||
      (await ctx.waitForEvent("serviceworker", { timeout: 10000 }));
    const panel = await ctx.newPage();
    await panel.goto(
      "chrome-extension://" + worker.url().split("/")[2] + "/panel.html",
    );
    await ctx.route("http://127.0.0.1:8765/assist", (route) =>
      route.continue({ url: "http://127.0.0.1:8766/assist" }),
    );
    const p = await ctx.newPage();
    await p.route("http://127.0.0.1:8765/mock", (route) =>
      route.fulfill({
        path: "tests/fixtures/chat.html",
        contentType: "text/html",
      }),
    );
    await p.goto("http://127.0.0.1:8765/mock");
    await p.evaluate(() => (document.body.dataset.type = "messenger"));
    const click = (name) =>
      panel.evaluate(
        (name) =>
          [...document.querySelectorAll("button")]
            .find((b) => b.textContent === name)
            .click(),
        name,
      );
    await click("开始辅助");
    await panel.waitForFunction(
      () => document.querySelector("#status").textContent.includes("可见消息"),
      null,
      { timeout: 4000 },
    );
    await click("生成回复");
    await panel.waitForFunction(
      () => document.querySelector("pre").textContent.includes("How many"),
      null,
      { timeout: 5000 },
    );
    await p.evaluate(() => {
      let r = document.querySelector("main div");
      r.setAttribute("aria-label", "B");
      r.innerHTML = '<div role="row" aria-label="B: hola">Hola</div>';
    });
    await panel.waitForFunction(
      () => document.querySelector("#status").textContent.startsWith("B "),
      null,
      { timeout: 3000 },
    );
    assert.equal(await panel.locator("pre").textContent(), "");
    await p.evaluate(() => {
      let r = document.querySelector("main div");
      r.style.cssText =
        "width:600px;height:170px;padding:30px;font:44px Arial;background:white";
      r.firstElementChild.textContent = "Need 100 units";
    });
    // Headless panel.html cannot grant activeTab. Mock only that API on a synthetic local page.
    const sample = await p.screenshot();
    await panel.evaluate(
      (src) => {
        chrome.tabs.captureVisibleTab = async () => src;
      },
      "data:image/png;base64," + sample.toString("base64"),
    );
    await click("框选 OCR · 英文");
    await p.waitForSelector('div[style*="crosshair"]', { timeout: 4000 });
    await p.mouse.move(15, 60);
    await p.mouse.down();
    await p.mouse.move(550, 170);
    await p.mouse.up();
    await panel
      .waitForFunction(
        () => document.querySelector("textarea").value.includes("100"),
        null,
        { timeout: 8000 },
      )
      .catch(async (e) => {
        console.error(await panel.locator("#status").textContent());
        throw e;
      });
    assert.match(
      await panel.locator("#customer").inputValue(),
      /Need 100 units/,
    );
    console.log("PASS extension selected area OCR (mock captureVisibleTab)");
    await click("清除本次数据");
    await panel.waitForFunction(
      () => document.querySelector("#customer").value === "",
    );
    await click("粘贴客户消息");
    await panel
      .locator("#customer")
      .fill(
        "We need 100 container houses for a construction camp in Saudi Arabia.",
      );
    await click("分析当前会话");
    await panel.waitForFunction(
      () => document.querySelector("pre").textContent.includes("请尽快联系"),
      null,
      { timeout: 4500 },
    );
    assert.match(await panel.locator("pre").textContent(), /请尽快联系/);
    await panel.setViewportSize({ width: 390, height: 880 });
    await panel.screenshot({
      path: "docs/screens/extension.png",
      fullPage: true,
    });
    await panel.locator("#answer").fill("Edited draft");
    await click("我来接管");
    await panel.waitForFunction(
      () => document.querySelector("#answer").value === "",
    );
    assert.equal(await panel.locator("#answer").inputValue(), "");
    console.log("PASS manual paste, priority and takeover");
    console.log("PASS Chromium MV3 load, injection, draft, switch, clear");
  } finally {
    await ctx.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
