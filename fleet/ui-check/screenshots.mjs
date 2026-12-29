// Fleet screenshot check: a PR that changes what a user sees must show it.
// Fails when the PR changes visible files but its body embeds no image
// (ux-review skill, step 6) and has no "Screenshots: after deploy, <why>" line
// (step 7). It doesn't care where the image is stored; whether the pictures
// show the change is the reviewer's job.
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

export function hasScreenshots(body) {
  if (!body) return false;
  if (/^\s*Screenshots:\s*after deploy,\s*\S/im.test(body)) return true;
  // The PR template's hints live in HTML comments, which nobody sees.
  const seen = body.replace(/<!--[\s\S]*?-->/g, "");
  return /!\[[^\]]*\]\(\s*<?https?:\/\//i.test(seen) || /<img\b[^>]*\bsrc\s*=\s*["']?https?:\/\//i.test(seen);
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
  const changed = readFileSync(0, "utf8").split("\n").map((s) => s.trim());
  const files = visibleFiles(changed, process.env.WORKDIR || ".");
  if (!files.length) {
    console.log("No visible files changed; no screenshots needed.");
    return;
  }
  if (hasScreenshots(await prBody())) {
    console.log(`Screenshots found for ${files.length} visible file(s).`);
    return;
  }
  console.log("Visible files changed:\n" + files.map((f) => `  ${f}`).join("\n"));
  console.log(
    `::error title=Screenshots missing::This PR changes what people see but its description has no screenshots. ` +
      `Embed before/after shots in it (phone first); attach them with "gh pr edit --attach" (ux-review skill, step 6). ` +
      `If the page can't be shot yet, add a line "Screenshots: after deploy, <why>". ` +
      `Then re-run this job.`,
  );
  process.exit(1);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) await main();
