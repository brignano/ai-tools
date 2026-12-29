// node --test fleet/ui-check/
import { test } from "node:test";
import assert from "node:assert/strict";
import { visibleFiles, hasScreenshots } from "./screenshots.mjs";

test("visibleFiles keeps page files under the working directory", () => {
  const paths = ["site/index.html", "site/assets/app.css", "src/worker.js", "README.md",
    "site/tests/fixture.html", "docs/shot.png", "other/page.html", ""];
  assert.deepEqual(visibleFiles(paths, "."), ["site/index.html", "site/assets/app.css", "other/page.html"]);
  assert.deepEqual(visibleFiles(paths, "./site/"), ["site/index.html", "site/assets/app.css"]);
  assert.deepEqual(visibleFiles(["src/worker.js", "README.md"]), []);
});

test("hasScreenshots wants an image embedded in the body, wherever it is stored", () => {
  const sha = "d512541fdf5373e5f93301afac92bd05e948b157";
  for (const body of [
    "![phone](https://github.com/brignano/standby/blob/screenshots/pr-7/1-phone.png?raw=true)",
    `![phone](https://github.com/brignano/standby/raw/${sha}/a.png)`,
    "![phone](https://github.com/user-attachments/assets/0f1e2d3c)",
    '| <img src="https://github.com/user-attachments/assets/56d2e764-0ea6-4729-9bb6-f783f712b6f3" width="160" alt="Phone"> |',
    '<img width="390" src="https://example.com/a.png">',
  ]) assert.equal(hasScreenshots(body), true, body);
  for (const body of [
    undefined,
    "",
    "## Screenshots\nsee thread",
    "[link](https://github.com/brignano/standby/blob/screenshots/pr-7/a.png)",
    "![phone]()",
    "![phone](screenshots/a.png)",
    "<!-- ![phone](https://example.com/a.png) -->",
  ]) assert.equal(hasScreenshots(body), false, body);
});

test("hasScreenshots accepts the after-deploy escape hatch with a reason", () => {
  assert.equal(hasScreenshots("Screenshots: after deploy, only runs on CT 100"), true);
  assert.equal(hasScreenshots("Screenshots: after deploy,"), false);
});
