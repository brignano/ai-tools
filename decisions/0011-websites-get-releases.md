# 0011: Websites get releases, with pictures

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
- Major is a new look or home page, minor is something new to see or do, patch
  is fixes only.
- A repo that also ships a package keeps one version: site pictures go on the
  product's next release.
- Anthony still approves each one ("publish X").

## Consequences

- The releases page of each site is its visual history.
- Pictures can be deleted with the release, and nothing grows the repo.
- Going back means checking out the tag; hosted data (live numbers, feeds) is
  not part of the snapshot.
