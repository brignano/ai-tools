---
name: releases
description: How Anthony plans and cuts releases — hand-written notes as the changelog, cut by a Release workflow (or the GitHub UI) — and how release automation must behave. Use when planning, preparing or cutting a release, deciding a version, writing release notes, bumping a version, recording what a website looks like (site releases with screenshots), or writing or changing a workflow that runs on tags.
---

# Releases — the GitHub release page is the changelog

**The release notes are the record.**
Anyone following a project reads that page to find new capabilities as they
ship. So it gets written for that reader, by hand. There is no `CHANGELOG.md`
duplicating it, and npm is distribution only — never where changes are
documented.

**When** to release is planned, not decided per change: merged work collects
in the repo's release plan issue and I cut it when its theme is done. Never
propose a release or a version bump for a single PR (one exception: recording a
website before a redesign, "Site releases" below). The rules (the `## Release`
section every PR carries, the plan issue, how the batch picks the version) are
in `fleet/README.md` → "Releases are planned, not per change".

## Cutting it: two paths

**Workflow release (default for repos that publish a package).** Notes live in
the repo as `releases/v<version>.md`, and a `workflow_dispatch` **Release**
workflow turns them into the tag and GitHub release, then publishes. Template:
[`templates/release.yml`](templates/release.yml). Proven on driftwood (v0.8.0).

1. **Agent drafts the notes** to `releases/v<version>.md` (written per the rules
   above, body verbatim) and opens a PR. I review and merge it to `main` first.
   No version bump commit: the tag is the version.
2. **I say "publish X" explicitly**, per release. Agents never run the Release
   workflow on their own, and approval for one version is not approval for the
   next (this is the "never release or publish" rule in `fleet/README.md`).
3. **Release workflow** (dispatched from the Actions tab or `gh workflow run`)
   checks the version, the notes file and that nothing already exists, then runs
   `gh release create --notes-file` against `main`'s HEAD.
4. **It then dispatches the repo's own `publish.yml`** (`gh workflow run`).
   Releases created with `GITHUB_TOKEN` do not fire `release` events, so a
   `release: published` trigger alone would silently never publish.
5. **Verify after:** clean install of the published version from the registry
   (not the repo) and run the thing, then report the result.

Rules for the pieces:
- **Each repo keeps its own small `publish.yml`.** npm trusted publishing (OIDC)
  checks the workflow filename, so publishing cannot move into a shared or
  reusable workflow. It takes `tag` and `prerelease` as dispatch inputs and keeps
  its `release: published` trigger so the UI path still works.
- **Optional floating major tag** (`v0`, `v1`, for repos used as `uses: owner/repo@v1`):
  `publish.yml` moves it as a last job, only after a successful non-prerelease
  publish, never from the Release workflow.
- Prereleases publish to the `next` dist-tag and never move the major tag.

**GitHub UI release.** Still fine for repos with no package to publish, or when I
choose it. Then the rules below apply: don't hand me `git tag` commands, and
always attach the notes as a copy-pasteable fenced markdown block.

What this means when you are helping me cut one:

- **Do not hand me `git tag` / `git push origin <tag>`.** Releases → *Draft a
  new release* → *Choose a tag* creates the tag on publish. The whole flow is
  the UI, so CLI steps are noise I have to translate.
- **Always include the notes as a copy-pasteable fenced markdown block**, ready
  to paste into the body with nothing to edit first. Proposing a release without
  the notes attached is half an answer — attach them without being asked.
- **Write for a consumer, not a maintainer.** Lead with what they can now do. A
  generated list of merged PR titles is raw material for the notes, not the
  notes.
- **Keep repo hygiene out of them.** "The LICENSE file was missing" is a commit
  message; a release page reader needs "MIT licensed".

## Site releases

A website ships on every merge, so its releases are a history: I can go back,
see what a site looked like and did at a point in time, and compare versions.
Each one is a tag on the exact commit that was live, notes, and pictures.

**When.** When a site has changed in a way its visitors would notice and that
batch of work is done, and always before a new home page or a new look replaces
the old one. Small fixes wait for the next one. Same rule as every release:
propose it, and publish only when I say "publish X".

**Version.** The fleet rule, the same as for products (`fleet/README.md`,
"Releases are planned, not per change"): 0.x until people other than me rely on
it, minor for a new page, a new tool or a redesign, patch for fixes and wording.
The tag is the version. Don't bump `package.json` for a site.

**Repos that also ship something people install** (driftwood, guidebook,
design, card, breakeven) keep one version. Attach the site's pictures to the
product's next release. Never cut a separate release for the site there: it can
republish the package, and Breakeven's download links follow the latest release.

**How.**

1. Find the commit that is live, and take the pictures from the live site:

   ```sh
   node ~/.ai-tools/fleet/ui-check/snapshot.mjs https://example.com / /page /other-page
   ```

   With only the fleet plugin, it is `../../fleet/ui-check/` from this skill's
   folder. It needs only Playwright (preinstalled in cloud sessions).
   It clears the last run's pictures, then saves full pages at phone and desktop width to `/tmp/ui-snapshot`
   (`UI_SNAPSHOT_SCHEMES="light dark"` for both themes). Look at every one. If
   the site blocks the browser, build that commit and shoot it locally instead;
   never work around a bot check. Public pages and demo data only: a client's
   site or anything behind a sign-in needs my OK first.
2. Write the notes: **What it does now** (each page in a line, so the release
   stands alone years later), **What changed** since the last one, then the home
   page on phone and desktop. Link the other pictures.
   Picture links use
   `https://github.com/OWNER/REPO/releases/download/vX.Y.Z/<file>.png` and load
   once the release is out. In a private repo they stay attachments rather than
   showing in the page.
3. Put the notes (`/tmp/notes.md` here) and pictures in a snapshot commit, so
   they never enter the repo's history. Do it on your own branch with a clean
   tree, as one chain, so a failed step stops the reset:

   ```sh
   mkdir site-snapshot && cp /tmp/notes.md site-snapshot/notes.md \
     && cp /tmp/ui-snapshot/*.png site-snapshot/ \
     && git add -f site-snapshot && git commit -m "Site snapshot, not for merge" \
     && git push && git rev-parse HEAD \
     && git reset --hard HEAD~1 && git push --force-with-lease
   ```

   It prints the SHA to use; `git show --stat <sha>` should list only
   `site-snapshot/`. On a Vercel repo this cancels the branch's running build,
   so do it before your last real commit.
4. Show me the notes and pictures. When I say "publish X", run the repo's
   **Site release** workflow with the version, a title, that SHA, and the
   newest commit on `main` (it stops if `main` has moved on). No workflow yet?
   Copy [`templates/site-release.yml`](templates/site-release.yml). Cloud
   sessions can't create releases themselves.
5. The workflow tags the newest commit on `main`, so run it before merging the
   redesign. Too late? I can publish it in the GitHub UI from the older commit.
6. Check that the release page loads its pictures and the tag is the commit
   you meant.

## Release automation, where a repo has any
There is exactly one creator of a release: me in the UI, or a release
workflow above (Release, Site release). Nothing else creates one. A workflow on `v*` tags must **verify, never
create**. Publishing from the UI is
what creates the tag, so by the time the workflow runs the release already
exists and there is nothing left for it to make. Have it re-run the checks
against the tagged tree and fail loudly when the tag disagrees with the version
in `package.json` — that mismatch is invisible once a release page exists.

Do not expect a stray `gh release create` to announce itself by failing. With
`--draft` it **succeeds**: a draft is not bound to a tag, so it does not collide
with the published release, and you get a second release object, same name,
unpublished, authored by `github-actions[bot]`. `hoststats` v0.1.0 left exactly
one of those behind. Only a non-draft create errors. Silent duplication is both
the likelier outcome and the harder one to spot.

Note also that verification lands *after* publication, so a red run means "pull
that release", not "the release was blocked". Say so in the workflow rather than
implying a gate that is not there.
