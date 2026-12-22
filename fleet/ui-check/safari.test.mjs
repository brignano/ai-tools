// node --test fleet/ui-check/safari.test.mjs
// Needs playwright and the engine in UI_CHECK_ENGINE (default webkit).
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("./safari.mjs", import.meta.url));
const head = '<!doctype html><meta name="viewport" content="width=device-width"><title>t</title>';
const pages = {
  "/": `${head}<p>fine</p>`,
  "/wide": `${head}<div style="width:900px">wide</div>`,
  "/clipped": `${head}<style>body{overflow-x:clip}</style><div style="width:900px">wide</div>`,
  "/broken": `${head}<script>throw new Error("boom")</script>`,
};
let server, base;
before(async () => {
  server = createServer((req, res) => {
    const body = pages[req.url];
    res.writeHead(body ? 200 : 404, { "content-type": "text/html" }).end(body || "no");
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  base = `http://127.0.0.1:${server.address().port}`;
});
after(() => server.close());

function run(paths, env = {}) {
  const out = mkdtempSync(join(tmpdir(), "safari-"));
  return new Promise((resolve) => {
    const p = spawn("node", [script, base, ...paths], { env: { ...process.env, UI_CHECK_OUT: out, UI_CHECK_SAFARI: "", ...env } });
    let log = "";
    p.stdout.on("data", (d) => (log += d));
    p.stderr.on("data", (d) => (log += d));
    p.on("close", (code) => resolve({ code, log, out }));
  });
}

test("a good page passes in both schemes and is photographed", async () => {
  const r = await run(["/"], { UI_CHECK_SAFARI: "fail" });
  assert.equal(r.code, 0, r.log);
  assert.ok(existsSync(join(r.out, "safari-home-light.png")) && existsSync(join(r.out, "safari-home-dark.png")));
});

test("overflow a page clips on purpose is not a problem", async () => {
  const r = await run(["/clipped"], { UI_CHECK_SAFARI: "fail" });
  assert.equal(r.code, 0, r.log);
});

test("problems are reported but advisory by default", async () => {
  const r = await run(["/wide", "/broken", "/missing"]);
  assert.equal(r.code, 0, r.log);
  assert.match(r.log, /warn \/wide .*scrolls sideways/);
  assert.match(r.log, /warn \/broken .*boom/);
  assert.match(r.log, /warn \/missing .*HTTP 404/);
});

test("safari: fail turns a problem into a failure", async () => {
  const r = await run(["/broken"], { UI_CHECK_SAFARI: "fail" });
  assert.equal(r.code, 1, r.log);
});
