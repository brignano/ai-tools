#!/usr/bin/env python3
"""Create a repo and apply its settings, for the `repo-settings` workflow.

Cloud threads can't write repo settings (the cloud GitHub proxy refuses them),
but they can dispatch a workflow. So a thread dispatches `repo-settings` with
inputs, and this script applies them with REPO_ADMIN_TOKEN. See fleet/README.md,
"Repos, settings and deploys".

Inputs come from the environment (never interpolated into shell):
  OWNER, REPO, CREATE (true/false), DESCRIPTION, HOMEPAGE, TOPICS (comma list),
  GH_TOKEN.

It never deletes, archives, renames or transfers a repo, and never changes an
existing repo's visibility (one-way on GitHub; Anthony's own step). New repos
are created private. Every run also applies
the fleet merge settings: merge commits only, delete branches on merge. On a
public repo it also turns on GitHub's secret scanning and push protection.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"
NAME = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
MERGE_SETTINGS = {
    "allow_merge_commit": True,
    "allow_squash_merge": False,
    "allow_rebase_merge": False,
    "delete_branch_on_merge": True,
}


# Free on public repos: GitHub finds known keys and refuses pushes that hold one.
SECRET_CHECKS = ("secret_scanning", "secret_scanning_push_protection")


class Refused(Exception):
    pass


def read_inputs(env):
    repo = (env.get("REPO") or "").strip()
    if not NAME.match(repo) or repo in (".", ".."):
        raise Refused(f"`{repo}` is not a repo name (letters, digits, . _ - only, no owner).")
    if (env.get("VISIBILITY") or "").strip():
        raise Refused("changing a repo's visibility is Anthony's own step, in the repo's settings.")
    topics = [t.strip().lower() for t in (env.get("TOPICS") or "").split(",") if t.strip()]
    for t in topics:
        if not re.match(r"^[a-z0-9][a-z0-9-]{0,49}$", t):
            raise Refused(f"topic `{t}` must be lowercase letters, digits and hyphens.")
    homepage = (env.get("HOMEPAGE") or "").strip()
    if homepage and not homepage.startswith("https://"):
        raise Refused("homepage must start with https://")
    return {
        "owner": (env.get("OWNER") or "brignano").strip(),
        "repo": repo,
        "create": (env.get("CREATE") or "").strip().lower() == "true",
        "description": (env.get("DESCRIPTION") or "").strip(),
        "homepage": homepage,
        "topics": topics,
    }


def plan(current, inp):
    """The PATCH body that moves `current` (the repo as GitHub returns it) to
    what `inp` asks for. Empty inputs leave a field as it is."""
    want = dict(MERGE_SETTINGS)
    if inp["description"]:
        want["description"] = inp["description"]
    if inp["homepage"]:
        want["homepage"] = inp["homepage"]
    body = {k: v for k, v in want.items() if current.get(k) != v}
    if current.get("private") is False:
        have = current.get("security_and_analysis") or {}
        off = [k for k in SECRET_CHECKS if (have.get(k) or {}).get("status") != "enabled"]
        if off:
            body["security_and_analysis"] = {k: {"status": "enabled"} for k in off}
    return body


def call(method, path, token, body=None):
    req = urllib.request.Request(
        API + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"message": raw.decode(errors="replace")}


def run(env, api=call):
    inp = read_inputs(env)
    token = env.get("GH_TOKEN") or ""
    if not token:
        raise Refused("REPO_ADMIN_TOKEN is not set. See fleet/README.md, \"Repos, settings and deploys\".")
    full = f"{inp['owner']}/{inp['repo']}"
    lines = [f"## repo-settings: {full}", ""]

    status, current = api("GET", f"/repos/{full}", token)
    if status == 404:
        if not inp["create"]:
            raise Refused(f"{full} doesn't exist. Dispatch again with create: true to make it.")
        status, current = api("POST", "/user/repos", token, {
            "name": inp["repo"], "private": True, "auto_init": True,
        })
        if status != 201:
            raise Refused(f"creating {full} failed ({status}): {current.get('message')}")
        lines.append(f"- Created {full} (private, README on `main`).")
    elif status != 200:
        raise Refused(f"reading {full} failed ({status}): {current.get('message')}")
    if current.get("archived"):
        raise Refused(f"{full} is archived; unarchive it by hand first.")

    patch = plan(current, inp)
    if patch:
        status, after = api("PATCH", f"/repos/{full}", token, patch)
        if status != 200:
            raise Refused(f"updating {full} failed ({status}): {after.get('message')}")
        for k, v in patch.items():
            lines.append(f"- `{k}`: {json.dumps(current.get(k))} → {json.dumps(v)}")
    if inp["topics"]:
        have = sorted(current.get("topics") or [])
        if have != sorted(inp["topics"]):
            status, out = api("PUT", f"/repos/{full}/topics", token, {"names": inp["topics"]})
            if status != 200:
                raise Refused(f"setting topics failed ({status}): {out.get('message')}")
            lines.append(f"- `topics`: {have} → {sorted(inp['topics'])}")
    if len(lines) == 2:
        lines.append("- Nothing to change.")
    return "\n".join(lines) + "\n"


def main():
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    try:
        out = run(os.environ)
        code = 0
    except Refused as e:
        out = f"## repo-settings refused\n\n{e}\n"
        code = 1
    print(out)
    if summary:
        with open(summary, "a") as f:
            f.write(out)
    sys.exit(code)


if __name__ == "__main__":
    main()
