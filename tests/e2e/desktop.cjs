const { chromium } = require("../../apps/dashboard/node_modules/playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({ viewport: { width: 1380, height: 840 } });
    const errors = [];
    p.on("pageerror", (e) => errors.push(String(e)));
    p.setDefaultTimeout(7000);
    const url = require("node:fs").readFileSync(0, "utf8").trim();
    await p.goto(url);
    await p.getByText("这台电脑主要处理哪个渠道？").waitFor();
    await p.screenshot({ path: "data/wizard.png" });
    const share = await p.locator(".share a").getAttribute("href");
    assert(
      share.startsWith("https://github.com/") && !share.includes("127.0.0.1"),
    );
    assert(!/Users\/|AppData/.test(await p.locator("body").innerText()));
    const mode = process.env.CHANNEL_TEST || "WhatsApp";
    await p
      .getByRole("button", { name: new RegExp(mode + " Sales Assistant") })
      .click();
    await p.getByRole("button", { name: "确认并进入" }).click();
    await p.getByText(mode + " · 业务接入").waitFor();
    await p.screenshot({ path: "data/setup.png" });
    await p.getByText("智能聊天", { exact: true }).click();
    await p.getByText(/等待官方渠道/).waitFor();
    assert.deepEqual(errors, []);
    console.log(
      "PASS first launch wizard, channel settings, empty real inbox",
      mode,
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e.message.split("#login=")[0]);
  process.exitCode = 1;
});
