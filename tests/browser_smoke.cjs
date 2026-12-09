// Optional browser smoke test. Requires Playwright and an installed Chrome.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const origin = process.env.DOCINTEL_URL || "http://127.0.0.1:8765";
const destination = process.env.DOCINTEL_SCREENSHOTS || "docs/screenshots";
const localScreens = path.join(destination, "local");

async function run() {
  fs.mkdirSync(localScreens, {recursive: true});
  const browser = await chromium.launch({channel: "chrome", chromiumSandbox: true});
  try {
    const context = await browser.newContext({
      viewport: {width: 1440, height: 900},
      permissions: ["clipboard-read", "clipboard-write"],
    });
    const page = await context.newPage();
    page.setDefaultTimeout(30000);
    const errors = [];
    page.on("pageerror", (error) => errors.push(String(error)));
    page.on("console", (message) => {
      if (message.type() === "error" && /content security policy/i.test(message.text())) errors.push(message.text());
    });
    await page.goto(origin);
    await page.locator("#runtime-status[data-state=ready]").waitFor({timeout: 120000});
    await page.screenshot({path: path.join(destination, "phase05-overview.png")});
    const input = page.getByRole("textbox", {name: "Question about the book"});
    const send = page.getByRole("button", {name: /^Send/});
    const turn = () => page.locator(".turn").last();

    async function submit(question, expected, status = 200) {
      await input.fill(question);
      const reply = page.waitForResponse((response) =>
        response.url() === origin + "/ask" && response.request().method() === "POST");
      await input.press("Enter");
      const response = await reply;
      assert.equal(response.status(), status);
      const element = turn().locator(status === 200 ? ".answer-text" : ".error-text");
      await element.waitFor();
      assert.match(await element.innerText(), expected);
      return response;
    }

    assert.equal(await send.isEnabled(), false);
    await input.fill("  ");
    assert.equal(await send.isEnabled(), false);
    await input.press("Enter");
    assert.equal(await page.locator(".turn").count(), 0);
    await input.fill("First line");
    await input.press("Shift+Enter");
    await input.type("Second line");
    assert.equal(await input.inputValue(), "First line\nSecond line");

    // Delay a real response to make the loading and submission lock observable.
    let posts = 0;
    await page.route(url => url.pathname === "/ask", async route => {
      posts++;
      const result = await route.fetch();
      await new Promise(resolve => setTimeout(resolve, 650));
      await route.fulfill({response: result});
    }, {times: 1});
    await input.fill("What is data leakage?");
    await input.press("Enter");
    await page.getByText("Searching the reference…").waitFor();
    await input.fill("Duplicate while pending");
    await input.press("Enter");
    assert.equal(await send.isEnabled(), false);
    await turn().getByText(/finds its way into training/).waitFor();
    assert.equal(posts, 1);
    assert.equal(await page.locator(".turn").count(), 1);

    await submit("What is ML?", /learning from data/i);
    await submit("Talk about the book.", /Machine Learning Essentials/i);
    await submit("Summarize Chapter 3.", /Linear regression/i);
    await submit("Which algorithms are slow to scale to big data?", /k-nearest neighbours.*Kernel SVM/i);
    await turn().getByRole("button", {name: "Table A.1.1 · p. 47"}).click();
    const dataTable = page.getByRole("table");
    await dataTable.waitFor();
    assert.equal(await dataTable.locator("tbody tr").count(), 8);
    assert.match(await dataTable.innerText(), /Scales\s+to\s+big data/);
    await page.screenshot({path: path.join(localScreens, "phase05-table.png")});

    await submit("Does ridge regression set weights to exactly zero?", /no.*Lasso/i);
    await submit("Describe Figure 8.1.1.", /46 learned parameters/i);
    await turn().getByRole("button", {name: "Figure 8.1.1 · p. 39"}).click();
    await page.waitForFunction(() => document.querySelector(".source-image")?.naturalWidth > 0);
    await submit("Loan tree: income above 40k, debt ratio 0.5. Approve?", /Reject.*0\.45/i);
    await turn().getByRole("button", {name: "Figure 7.1.1 · p. 33"}).click();
    await page.waitForFunction(() => {
      const image = document.querySelector(".source-image");
      return image?.src.endsWith("/7.1.1") && image.naturalWidth > 0;
    });
    await page.getByRole("button", {name: "Zoom figure"}).click();
    await page.getByRole("dialog").waitFor();
    await page.keyboard.press("Escape");
    assert.equal(await page.getByRole("dialog").isVisible(), false);
    await page.screenshot({path: path.join(localScreens, "phase05-loan-figure.png")});

    await submit("House-price model: 70 m², 5 years old. Price?", /179,500/);
    await turn().getByRole("button", {name: "Formula · p. 16"}).click();
    await page.locator(".formula-preview").filter({hasText: "thousands of dollars"}).waitFor();
    assert.match(await page.locator(".formula-expression").innerText(), /2\.1 \* area_m2/);
    await turn().getByRole("button", {name: "Copy answer"}).click();
    await turn().getByRole("button", {name: "Copied"}).waitFor();
    assert.match(await page.evaluate(() => navigator.clipboard.readText()), /179,500/);
    await page.screenshot({path: path.join(localScreens, "phase05-calculation.png")});

    await submit("Who discovered penicillin?", /^I don't know/);
    assert.equal(await turn().locator(".citation-button").count(), 0);
    await page.screenshot({path: path.join(localScreens, "phase05-unsupported.png")});

    const readiness = await (await page.request.get(origin + "/ready")).json();
    if (readiness.provider === "unconfigured") {
      const failed = await submit("What is data leakage in model evaluation?", /needs Gemini synthesis/, 503);
      assert.equal(failed.headers()["x-docintel-provider-calls"], "0");
      const before = await page.locator(".turn").count();
      const retry = page.waitForResponse(res => res.url() === origin + "/ask");
      await turn().getByRole("button", {name: "Retry"}).click();
      assert.equal((await retry).status(), 503);
      await turn().getByRole("alert").waitFor();
      assert.equal(await page.locator(".turn").count(), before);
    }

    for (const width of [360, 768, 1024, 1440]) {
      await page.setViewportSize({width, height: 820});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      if (width < 1180) {
        await page.getByRole("button", {name: "Evidence", exact: true}).click();
        await page.getByRole("button", {name: "Close evidence panel"}).waitFor();
        await page.keyboard.press("Escape");
        assert.equal(await page.getByRole("button", {name: "Evidence", exact: true}).getAttribute("aria-expanded"), "false");
      }
    }

    await page.setViewportSize({width: 360, height: 820});
    await page.getByRole("button", {name: "Open navigation"}).click();
    await page.getByRole("button", {name: "New conversation"}).click();
    assert.equal(await page.locator(".turn").count(), 0);
    assert.ok(await input.evaluate((node) => node === document.activeElement && node.matches(":focus-visible")));
    await page.screenshot({path: path.join(localScreens, "phase05-mobile.png")});
    await submit("Which algorithms are slow to scale to big data?", /Kernel SVM/i);
    await turn().getByRole("button", {name: "Table A.1.1 · p. 47"}).click();
    const tableScroll = page.getByRole("region", {name: "Scrollable table"});
    await tableScroll.waitFor();
    assert.ok(await tableScroll.evaluate((node) => node.scrollWidth > node.clientWidth));
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.keyboard.press("Escape");
    assert.equal(await page.getByRole("button", {name: "Evidence", exact: true}).getAttribute("aria-expanded"), "false");

    // Rendering-only check. The injected payload is excluded from screenshots
    // and from real backend answer scoring.
    await page.route(url => url.pathname === "/ask", route => route.fulfill({
      json: {answer: "<img src=x onerror=alert(1)>", sources: []},
    }), {times: 1});
    await submit("<b>HTML input test</b>", /<img src=x onerror=alert\(1\)>/);
    assert.equal(await turn().locator("img, .user-message b").count(), 0);
    assert.deepEqual(errors, []);
    console.log("PASS browser flows, text-only rendering, and 360/768/1024/1440 px layouts");
  } finally {
    await browser.close();
  }
}

run().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
