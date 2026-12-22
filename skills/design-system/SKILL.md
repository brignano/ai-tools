---
name: design-system
description: How to style anything with brignano/design — wiring it into a new project (npm or jsDelivr, fonts, browserslist, Tailwind bridge, a product's mark, components, templates, icons), what each colour token means, fill vs ink vs surface steps, the mono voice, the two tiers, dark mode, chart colours, diagram/diff colours, and claude.ai Artifacts (artifact-kit.sh). Use when starting any new project, site, app or claude.ai Artifact (tracker, plan page, dashboard, explainer), and before writing any UI, CSS, Tailwind classes, colour, theme, chart or diagram colours or component styling, in any repo.
---

# Styling — always use the design system

**Before writing any UI, styling, or colour, read
[`brignano/design`](https://github.com/brignano/design) — `DESIGN.md` for the
rules, `tokens.css` for the values, `releases/` for what each version
changed.** It is public, versioned, and the single source of truth for
`brignano.io`, `life`, `julia`, `hoststats`, `homelab`, `driftwood` and
anything new. This skill is a short summary of it. If this skill and
`DESIGN.md` disagree, `DESIGN.md` wins. Never invent a palette, pick fonts, or
keep a UI kit's default theme instead.

## Starting a new project

Wire it in from the first commit, not as a later restyle.

1. **Pick the tier.** Tool tier (life, homelab, driftwood: dense, 15px body,
   no decorative motion) is the default with no class. A public marketing surface
   (brignano.io) opts in with `class="tier-marketing"` on `<html>`, which
   unlocks the larger scale and scroll motion. Colour is identical across
   both. If unsure, it is a tool.

2. **Install rather than copy values:**

   ```sh
   npm install @brignano/design
   ```

   That takes the latest 0.x; `npm view @brignano/design version` prints it.
   Keep the caret npm writes. A caret on `0.x` pins the minor (`^0.9.0` takes
   0.9.1 but never 0.10.0), so a new minor release needs an explicit bump in
   every consumer. Read that version's notes in `releases/` before bumping.

   No build step? Use jsDelivr, pinned to the version that command prints
   (the same path serves `components.css`, `templates/` and `icons/`):
   `https://cdn.jsdelivr.net/npm/@brignano/design@<version>/tokens.css`

   A claude.ai Artifact can't do either: its CSP blocks stylesheets from
   every host except Google Fonts. See **claude.ai Artifacts** below.

3. **Import.** Plain CSS:

   ```css
   @import "@brignano/design/tokens.css";
   @import "@brignano/design/components.css";   /* buttons, fields, messages, the voice classes */
   @import "@brignano/design/tokens.chart.css"; /* only if the surface has charts */
   ```

   `components.css` is the shared controls and patterns as plain CSS, in one
   layer (`brignano.components`) that your own unlayered CSS beats without
   `!important` (`DESIGN.md` §14). State
   comes from the attribute that makes it true (`disabled`, `aria-invalid`,
   `aria-current`), never a class. Use a component before writing your own;
   each one's page under `previews/` is its docs (snippet, when to use it,
   when not to, accessibility). **Never a native dropdown:** for any choice
   from a list, reach for the select menu (`.select-menu`, `.select-menu-inline`
   for a toolbar) first; a `<select>` is allowed only as its no-script fallback
   inside a `.field`.

   Tailwind v4 — this order, and use the bridged utilities (`bg-card`,
   `text-ink`, `bg-interactive`, `bg-danger-surface`, …), never the stock
   palette (`blue-600`, `gray-*`, `violet-*`):

   ```css
   @import "tailwindcss";
   @import "@brignano/design/tokens.css";
   @import "@brignano/design/tailwind.css";
   ```

4. **Set the product's mark.** A product with its own mark colour sets it
   once, `<html data-mark="teal">` (or `violet`, `magenta`), and its brand
   glyph, error pages and `.rule` draw in it (`--mark-current`), the same in
   its app as on its product page. With no attribute the mark is the family
   amber, which personal tools share. A product gets its own hue when it gets
   a product page, not before.

5. **Start from a template and the icon set.** Whole-page layouts ship as
   `@brignano/design/templates/<name>.css`, imported after `components.css`:
   `app-shell` (the frame a tool app sits in), `settings`, `error` (404, 500,
   offline), `article`, `changelog` and `legal`. The transactional email is
   `templates/email.html` + `email.txt`, not a stylesheet: fill its colours
   from the tokens with `scripts/email-tokens.mjs`. Icons come only from the package's `icons/`
   (Lucide outlines in `currentColor`, at `@brignano/design/icons/<name>.svg`):
   paste one inline and size it with `.icon-sm`, `.icon` or `.icon-lg`. Need
   one that isn't there? Add it to design from Lucide; don't draw one or pull
   in another set.
   Diagrams and screenshots people have to read open full screen with
   `zoomable(images)` from `@brignano/design/image-viewer.mjs` (0.22.0 or later;
   [live preview](https://design.brignano.io/previews/image-viewer.html)). Try a
   better drawing first, and never write your own viewer.

6. **Load the fonts yourself.** The tokens only name them: Geist (`--sans`)
   and IBM Plex Mono (`--mono`). Use `next/font`, Fontsource or the `geist`
   package, and load Geist as the variable font or include weight 800:
   `.display` and `.stamp` need it. Heavy Geist is the display treatment in
   both tiers. Silkscreen is being retired: `--display` still names it on the
   marketing tier until brignano/design#142 removes it, so only a surface that
   already uses `var(--display)` still loads it.

7. **Set the browser floor** in the consumer's `package.json`, or Lightning CSS
   (Next, Vite, Parcel) lowers `light-dark()` and `data-theme` on an inner
   element stops re-theming that section:

   ```json
   "browserslist": ["chrome >= 123", "edge >= 123", "firefox >= 120", "safari >= 17.5"]
   ```

8. **Theme switching.** No attribute follows the OS. A manual toggle sets
   `data-theme="light"|"dark"`. **Tailwind consumers must set `data-theme`
   alongside `.dark`**, in both the pre-paint script and the toggle — Tailwind
   keys off the class, the tokens key off the attribute (`DESIGN.md` §11):

   ```js
   root.classList.toggle("dark", d);
   root.setAttribute("data-theme", d ? "dark" : "light");
   ```

9. **Before calling it set up:** grep for hex, `rgb(`, `hsl(` and stock
   Tailwind colour utilities (there should be none), look at the page in both
   themes, and note in the README that it uses `@brignano/design`, which tier,
   and its mark if it has one.

## claude.ai Artifacts

Every Artifact Claude builds for Anthony (tracker, plan page, dashboard,
explainer, review page) is on this system, in the tool tier, with no mark
attribute. Run the kit first, then write the page:

```sh
bash "<this skill's directory>/artifact-kit.sh" <scratchpad>/<artifact-name>
```

It puts the latest package's `tokens.css` and `components.css` beside a
starter `index.html` (Geist and IBM Plex Mono from Google Fonts, `--bg`
body, an eyebrow, a theme toggle that sets `data-theme`) and prints the
Artifact `files` map to publish with. Build on the starter: components from
`components.css` (`.card`, `.btn`, `.pill-*`, `.table`, `.stat`, `.msg-*`,
`.num`), values from tokens, page layout as the only local CSS.

- **The design system replaces the artifact-design skill's look, not its
  contract.** Keep its rules for the title, script hosts, phone width, storage
  and size. Skip its palette, font and "define tokens on `:root`" advice:
  `tokens.css` already themes light and dark through `color-scheme` and
  `data-theme`, so the page writes no `:root` colours and no
  `prefers-color-scheme` block of its own.
- **Never hand-copy a subset of tokens into the page.** That is how the Idea
  Ledger sat on 0.1.0 colours, with a caption grey under the contrast floor,
  while the package moved on. Republishing an old artifact? Re-run the kit
  into its folder (it leaves `index.html` alone) and publish the refreshed
  stylesheets with it.
- **Not covered:** Claude Docs and typed Artifacts (Slides, Design) take their
  look from the Artifact type or its design system, not from page CSS.
- Charts in an Artifact use `--chart-1..8` (`tokens.chart.css` from the same
  tarball, published the same way).

## The rules that matter most

- **Never style around a gap.** When an app needs something the system
  lacks (a colour, radius, component, token), file an issue in
  brignano/design, then wait for it or take an exception:
  `/* design-exception: brignano/design#N */` on or above the line. The
  exception expires the day that issue closes. CI enforces this with the
  fleet `design-audit` workflow (`npx @brignano/design audit`); run it locally
  before pushing UI changes.
- **One hue, one meaning.** `--action-*` = you can act on this. `--success` =
  settled/done. `--attention` = this wants you (warning *and* now/next — they
  are the same message at different volumes). `--danger` = something broke.
  `--mark` = identity, and it inks a *graphic* only (a product's glyph, the
  `A|B` monogram, a hero rule), never a control, chip, border or link. A
  product's own mark (`data-mark`) has the same contract **inside an app**:
  buttons and links stay cobalt. **On a product page** (`product-page.css`)
  the mark also fills the one primary button (`--mark-fill`,
  `--mark-fill-hover`, `--mark-fill-pressed` under `--on-mark`) and may wash
  the ground (`--mark-surface`, `data-ground="mark"`); `data-button="ink"`
  keeps that button ink instead (ADR-0017). One or two coloured things per
  tool-tier screen.
- **Each product page has its own look.** The product writes five choices
  (ground, voice, shape, composition, the page does the thing) under **Look**
  in its `BRIEF.md`, no two products alike, registered in `DESIGN.md` §13. The
  look lives in the product's own repo over `product-page.css`, in tokens
  only. A product page may pin `data-theme` only when its look is the theme;
  apps never pin it.
- **Never hardcode a hex outside the tokens.** A literal survives a theme
  change silently. That is how a set of status pills stayed light grey in dark
  mode for months. `tokens.css` is generated from `tokens/*.json` in
  brignano/design: change a value there, never edit `tokens.css`.
- **Three tiers, and which to read** (`DESIGN.md` §12). Primitive
  (`--neutral-300`): read from other tokens only, never from a rule.
  Semantic (`--ink`, `--line`, `--action`, `--success-surface`): read
  anywhere. Component (`--button-radius`, `--card-line`, `--focus-ring`):
  read only from that component.
- **Colour is a surface, not text.** Use the `-surface` / `-line` wash tokens
  behind near-ink text; use the `-ink` step when a state must be a label.
- **Fill and ink are different steps.** Fill a surface with `--action` (hover
  `--action-hover`, pressed `--action-pressed`) under a white `--on-action`
  label, in both themes. Write or draw on a surface with `--action-ink`
  (links, icons, focus). A hovered link takes `--action-ink-hover`, never
  `--action-hover`: in dark that is a
  deep fill, too dark to read as text. A destructive button fills with
  `--danger-fill` (and its `-hover` / `-pressed` steps) under `--on-danger`,
  not with `--danger`, which in dark is a pale rust for reading.
- **Never colour alone** — every state ships with an icon and a word.
- **Controls.** Disabled is neutral (`--disabled`, `--disabled-ink`), never hued.
  Focus is always a visible 2px `--action-ink` outline, 2px offset. A control's own edge is
  `--line-control`.
- **Type.** `--sans` with tabular figures for body and headings; `--mono` for
  data that must read precise (codes, timestamps, stats, eyebrows). No serif.
  Weights are 400 / 500 / 600 (`--weight-regular` / `-medium` / `-semibold`),
  nothing lighter or bolder except the one heavy moment below.
- **The voice** (classes in `components.css`). **One eyebrow per screen:**
  `.eyebrow`, a small uppercase mono label above the screen's heading that
  says where you are; one, not one per card, written in sentence case. **Numbers
  in mono:** any number, date, time or code a person might compare or copy
  takes `.num`. **One heavy moment:** `.display` sets an error code or a
  single headline figure in Geist 800, and `.stamp` sets the `A|B` monogram
  at the same weight, spaced open; at most once a screen. `.rule` is the
  short bar in the mark above a hero heading.
- **Words are part of the interface** (`DESIGN.md` §15): sentence case, a
  button is a verb and its object, errors say what happened and how to fix it.
- **Space and shape.** 4px scale `--space-1…--space-9`. Four radii, by what the thing
  is: `--radius-sm` (6px) chips and pills; `--radius-control` (8px) buttons,
  inputs, selects, the segmented control and menu items; `--radius-card` (12px)
  cards, messages, popovers and code blocks; `--radius-lg` (18px) dialogs
  and hero surfaces. Light mode separates surfaces with hairline + shadow;
  dark mode with lighter surfaces, not borders.
- **Motion is progressive enhancement.** Content is visible without JS or
  animation; reduced motion renders the final state. The tool tier moves
  only when a person asks: an overlay opening or closing, a button press, a
  switch of view (`DESIGN.md` §7).
- **Tokens in JS.** Don't read them with `getPropertyValue` (it returns the
  `light-dark(...)` text). Set `el.style.color = 'var(--chart-1)'`, read
  `getComputedStyle(el).color`, re-read on theme change. Don't wrap tokens in
  `color-mix()` or `light-dark()`.
- **Charts** are the one place restraint does not apply: use `--chart-1..8` in
  fixed order, never cycled, assigned per entity and **per chart**. Legend for
  2+ series; never a dual-axis chart.
- **Diagrams are not charts** (`DESIGN.md` §9). Nodes stay neutral; type is an
  icon and a label, never a hue. Colour is only for health (`--danger` down,
  `--attention` degraded, healthy is worded but uncoloured) and for what a
  change did: `--diff-added`, `--diff-changed`, `--diff-removed`, always with
  `+ added` / `~ changed` / `− removed`. A standalone export (Mermaid, SVG)
  uses the light theme's values, resolved from `tokens.css`, never typed in.
- **Accessibility floor.** Body text ≥ 4.5:1, UI marks ≥ 3:1, touch targets
  ≥ 44px on coarse pointers.

If a project genuinely needs something the system lacks, add it to
`brignano/design` (`npm run check` must pass) and bump the pin — do not invent
a local value.
