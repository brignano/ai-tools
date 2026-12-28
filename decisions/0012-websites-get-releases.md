# 0012: Websites get releases, with pictures

Status: accepted
Date: 2026-12-28
From: #201

## Context

Releases covered things people install. Sites that deploy on merge were told
not to version, so brignano.io went from August to December without a release,
through a new logo, a new look and several new pages. Git kept the code, but
finding a past version meant guessing a commit, and nothing showed how it looked.

## Decision

- A website gets a GitHub release when a visible batch of work is done, and
  always before a new home page or look replaces the old one.
- The release has a version, a description of what the site does now, and phone
  and desktop pictures attached to the release, not committed.
- Every product and site stays on 0.x until people other than Anthony rely on
  it. 1.0.0 marks those first real users. After that a major is a real step up
  in what it does, or a breaking package change.
- Minor is something new or redesigned, patch is fixes only. Repos already past
  1.0 keep counting up.
- A repo that also ships a package keeps one version: site pictures go on the
  product's next release.
- Anthony still approves each one ("publish X").

## Consequences

- The releases page of each site is its visual history.
- Pictures can be deleted with the release, and nothing grows the repo.
- Going back means checking out the tag; hosted data (live numbers, feeds) is
  not part of the snapshot.
