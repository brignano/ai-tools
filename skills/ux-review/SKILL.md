---
name: ux-review
description: The fleet's UX and accessibility gate for any change to what a user sees (pages, components, styles, copy, emails, CLI output people read), including its before/after screenshots. Use when starting such a change (to capture "before"), before opening its PR, when reviewing one, and when adding the ui-check workflow to a repo.
---

# UX review

A PR that changes what a user sees is not done until it passes this gate. It
is step 4 of "Review and merge" in `fleet/README.md`. The builder does it
before asking for review; the reviewer checks it against the diff.

## 0. Wireframe first

Substantial UI work (a new page, route, screen, template, email or component;
a new flow or interaction; a layout or structure change) gets a wireframe
Anthony explicitly OKs before any implementation code, at every size. The
rule, the exempt list and the steps are in the fleet README, "Wireframes
before build"; when in doubt, wireframe.

- Phone (390px) and desktop (1280px). Static by default; an interactive
  prototype when flow, state or motion is the point. Real tokens, components
  and copy; demo data only.
- Keep it where the repo's wireframes README says
  (`previews/wireframes/README.md` in brignano/design,
  `proposals/wireframes/README.md` in product repos).
- Share a link he can tap on his phone, phone and desktop screenshots, and
  the rejected options, one line each. Add `needs:anthony` and stop.
- After his OK, link the approved wireframe in the plan comment and the PR
  body; the after screenshots in §2 are checked against it.

## 1. Automated: the `ui-check` job

Each repo with a UI calls the reusable workflow from brignano/ai-tools. It
builds the site, serves it, loads each page in Chromium at mobile (390px) and
desktop (1280px) widths in light and dark, runs axe-core (WCAG 2.2 AA), and
uploads screenshots as an artifact (kept 3 days). It **fails on any serious or critical
violation** and on console errors.

It then loads the same pages in WebKit, Safari's engine, at iPhone size, and
reports pages that don't load, script errors and sideways scrolling. That part
is advisory: read its warnings on the PR's Checks tab and look at the `safari-*`
screenshots. Once a repo is clean, set `safari: fail` there. It is the engine,
not an iPhone, so the toolbar, the keyboard and native menus still need a look
on the phone.

A **public** site also passes `public: true`, which runs the launch check
(`fleet/ui-check/launch.mjs`: icons, manifest, share image and tags,
canonical, robots, sitemap). See "Public site launch checklist" in the
fleet README.

```yaml
# .github/workflows/ui-check.yml in the repo
name: ui-check
on:
  pull_request:
jobs:
  ui:
    uses: brignano/ai-tools/.github/workflows/ui-check.yml@main
    with:
      build: npm run build          # default
      serve: npx --yes serve -l 4173 dist   # must listen on the url below
      url: http://localhost:4173    # default
      pages: |
        /
        /about
```

A repo without it gets an issue to add it. Until then, run the same
check locally against your dev server:

```sh
node ~/.ai-tools/fleet/ui-check/check.mjs http://localhost:4173 / /about
```

## 2. Before/after screenshots

Every change to what a user sees ships with before/after screenshots, so you
can check your own work and Anthony can review it from his phone without
running the branch.

1. **Capture "before" first**, before editing anything: serve the default
   branch (or note the deployed URL) so you can shoot it again at the end.
2. **Capture "after"** when the change is done, with the branch served:

   ```sh
   node <compare.mjs> <before-url> <after-url> /path /other-path
   ```

   `compare.mjs` lives in `fleet/ui-check/`: `~/.ai-tools/fleet/ui-check/`
   on a machine with ai-tools installed, or `../../fleet/ui-check/` from this
   skill's folder in the fleet plugin. It needs only Playwright (preinstalled
   in cloud sessions). It writes one labelled before | after PNG per view to
   `/tmp/ui-compare` (`UI_COMPARE_OUT` changes it; never point it inside the
   repo), phone views first (`1-phone-*`): phone (390px) and desktop
   (1280px), light and dark (`UI_COMPARE_SCHEMES=light` for a UI with no dark
   mode). Base URLs may include a sub-path (`https://host/app/`). Use `-` as the before URL for a brand-new screen. Shoot only
   the screens the change touches. To serve both versions at once, run the
   default branch from a second `git worktree` on another port. The `run`
   skill helps start an app you don't know how to serve.
3. **Look at them yourself.** Open every PNG and compare before with after.
   Check the change did what was asked and nothing else moved, broke or
   clipped. If the change needed a wireframe (§0), check "after" against the
   approved wireframe too, and call out any difference in the reply and PR. Fix and re-shoot before calling it done.
4. **Demo data only.** Serve fixtures or seed data, never real budget numbers,
   people, photos or anything else personal.
5. **Post them in the thread** with the reply that reports the change, phone
   views first. In a Claude project, copy them under the project files folder
   (e.g. `screenshots/<repo>-pr-<N>/`) and attach them to the reply.
6. **Put them in the PR body as real GitHub attachments**, phone views first,
   under `## Screenshots`. Attachments show in the GitHub phone app. Links to
   files in a private repo don't: they show as question marks there, because
   they only load in a signed-in browser. Never leave pictures in a repo's
   history, and don't use a `screenshots` branch.

   **On a computer with `gh` 2.99.0 or later, signed in to an account**, open
   the PR, then attach the files. The text after `#` is the alt text:

   ```sh
   gh pr edit <N> --repo <owner>/<repo> \
     --attach "1-phone-home-light.png#Phone, light" \
     --attach "2-desktop-home-light.png#Desktop, light"
   ```

   Pass no body flag: the description stays as it is and the pictures are
   added at the end, as `github.com/user-attachments` links. Move those links
   to where the pictures belong, such as a table
   (`<img src="<link>" width="260" alt="Phone, light">`), and remove the ones
   left at the end.

   **From a cloud session** `gh pr` is refused, and its sign-in can't upload.
   Carry the pictures to a computer that can:

   1. Commit and push your real work first. Then put the pictures on your own
      PR branch and take that commit off again. Don't delete them in a later
      commit instead: merge commits keep every commit, so they would stay for
      good. Run it as one chain, so a failed step stops the reset:

      ```sh
      mkdir -p pr-shots && cp /tmp/ui-compare/*.png pr-shots/ \
        && git add -f pr-shots && git commit -m "Screenshots, not for merge" && git push \
        && git rev-parse HEAD \
        && git reset --hard HEAD~1 && git push --force-with-lease
      ```

      It prints the SHA. Check that `git show --stat <sha>` lists only the
      pictures.
   2. Start Remote Control on Anthony's computer. It uploads as him, so it
      stops unless his own OK covers this PR: say in its instructions what he
      said, or put the upload on a question card first. Have it check
      `gh --version`, fetch the pictures into a new temp folder, run the
      `gh pr edit` command above from `pics/pr-shots`, and delete the temp
      folder:

      ```sh
      gh repo clone <owner>/<repo> pics -- --depth 1 --no-checkout
      git -C pics fetch --depth 1 origin <sha>
      git -C pics checkout FETCH_HEAD -- pr-shots
      ```

      Never upgrade or install anything on it without asking first.
   3. Read the description again: the new links are at its end, since the
      command prints only the PR's address. Put them where the pictures
      belong, and save it with `gh api -X PATCH repos/<owner>/<repo>/pulls/<N> -F body=@<file>`.

   **No computer reachable, no OK yet, or its `gh` is too old?** Don't hold the
   PR up.
   Link the pictures from that commit
   (`https://github.com/<owner>/<repo>/raw/<full sha>/pr-shots/<file>.png`),
   write "These pictures only show in a browser for now." above them, and swap
   in attachments when a computer is reachable. GitHub doesn't promise to keep
   that commit forever.

   Don't store a token for this: one that can upload would reach every repo.
   Use the pictures alongside the `## Preview` link, not instead.
   **Enforced:** `ui-check`'s `screenshots` job fails a PR that changes
   visible files (pages, styles, images) when the body embeds no image. It
   accepts any image; the reviewer checks they show the change. Screenshots
   only in the thread don't count. After editing the body, re-run that job.
7. **Can't run it?** If the UI only exists on a server you can't reach (CT 100)
   or needs a signed-in account, say so in the PR (`Screenshots: after
   deploy, <why>`) and the reply, then shoot the deployed page once it's live.
   Never skip silently.

## 3. Checklist (the reviewer reads the diff for each)

- **Wireframe**: substantial UI work links a wireframe Anthony explicitly
  approved, and the after screenshots match it (or the PR explains why not).

- **First visit** (public pages): the goal is a bounce rate as close to zero
  as it can get. For a new page, or a change to a page's opening or layout:
  - The first phone screen (390px, no scrolling) says what this is in plain
    words and offers one obvious thing to tap, right there.
  - That tap shows something worth having, with no sign-up or download first.
  - Every page ends with a next step, never a dead end.
  - Nothing traps people: no pop-ups, forced steps or blocked Back button.
  - Title, description, structured data and URLs keep their search value.

  The PR says in one line what a stranger sees and taps first. A small fix
  that leaves the opening alone skips this.

- **Design system**: every colour, font, radius, shadow and spacing value
  comes from `@brignano/design` tokens (`design-system` skill). No hex, no
  new palette, the right tier.
- **No native dropdowns**: a `<select>` in product UI is a finding; use the
  select menu (`.select-menu`, `previews/select-menu.html` in
  brignano/design). The one exception is a native `<select>` as the no-script
  fallback inside a `.field` that script swaps for the select menu.
- **Dark mode**: both themes look intentional; no hardcoded light surfaces.
- **Responsive**: works from 320px to wide desktop; no horizontal scroll, no
  text clipped, tap targets at least 44px on touch.
- **Keyboard**: everything reachable and usable by keyboard in a sensible
  order, with a visible focus ring; dialogs trap and return focus; Escape
  closes.
- **Semantics**: real `button`/`a`/`label`/headings in order; images have
  `alt` (empty when decorative); form fields have labels and their errors are
  announced.
- **States**: loading, empty, error and success are all designed, not
  blank. Errors say what happened and what to do next.
- **Motion**: honours `prefers-reduced-motion`; tool tier has no motion.
- **Copy**: plain words, sentence case, no jargon, consistent with the rest
  of the product.
- **Performance**: no new heavy dependency for a small effect; images sized
  and lazy where below the fold; no layout shift on load.

Report only what fails, with the file, line and fix.
