# 0011: Nothing private in a public repo, checked before it is posted

Status: accepted
Date: 2026-12-28
From: #202

## Context

Several of the build repos are public. The rules against posting private things
were spread over the standard, and only pushes to main and `.env` writes were
enforced. Anthony asked for something that makes sure it doesn't happen.
Deleting later doesn't help: GitHub keeps edits and old commits.

## Decision

- One rule, "Public repos" in the fleet standard, repeated in the essentials
  every session loads.
- The plugin's guard stops a push or a `gh` write to a public repo that holds a
  key, a personal email address or a phone number, before it leaves the machine.
- `repo-settings` turns on GitHub's secret scanning and push protection for every
  public repo. Both are free there.
- Names, health, money and plans can't be matched by a pattern, and a list of
  them would itself be public. The rule and the reviewer cover those.

## Consequences

- The guard only sees Claude sessions with the plugin, and commands it can read.
  It follows `cd`, `-C`, simple loops, variables and body files, not everything a
  shell can do, and a script that posts to GitHub by itself isn't checked. GitHub's own check still
  stops known keys there.
- A real public number or address gets blocked too, and needs Anthony.
- No CI scan: it would run after the text is already public.
