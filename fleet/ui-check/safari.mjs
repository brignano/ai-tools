// Fleet Safari check: load each page in WebKit, the engine Safari uses, at
// iPhone size, light and dark, and save screenshots. Reports a page that does
// not load, a script error, and a page wider than the phone.
//
//   node safari.mjs <base-url> [path ...]
// UI_CHECK_SAFARI=warn (default) reports and exits 0; =fail exits 1 on any
// problem. Screenshots go to $UI_CHECK_OUT (default ./ui-check) as safari-*.
//
// WebKit on Linux is Safari's engine, not Safari: it catches layout and script
// bugs, not the iPhone's own toolbar, keyboard or menus. No axe here: check.mjs
// runs it, and its rules do not depend on the engine.
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import playwright from "playwright";

const [base, ...rawPaths] = process.argv.slice(2);
if (!base) {
  console.error("usage: node safari.mjs <base-url> [path ...]");
  process.exit(2);
}
const paths = rawPaths.length ? rawPaths : ["/"];
const out = process.env.UI_CHECK_OUT || "ui-check";
const failing = process.env.UI_CHECK_SAFARI === "fail";
// Cloud sessions have no WebKit, so the script itself can be tried in Chromium.
const engine = process.env.UI_CHECK_ENGINE || "webkit";
mkdirSync(out, { recursive: true });

let problems = 0;
const problem = (label, text) => {
  problems += 1;
  console.log(`${failing ? "FAIL" : "warn"} ${label}: ${text}`);
  // Shown on the PR's Checks tab, so a warning is seen without opening the log.
  if (process.env.GITHUB_ACTIONS) {
    const oneLine = `${label}: ${text}`.replace(/%/g, "%25").replace(/\r?\n/g, " ");
    console.log(`::${failing ? "error" : "warning"} title=Safari check::${oneLine}`);
  }
};

const browser = await playwright[engine].launch();
for (const path of paths) {
  for (const colorScheme of ["light", "dark"]) {
    const ctx = await browser.newContext({ ...playwright.devices["iPhone 15"], colorScheme, reducedMotion: "reduce" });
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));
    const label = `${path} iPhone ${colorScheme}`;
    const slug = `safari-${path.replace(/[^a-z0-9]+/gi, "-").replace(/^-|-$/g, "") || "home"}-${colorScheme}`;
    const before = problems;
    try {
      const res = await page.goto(new URL(path, base).href, { waitUntil: "networkidle" });
      if (!res || res.status() >= 400) throw new Error(`HTTP ${res ? res.status() : "no response"}`);
      await page.screenshot({ path: join(out, `${slug}.png`), fullPage: true });
      const { content, screen, clipped } = await page.evaluate(() => ({
        content: document.documentElement.scrollWidth,
        screen: document.documentElement.clientWidth,
        // A page that clips its overflow does not scroll, however wide it measures.
        clipped: [document.documentElement, document.body].some((e) =>
          ["hidden", "clip"].includes(getComputedStyle(e).overflowX)),
      }));
      if (!clipped && content > screen + 1) problem(label, `page is ${content}px wide on a ${screen}px screen, so it scrolls sideways`);
    } catch (e) {
      problem(label, e.message.split("\n")[0]);
    }
    for (const e of errors) problem(label, `script error: ${e}`);
    if (problems === before) console.log(`ok   ${label}`);
    await ctx.close();
  }
}
await browser.close();

console.log(problems ? `${problems} Safari problem(s)${failing ? "" : ", advisory"}` : "Safari check clean");
process.exit(problems && failing ? 1 : 0);
