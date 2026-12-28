#!/usr/bin/env python3
"""Tests for repo_settings.py. Run: python3 fleet/test_repo_settings.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import repo_settings as rs  # noqa: E402

FAILS = []


def check(name, cond):
    if not cond:
        FAILS.append(name)


def refused(env):
    try:
        rs.read_inputs(env)
    except rs.Refused:
        return True
    return False


class FakeAPI:
    def __init__(self, repo=None):
        self.repo = repo
        self.calls = []

    def __call__(self, method, path, token, body=None):
        self.calls.append((method, path, body))
        if method == "GET":
            return (200, dict(self.repo)) if self.repo else (404, {"message": "Not Found"})
        if method == "POST":
            self.repo = {"name": body["name"], "private": True, "topics": []}
            return 201, dict(self.repo)
        if method == "PATCH":
            self.repo.update(body)
            return 200, dict(self.repo)
        if method == "PUT":
            return 200, {"names": body["names"]}
        return 500, {}


BASE = {"OWNER": "brignano", "GH_TOKEN": "t"}

# Input checks
check("bad name", refused({"REPO": "brignano/x"}))
check("dot name", refused({"REPO": ".."}))
check("public refused", refused({"REPO": "x", "VISIBILITY": "public"}))
check("private refused", refused({"REPO": "x", "VISIBILITY": "private"}))
check("bad topic", refused({"REPO": "x", "TOPICS": "Has Space"}))
check("ok input", not refused({"REPO": "standby", "TOPICS": "terraform, failover"}))

# plan(): only what differs, merge settings always enforced
cur = {"description": "same", "private": True, **rs.MERGE_SETTINGS}
inp = rs.read_inputs({"REPO": "x", "DESCRIPTION": "same"})
check("no-op plan", rs.plan(cur, inp) == {})
on = {"status": "enabled"}
check("public repo gets secret checks", rs.plan({**cur, "private": False}, inp) == {
    "security_and_analysis": {k: on for k in rs.SECRET_CHECKS}})
check("secret checks already on", rs.plan({**cur, "private": False, "security_and_analysis": {
    k: on for k in rs.SECRET_CHECKS}}, inp) == {})
inp = rs.read_inputs({"REPO": "x", "HOMEPAGE": "https://x.brignano.io"})
check("homepage only", rs.plan(cur, inp) == {"homepage": "https://x.brignano.io"})
check("visibility never patched", "private" not in rs.plan({**cur, "private": False}, rs.read_inputs({"REPO": "x"})))
check("squash turned off", rs.plan({"allow_squash_merge": True}, rs.read_inputs({"REPO": "x"}))["allow_squash_merge"] is False)
check("http homepage refused", refused({"REPO": "x", "HOMEPAGE": "http://x"}))
api = FakeAPI()
try:
    rs.run({**BASE, "REPO": "new", "CREATE": "true", "HOMEPAGE": "http://x"}, api=api)
    check("http homepage run refused", False)
except rs.Refused:
    check("http homepage makes no repo", not api.calls)

# run(): missing repo without create is refused
try:
    rs.run({**BASE, "REPO": "new"}, api=FakeAPI())
    check("missing without create", False)
except rs.Refused:
    pass

# run(): create makes it private with a README, then sets the rest
api = FakeAPI()
out = rs.run({**BASE, "REPO": "new", "CREATE": "true", "DESCRIPTION": "A thing.", "TOPICS": "a,b"}, api=api)
post = [c for c in api.calls if c[0] == "POST"][0]
check("created private", post[2]["private"] is True and post[2]["auto_init"] is True)
check("description set", api.repo.get("description") == "A thing.")
check("topics put", any(c[0] == "PUT" for c in api.calls))
check("summary says created", "Created brignano/new" in out)

# run(): never DELETE, and archived repos are refused
check("no delete", all(c[0] != "DELETE" for c in api.calls))
try:
    rs.run({**BASE, "REPO": "old"}, api=FakeAPI({"name": "old", "archived": True}))
    check("archived refused", False)
except rs.Refused:
    pass

# run(): no token
try:
    rs.run({"REPO": "x"}, api=FakeAPI({"name": "x"}))
    check("no token refused", False)
except rs.Refused:
    pass

if FAILS:
    print("FAILED:", ", ".join(FAILS))
    sys.exit(1)
print("repo_settings: all checks passed")
