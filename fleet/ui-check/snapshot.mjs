// Fleet site snapshot (skills/releases, "Site releases"). Saves what a live
// site looks like today, one full-page PNG per page at phone and desktop
// width, to attach to its GitHub release.
//
//   node snapshot.mjs <url> [path ...]
//
// Paths are joined onto the URL, so a base with a sub-path keeps it.
// Env: UI_SNAPSHOT_OUT (default $TMPDIR/ui-snapshot, outside the repo so the
// PNGs never land in a commit), UI_SNAPSHOT_SCHEMES (default "light"; set
// "light dark" for both).
// Needs only `playwright`, resolved with require() so NODE_PATH works.
import { createRequire } from "node:module";
import { mkdirSync, readdirSync, rmSync } from "node:fs";
import { join, resolve } from "node:path";
import { tmpdir } from "node:os";

const { chromium } = createRequire(import.meta.url)("playwright");

const [base, ...rawPaths] = process.argv.slice(2);
if (!base) {
  console.error("usage: node snapshot.mjs <url> [path ...]");
  process.exit(2);
}
const paths = rawPaths.length ? rawPaths : ["/"];
const out = resolve(process.env.UI_SNAPSHOT_OUT || join(tmpdir(), "ui-snapshot"));
const schemes = (process.env.UI_SNAPSHOT_SCHEMES || "light").split(/\s+/).filter(Boolean);
const viewports = {
  phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 },
};
// A snapshot is not a visitor.
const analytics = /google-analytics\.com|googletagmanager\.com|cloudflareinsights\.com/;
mkdirSync(out, { recursive: true });
// The default folder holds one site at a time, so another site's pictures never
// end up in this release. A folder you chose yourself is left alone.
if (!process.env.UI_SNAPSHOT_OUT) {
  for (const f of readdirSync(out)) if (f.endsWith(".png")) rmSync(join(out, f));
}

// File-name part per path; a numeric suffix keeps /a-b and /a/b apart.
const seen = new Map();
const names = paths.map((path) => {
  const name = path.split("?")[0].replace(/[^a-z0-9]+/gi, "-").replace(/^-|-$/g, "") || "home";
  const n = (seen.get(name) || 0) + 1;
  seen.set(name, n);
  return n === 1 ? name : `${name}-${n}`;
});

const browser = await chromium.launch();
let failed = false;
for (const [i, path] of paths.entries()) {
  for (const [vpName, device] of Object.entries(viewports)) {
    for (const colorScheme of schemes) {
      const ctx = await browser.newContext({ ...device, colorScheme, reducedMotion: "reduce" });
      try {
        await ctx.route(analytics, (route) => route.abort());
        const page = await ctx.newPage();
        const url = new URL(path.replace(/^\/+/, ""), base.endsWith("/") ? base : `${base}/`).href;
        const res = await page.goto(url, { waitUntil: "load" });
        if (!res || res.status() >= 400) throw new Error(`HTTP ${res ? res.status() : "no response"}`);
        // Walk down the page so lazy pictures load, then go back to the top and
        // give section bars a moment to notice.
        await page.evaluate(async () => {
          for (let y = 0; y < document.body.scrollHeight; y += innerHeight / 2) {
            scrollTo({ top: y, behavior: "instant" });
            await new Promise((r) => setTimeout(r, 150));
          }
          scrollTo({ top: 0, behavior: "instant" });
          await new Promise((r) => setTimeout(r, 500));
        });
        // A page that polls never goes idle; take it as it is after 10 seconds.
        await page.waitForLoadState("networkidle", { timeout: 10_000 }).catch(() => {});
        const file = join(out, `${names[i]}-${vpName}-${colorScheme}.png`);
        await page.screenshot({ path: file, fullPage: true });
        console.log(`ok   ${file}`);
      } catch (e) {
        failed = true;
        console.log(`FAIL ${path} ${vpName} ${colorScheme}: ${e.message}`);
      } finally {
        await ctx.close();
      }
    }
  }
}
await browser.close();
process.exit(failed ? 1 : 0);
