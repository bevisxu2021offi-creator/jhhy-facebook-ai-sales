const { chromium } = require("../../apps/dashboard/node_modules/playwright"),
  fs = require("fs"),
  assert = require("node:assert/strict");
(async () => {
  const { base, ticket } = JSON.parse(fs.readFileSync(0, "utf8"));
  const browser = await chromium.launch();
  const p = await browser.newPage({
    viewport: { width: 1380, height: 860 },
    permissions: ["clipboard-write", "clipboard-read"],
  });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  p.setDefaultTimeout(6000);
  const snap = async (n) => {
    await p.waitForFunction(() => !document.querySelector(".toast"));
    await p.waitForTimeout(150);
    await p.screenshot({ path: "docs/screens/" + n + ".png", fullPage: true });
  };
  const click = async (name) =>
    p.getByRole("button", { name, exact: true }).first().click();
  p.on("dialog", (d) => d.accept());
  try {
    await p.goto(base + "/#login=" + ticket);
    await p.getByText("你主要在哪个平台接待客户？").waitFor();
    await snap("choose");
    await click("查看操作示例");
    for (let i = 0; i < 5; i++) await click("下一步");
    await click("复制回复");
    await click("完成教学");
    await click("先用模拟客户体验");
    await click("继续，也可稍后连接");
    await click("开始使用");
    await p.getByText("现在要跟进").waitFor();
    await snap("today");
    await click("粘贴客户消息");
    await p.locator(".work summary").first().click();
    for (const [lang, text] of Object.entries({
      eng: "Need 100 units",
      spa: "Necesito 100 casas",
      fra: "Je veux 100 maisons",
      por: "Preciso de 100 casas",
      chi_sim: "需要 100 套房屋",
      ara: "أحتاج 100 منزل",
      rus: "Нужно 100 домов",
    })) {
      await p.locator(".work select").first().selectOption(lang);
      const png = await p.evaluate((t) => {
        const canvas = document.createElement("canvas");
        canvas.width = 980;
        canvas.height = 130;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "white";
        ctx.fillRect(0, 0, 980, 130);
        ctx.fillStyle = "black";
        ctx.font = "54px Arial";
        ctx.fillText(t, 50, 86);
        return canvas.toDataURL().split(",")[1];
      }, text);
      await p.locator(".work textarea").fill("");
      await p
        .locator("input[type=file]")
        .first()
        .setInputFiles({
          name: lang + ".png",
          mimeType: "image/png",
          buffer: Buffer.from(png, "base64"),
        });
      await p.waitForFunction(
        () => document.querySelector(".work textarea").value.length > 0,
        null,
        { timeout: 13000 },
      );
      let value = (await p.locator(".work textarea").inputValue()).trim();
      console.log(
        "OCR",
        lang,
        value,
        value.includes("100") ? "PASS quantity" : "FAIL quantity",
      );
      if (lang === "eng") assert(value.includes("100"));
    }
    await p.locator(".work summary").first().click();
    await click("填入模拟示例");
    await snap("paste");
    await click("分析客户消息");
    await p.getByText("客户想要什么").waitFor();
    await snap("reply");
    await click("复制回复");
    assert(
      (await p.evaluate(() => navigator.clipboard.readText())).length > 10,
    );
    await click("编辑回复");
    await p
      .getByLabel("编辑回复")
      .fill("Could you confirm the destination port?");
    await p.getByText("确认采用或反馈问题").click();
    await click("保存为标准话术 · 待审核");
    await p.getByText("已保存", { exact: true }).waitFor();
    await click("我来接管");
    await p.getByText("已人工接管").waitFor();
    await click("已跟进");
    await click("客户档案");
    await click("昨天联系");
    await click("公司资料");
    await click("＋ 添加公司资料");
    await p
      .getByLabel("资料正文")
      .fill("模拟测试，标准墙板厚度是50毫米，可升级到75毫米。");
    await click("提取字段并预览");
    await p.waitForFunction(() =>
      [...document.querySelectorAll("input")].some((x) => x.value === "50毫米"),
    );
    await snap("knowledge");
    await click("暂不保存");
    await click("话术与反馈");
    await p
      .getByText(/员工建议/)
      .first()
      .waitFor();
    await click("使用帮助");
    await click("一键检查故障");
    await click("一键检测");
    await p.getByText("尚未配置真实模型").waitFor();
    await click("使用帮助");
    await click("开始正式设置");
    await p.getByText("你主要在哪个平台接待客户？").waitFor();
    await p.route("https://**/*", (r) => r.abort());
    await click("WhatsApp");
    await click("确定平台并继续");
    await p.getByText("连接 WhatsApp").waitFor();
    await click("继续，也可稍后连接");
    await click("开始使用");
    await p.getByText("分析第一条询盘").waitFor();
    assert(!(await p.getByText("模拟客户", { exact: true }).count()));
    assert.deepEqual(errors, []);
    console.log(
      "PASS tutorial, paste, feedback, takeover, materials, diagnostics, demo isolation, WhatsApp",
    );
  } catch (e) {
    console.log(errors, (await p.locator("body").innerText()).slice(-420));
    throw e;
  } finally {
    await browser.close();
  }
})();
