# Threads create repos, change settings and deploy

Status: accepted (on merge of the PR for #138)
Issue: #138
ADR: [0008](../decisions/0008-threads-own-repo-setup-and-deploys.md)

## Why

Standing up brignano/standby needed Anthony at a computer four times: to
create the repo, to make its first commit, to set its description and website,
and for every Cloudflare step (Workers Builds, secrets, Access, DNS). He wants
a thread to go from idea to a deployed app with him only checking the result.

## What actually blocks a cloud thread (checked 2026-12-16)

| Step | What happens today | Cause |
|---|---|---|
| Create a private repo | Works: `gh api user/repos -F private=true -F auto_init=true`, when Anthony asked for the repo | Cloud GitHub proxy allows it only for private repos and only on his ask; the Standby attempt got 403 |
| Create a public repo, or make one public | Refused | Cloud GitHub proxy |
| Description, website, topics, merge settings, visibility | "Repository settings writes are not permitted through this proxy" | Cloud GitHub proxy (the token itself has admin) |
| First commit to an empty repo's `main` | Blocked | The fleet guard (`fleet/plugin/guard.py`), not GitHub |
| Dispatch a workflow | Works (tested on `fleet-labels`, dry run) | |
| Branch protection and rulesets | Not available on private repos on the free plan | GitHub plan; nothing to do |
| Any Cloudflare API call | `api.cloudflare.com` refused | The cloud environment's network allowlist, and no token |
| KV, R2, D1 create, Worker reads | Work | The Cloudflare Developer Platform connector (deprecated, limited to those) |
| Full Cloudflare API connector | Connected on his claude.ai account, but its tools didn't load in this thread | Unknown; the token below doesn't depend on it |
| Merging | Works, but held by rule | Fleet rule: "merge it" or merge.yml (kept) |

## The smallest grant for each

1. **Repo settings → a dispatch workflow.** `repo-settings` in ai-tools
   creates a repo (private, README on `main`) and sets description, website,
   topics and the fleet merge settings, using a
   fine-grained token `REPO_ADMIN_TOKEN`. The token lives in an Actions
   environment, `repo-admin`, that only `main` can deploy to, so a workflow on
   a PR branch can't read it, and it never enters a session. The workflow
   never deletes, archives, renames, transfers or changes an existing repo's
   visibility (one-way on GitHub), and
   writes before/after to the job summary. ai-tools is public, so its runs
   are free.
2. **First commit → nothing to push.** Repos are created with `auto_init`, so
   `main` exists from the start and all work goes through PRs. The guard also
   lets through the first push to a remote that has no branches at all, for a
   repo created some other way. Every other push to `main` stays blocked.
3. **Cloudflare → a scoped API token as a network secret.** Anthony makes one
   user API token (the Workers Builds API refuses account-owned tokens) and adds it
   in the Build cloud environment as a network secret for `api.cloudflare.com`,
   and allows that host. The proxy adds the token to requests, so no session
   ever sees it. Threads then do the dashboard steps through the API: Workers
   Builds repo connection, Worker secrets, Access applications and policies,
   DNS, custom domains, KV. Deploys still happen by Workers Builds on merge.
4. **Fallback: Remote Control on CT 100.** If either grant is missing or
   revoked, a thread starts Remote Control on "docker (homelab)" and runs `gh`
   or `wrangler` there with a token in a root-only file. Slower, needs his tap,
   and the box's own safety check may refuse some steps, so it isn't the main
   path.

## Rule audit

Keep = it earns its cost. Loosen = keep the point, drop the stop. Drop = gone.

| Rule | Verdict | Why |
|---|---|---|
| Merge only on "merge it" or merge.yml `auto`; agents never edit merge.yml | **Keep** | His guardrail. "Merge it" from the phone is one line, and the gates make it work first time. |
| Ideas move to `building/` only with his yes | **Keep** | His guardrail; it's what decides where effort goes. |
| Never push to `main` | **Loosen** | Allow the first push to a brand-new empty repo. Everything else still goes through a PR, which is where CI, previews and the reviewer run. |
| Cloud sessions can't change repo settings or push tags: hand him the text | **Drop** | Replaced by the `repo-settings` workflow. Tags stay with releases ("publish X"). |
| New repo checklist: he adds the repo to the Build project | **Loosen** | The thread posts the add-repo card itself; he taps once. |
| Cloudflare dashboard steps are his (hosting skill, repo AGENTS.md) | **Drop** | Threads do them through the API once the token is set. Making a site public (an Access bypass) still needs his yes. |
| Making a repo public | **Keep, as his own step** | Outward-facing and can't really be undone once cloned or indexed. The cloud proxy refuses it on purpose, so the workflow refuses it too; the thread gives him the settings link and he taps once. |
| Size M: proposal-only PR, then stop for a Design review | **Loosen** | Proposal and build go up together; he reviews both at merge. The thread stops first only for a choice that changes his goal, costs money, or can't be undone. Matches how threads have worked since 2026-11-23. |
| A builder never decides what Decisions leaves open | **Loosen** | The thread makes reversible calls on its own recommendation and lists them under "Decisions made in this PR". Same three exceptions as above. |
| Wireframes before substantial UI | **Loosen** | Keep for live products. A brand-new repo that hasn't launched can show a private preview deploy instead of a separate wireframe. |
| Homelab deploys: hand him an `hl-ssh` line | **Drop** | Out of date. Auto-deploy covers most merges; threads run `/deploy` through Remote Control on CT 100 for the rest. |
| Work for another repo: file an issue, don't do it | **Loosen** | If it blocks the thread's own work and is size S, the thread does it too, as that repo's own issue and PR. |
| Codex trial bookkeeping (`## Builder` line) | **Drop** | The one-month trial ended 2026-12-03. Codex stays an option when the Claude limit is low. |
| Never touch secrets or `.env`; never widen your own permissions | **Keep** | The new tokens are granted by him, once, and never pass through a session. |
| One thread per issue or PR, titled `repo#N` | **Keep** | Keeps each thread's context small and findable. |
| Claim with `agent:working` | **Keep** | One label and a comment; stops two threads building the same thing. |
| Issues are specs; labels only from labels.yml; P1 at most 2 | **Keep** | Cheap, and it's what the Work page and "what's next" read. |
| Reviewer subagent, CI green, UX gate screenshots | **Keep** | Run by the thread with no stop; they're why "merge it" is safe from a phone. |
| Previews stay private | **Keep** | A public preview leaks unreleased work; the Access PIN is one tap. |
| No version bumps or releases without "publish X" | **Keep** | Releases reach users; they're batched on purpose. |
| ADRs, proposals, architecture model, docs in sync | **Keep** | Each new session only knows what the repo says. New repos need only README and AGENTS.md until they deploy more than one part. |
| Leads standard, fleet memory, Asking Anthony format | **Keep** | Working as intended. |
| Personal topics never in GitHub | **Keep** | ai-tools and other repos are public. |

## Anthony's one-time steps

1. **GitHub token.** github.com → Settings → Developer settings → Fine-grained
   tokens → Generate. Name `fleet-repo-admin`, 1 year, Repository access: All
   repositories. Permissions: Administration read and write, Contents read
   and write. Then ai-tools → Settings → Environments → New environment
   `repo-admin` → Deployment branches and tags: Selected branches → add
   `main` → Add environment secret `REPO_ADMIN_TOKEN`.
2. **Cloudflare token.** dash.cloudflare.com → My Profile → API Tokens →
   Create Token → Create Custom Token. Name `claude-threads`. Account
   permissions: Workers Scripts Edit, Workers KV Storage Edit, Workers R2
   Storage Edit, D1 Edit, Workers Builds Configuration Edit, Access: Apps and
   Policies Edit, Account Settings Read. Zone permissions, brignano.io only:
   DNS Edit, Workers Routes Edit. TTL 1 year. Don't paste it anywhere but
   step 3.
3. **Cloud environment.** claude.ai → Build project settings → Cloud
   environment → gear. Add `api.cloudflare.com` under Allowed domains, and add
   the Cloudflare token as a Network secret for that host. New threads pick
   it up.

## Cost

$0. One workflow run per settings change on a public repo (free minutes), two
tokens to renew yearly.
