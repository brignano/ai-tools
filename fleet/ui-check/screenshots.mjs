// Fleet screenshot check: a PR that changes what a user sees must show it.
// Fails when the PR changes visible files but its body has no image from the
// repo's `screenshots` branch or from one of its commits, linked by full SHA
// (ux-review skill, step 6), and no "Screenshots: after deploy, <why>" line
// (step 7).
//
//   node screenshots.mjs
// Reads GITHUB_REPOSITORY, PR_NUMBER, GITHUB_TOKEN (optional), PR_BODY
// (fallback when the API can't be read), WORKDIR, and the changed paths on
// stdin, one per line. No dependencies (Node 20+ fetch).

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

// Source files whose change shows up on a page. Scripts (.js/.ts) are left
// out: most of them are servers, tests or build code.
const VISIBLE = /\.(html?|css|scss|sass|less|astro|jsx|tsx|vue|svelte|svg|png|jpe?g|webp|avif|gif|ico|njk|liquid|hbs|ejs|mdx)$/i;
const SKIP = /(^|\/)(tests?|__tests__|e2e|fixtures?|docs|proposals|decisions|\.github)\//i;

export function visibleFiles(paths, workdir = ".") {
  const trimmed = workdir.replace(/^\.\/?/, "").replace(/\/+$/, "");
  const dir = trimmed ? `${trimmed}/` : "";
  return paths.filter((p) => p && p.startsWith(dir) && VISIBLE.test(p) && !SKIP.test(p.slice(dir.length)));
}

export function hasScreenshots(body, repo) {
  if (!body) return false;
  if (/^\s*Screenshots:\s*after deploy,\s*\S/im.test(body)) return true;
  const [owner, name] = repo.split("/").map((s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  // github.com/<o>/<r>/blob|raw/screenshots/… or raw.githubusercontent.com/<o>/<r>/screenshots/…,
  // or the same with a full commit SHA in place of the branch: cloud threads can't push `screenshots`.
  const shot = new RegExp(`/${owner}/${name}/(?:(?:blob|raw)/)?(?:(?:refs/heads/)?screenshots|[0-9a-f]{40})/`, "i");
  const urls = [
    ...body.matchAll(/!\[[^\]]*\]\(\s*<?([^)\s>]+)/g),
    ...body.matchAll(/<img\b[^>]*\bsrc\s*=\s*["']?([^"'\s>]+)/gi),
  ].map((m) => m[1]);
  return urls.some((u) => shot.test(u));
}

async function prBody() {
  const { GITHUB_REPOSITORY: repo, PR_NUMBER: n, GITHUB_TOKEN: token, GITHUB_API_URL: api = "https://api.github.com" } = process.env;
  // The live body, so a re-run sees an edited description.
  try {
    const res = await fetch(`${api}/repos/${repo}/pulls/${n}`, {
      headers: { accept: "application/vnd.github+json", ...(token ? { authorization: `Bearer ${token}` } : {}) },
    });
    if (res.ok) return (await res.json()).body ?? "";
  } catch {}
  return process.env.PR_BODY ?? "";
}

async function main() {
  const repo = process.env.GITHUB_REPOSITORY;
  const changed = readFileSync(0, "utf8").split("\n").map((s) => s.trim());
  const files = visibleFiles(changed, process.env.WORKDIR || ".");
  if (!files.length) {
    console.log("No visible files changed; no screenshots needed.");
    return;
  }
  if (hasScreenshots(await prBody(), repo)) {
    console.log(`Screenshots found for ${files.length} visible file(s).`);
    return;
  }
  console.log("Visible files changed:\n" + files.map((f) => `  ${f}`).join("\n"));
  console.log(
    `::error title=Screenshots missing::This PR changes what people see but its description has no screenshots. ` +
      `Commit before/after shots (phone first) to the \`screenshots\` branch and embed them, e.g. ` +
      `![phone, light](https://github.com/${repo}/blob/screenshots/pr-${process.env.PR_NUMBER}/1-phone-light.png?raw=true). ` +
      `If you can't push that branch, commit them to the PR branch and link them by full commit SHA. If the page can't be shot yet, add a line "Screenshots: after deploy, <why>". See the ux-review skill. ` +
      `Then re-run this job.`,
  );
  process.exit(1);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) await main();
