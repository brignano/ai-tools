# 0009: No public site without the launch checklist

Status: accepted
Date: 2026-12-17
From: #140

## Context
standby.brignano.io went public with no favicon, no iPhone icon, no share
image and no Open Graph tags. Links shared in iMessage and Teams showed a blank
box, and the tab had the browser's default icon. Nothing in the fleet standard
required these, so nothing caught it. Anthony asked that it never happen again.

## Decision
- Every public site meets the "Public site launch checklist" in
  `fleet/README.md`: its own mark, a favicon set, an iPhone icon, a manifest, a
  1200x630 share image with og/twitter tags, a title and description, a
  canonical URL, robots.txt and sitemap.xml.
- CI enforces it: the reusable `ui-check` workflow gains `public: true`, which
  runs `fleet/ui-check/launch.mjs` and fails on anything missing.
- The reviewer returns `CHANGES` on a PR that makes a site public without a
  passing launch check and the share image, app icon and header shown in the PR.

## Consequences
- A launch takes about an hour more: drawing a mark and rendering the images.
  brignano/standby `scripts/make-icons.mjs` is the template to copy.
- Existing public sites aren't backfilled by this ADR. Each one that fails the
  check gets an issue in its own repo when it next adds `public: true`.
