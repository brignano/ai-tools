# 0010: Ideas stay in the private ideas repo

Status: accepted
Date: 2026-12-27
From: #183

## Context

Since 2026-12-16 the fleet standard sent an idea with no repo yet to an
ai-tools issue labeled `idea`. ai-tools is public, so those ideas were too.
Anthony expects ideas to be private.

## Decision

- Ideas with no repo yet live in `brignano/ideas`, which is private, as an
  issue or a brief. This replaces the ai-tools `idea` label.
- New products, pricing and plans to charge go there as well when the repo they
  belong to is public.
- Ordinary features and fixes stay as issues in the repo that owns the code.
- Public repos refer to an idea by number only.

## Consequences

- The Work page doesn't show ideas; the private Ideas page does, from the
  briefs in `brignano/ideas`.
- Text already published can't be fully recalled: GitHub keeps edit history on
  public issues, and copies made by others are out of reach. Checking before
  filing is the only real protection.
