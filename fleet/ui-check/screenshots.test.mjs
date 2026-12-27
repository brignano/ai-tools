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

test("hasScreenshots wants an image from this repo's screenshots branch", () => {
  const repo = "brignano/standby";
  assert.equal(hasScreenshots("", repo), false);
  assert.equal(hasScreenshots("## Screenshots\nsee thread", repo), false);
  assert.equal(hasScreenshots("![x](https://example.com/a.png)", repo), false);
  assert.equal(hasScreenshots("![x](https://github.com/brignano/other/blob/screenshots/pr-1/a.png?raw=true)", repo), false);
  assert.equal(hasScreenshots("[link](https://github.com/brignano/standby/blob/screenshots/pr-7/a.png)", repo), false);
  assert.equal(hasScreenshots("![phone](https://github.com/brignano/standby/blob/screenshots/pr-7/1-phone.png?raw=true)", repo), true);
  assert.equal(hasScreenshots("![p](https://raw.githubusercontent.com/brignano/standby/screenshots/pr-7/a.png)", repo), true);
  assert.equal(hasScreenshots('<img width="390" src="https://github.com/brignano/standby/raw/screenshots/pr-7/a.png">', repo), true);
});

test("hasScreenshots accepts an image linked by a full commit SHA in this repo", () => {
  const repo = "brignano/standby";
  const sha = "d512541fdf5373e5f93301afac92bd05e948b157";
  assert.equal(hasScreenshots(`![phone](https://github.com/brignano/standby/raw/${sha}/docs/screenshots/a.png)`, repo), true);
  assert.equal(hasScreenshots(`![phone](https://github.com/brignano/standby/blob/${sha}/docs/a.png?raw=true)`, repo), true);
  assert.equal(hasScreenshots(`<img src="https://raw.githubusercontent.com/brignano/standby/${sha}/a.png">`, repo), true);
  assert.equal(hasScreenshots(`![x](https://github.com/brignano/other/raw/${sha}/a.png)`, repo), false);
  assert.equal(hasScreenshots(`[link](https://github.com/brignano/standby/raw/${sha}/a.png)`, repo), false);
  assert.equal(hasScreenshots("![x](https://github.com/brignano/standby/raw/d512541/a.png)", repo), false);
  assert.equal(hasScreenshots("![x](https://github.com/brignano/standby/raw/main/docs/screenshots/a.png)", repo), false);
});

test("hasScreenshots accepts the after-deploy escape hatch with a reason", () => {
  const repo = "brignano/homelab";
  assert.equal(hasScreenshots("Screenshots: after deploy, only runs on CT 100", repo), true);
  assert.equal(hasScreenshots("Screenshots: after deploy,", repo), false);
});
