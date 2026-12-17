# 0008: Threads set up repos and deploy; Anthony validates

Status: accepted
Date: 2026-12-16
From: [proposal](../proposals/agentic-repos-and-deploys.md), #138
Amends: [0003](0003-design-review-before-build.md), [0004](0004-codex-builder-trial.md), [0005](0005-wireframes-before-substantial-ui.md), [0007](0007-one-build-project.md)

## Context
Standing up brignano/standby needed Anthony at a computer for repo creation,
the first commit, repo settings and every Cloudflare step. The causes were the
cloud GitHub proxy (refuses settings writes and public repos), the fleet guard
(blocked the first push), and no Cloudflare access from cloud sessions. Some
fleet rules also made threads stop where a decision was reversible.

## Decision
- Repo creation and settings go through the `repo-settings` dispatch workflow
  with a fine-grained admin token kept in an Actions environment only `main`
  can use. It never changes an existing repo's visibility; that stays Anthony's step. New repos start
  with a README on `main`; the guard allows only the first push to an empty
  remote.
- Cloudflare steps go through the API with a scoped user token stored as a
  cloud-environment network secret. Remote Control on CT 100 is the fallback.
- Threads make reversible calls themselves and list them in the PR. They stop
  only for a choice that changes his goal, costs money, or can't be undone
  (making a site public included).
- Size M proposal and build go up together (amends 0003 and 0007). A new repo
  that hasn't launched may show a private preview instead of a separate
  wireframe (amends 0005).
- The Codex trial ended 2026-12-03; Codex stays optional with no
  `## Builder` line (amends 0004).
- Kept: merge only on "merge it" or merge.yml; nothing moves to ideas
  `building/` without his yes; releases only on "publish X".

## Consequences
- A thread can take an idea from new repo to deployed preview with no steps
  from him beyond the merge.
- Two tokens to renew yearly. A leaked admin token could change any repo's
  settings, which is why it sits in a `main`-only environment and the
  workflow refuses deletes, transfers and visibility changes.
- Fewer design stops means a wrong call is found at PR review, not before the
  build. Reversible by design; the PR lists every call made.
