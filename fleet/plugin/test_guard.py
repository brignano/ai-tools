#!/usr/bin/env python3
"""Table test for guard.py. Run: python3 fleet/plugin/test_guard.py (build.sh runs it)."""
import json
import os
import subprocess
import sys
import tempfile

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard.py")


def repo(branch):
    d = tempfile.mkdtemp()
    subprocess.run(["git", "init", "-q", "-b", branch, d], check=True)
    return d


def rc(payload):
    p = subprocess.run([sys.executable, GUARD], input=payload, capture_output=True, text=True)
    return p.returncode


def bash(cmd, cwd):
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd})


def edit(path, tool="Edit"):
    return json.dumps({"tool_name": tool, "tool_input": {"file_path": path}})


def with_remote(populated):
    """A main-branch repo whose origin is a local bare repo, empty or not."""
    d = repo("main")
    bare = tempfile.mkdtemp()
    subprocess.run(["git", "init", "-q", "--bare", bare], check=True)
    subprocess.run(["git", "-C", d, "remote", "add", "origin", bare], check=True)
    if populated:
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        subprocess.run(["git", "-C", d, "commit", "-q", "--allow-empty", "-m", "x"], check=True, env=env)
        subprocess.run(["git", "-C", d, "push", "-q", "origin", "main"], check=True, capture_output=True)
    return d


def leaky(line, name="notes.md", commit=True):
    """A clone of o/public or o/private with one line that main doesn't have."""
    d = repo("feat")
    g = ["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*g, "commit", "-q", "--allow-empty", "-m", "init"], check=True)
    subprocess.run([*g, "remote", "add", "origin", "https://github.com/o/public"], check=True)
    subprocess.run([*g, "update-ref", "refs/remotes/origin/main", "HEAD"], check=True)
    with open(os.path.join(d, name), "w") as f:
        f.write(line + "\n")
    if commit:
        subprocess.run([*g, "add", "-A"], check=True)
        subprocess.run([*g, "commit", "-q", "-m", "x"], check=True)
    return d


# A stand-in for gh: o/public is public, everything else is private.
FAKE = tempfile.mkdtemp()
with open(os.path.join(FAKE, "gh"), "w") as f:
    f.write('#!/bin/sh\ncase "$2" in repos/o/public) echo false;; *) echo true;; esac\n')
os.chmod(os.path.join(FAKE, "gh"), 0o755)
os.environ["PATH"] = FAKE + os.pathsep + os.environ["PATH"]

# Split so this file, which is public, never holds one itself.
MAIL, PHONE, KEY = "someone@" + "gmail.com", "(203) " + "456-7890", "gh" + "p_" + "a" * 36
BODY = os.path.join(FAKE, "body.md")
with open(BODY, "w") as f:
    f.write(f"Call {PHONE}\n")
PLUS = "+1 203" + " 456 7890"
SLUG = "task-queue-worker-implementation disk-usage-monitoring-dashboard"
clean, public = leaky("nothing to see"), leaky(MAIL)
proxied = leaky("nothing to see")
subprocess.run(["git", "-C", proxied, "remote", "set-url", "origin", "http://x@127.0.0.1:1/git/o/public"], check=True)
private = leaky(MAIL)
subprocess.run(["git", "-C", private, "remote", "set-url", "origin", "https://github.com/o/private"], check=True)

main, feat = repo("main"), repo("feat")
empty_remote, used_remote = with_remote(False), with_remote(True)
CASES = [
    # (payload, expected exit code)
    (bash("git push origin main", feat), 2),
    (bash("git push origin +HEAD:refs/heads/master", feat), 2),
    (bash(f"git -C {main} push --force origin HEAD:main", feat), 2),
    (bash("git push", main), 2),
    (bash("git push -u origin HEAD", main), 2),
    (bash("git push origin @", main), 2),
    (bash("git push origin 2>&1", main), 2),
    (bash("git push 2>&1 | tail -2", main), 2),
    (bash("git push -u origin feat > /tmp/log 2>&1", feat), 0),
    # First push to a brand-new repo with no branches yet is allowed
    (bash("git push -u origin main", empty_remote), 0),
    (bash("git push", empty_remote), 0),
    (bash("git push -u origin main", used_remote), 2),
    (bash("git push --force origin HEAD:main", used_remote), 2),
    (bash(f"cd {main} && git push", feat), 2),
    (bash("git push -u origin feat", feat), 0),
    (bash("git push", feat), 0),
    (bash("git push origin HEAD", feat), 0),
    (bash("git stash push -m wip", main), 0),
    (bash("git log --grep push", main), 0),
    (bash("git commit -m push", main), 0),
    (bash("git log --oneline | grep push", main), 0),
    (bash("echo hi > .env", feat), 2),
    (bash("echo x | tee .env.local", feat), 2),
    (bash("echo x > .env.example", feat), 0),
    (edit("/r/.env.local", "Write"), 2),
    (edit("/r/.env"), 2),
    (edit("/r/.env.example"), 0),
    (edit("/r/src/env.ts"), 0),
    # Nothing private goes to a public repo
    (bash("git push -u origin feat", leaky(MAIL)), 2),
    (bash("git push -u origin feat", leaky(PHONE)), 2),
    (bash("git push -u origin feat", leaky(KEY)), 2),
    (bash("git add -A && git commit -qm x && git push origin feat", leaky(MAIL, commit=False)), 2),
    (bash(f"git -C {leaky(MAIL)} push origin feat", feat), 2),
    (bash("git push -u origin feat", private), 0),
    (bash("git push -u origin feat", leaky("me@example.com, hi@brignano.io, 203-555-0142")), 0),
    (bash("git push -u origin feat", leaky("M548.239 1118 546.239 2026-12-28 100.200.3000")), 0),
    (bash("git push -u origin feat", leaky(PHONE, "logo.svg")), 0),
    (bash(f"gh api repos/o/public/issues -f title=x -f body='{MAIL}'", feat), 2),
    (bash(f"gh api repos/o/public/pulls -f title=x -F body=@{BODY}", feat), 2),
    (bash(f"gh issue create --repo o/public --body '{KEY}'", feat), 2),
    (bash(f"gh api repos/o/private/issues -f title=x -f body='{MAIL}'", feat), 0),
    (bash(f"gh api repos/o/public/issues | grep {MAIL}", feat), 0),
    *[(bash("git push origin feat", leaky(text)), want) for text, want in [
        (f"Call {PHONE}.", 2), (f"1-{PHONE[1:4]}-{PHONE[6:]}", 2), (PLUS, 2), (PLUS.replace(" ", ""), 2),
        ("sk-" + "ant-api03-" + "a" * 30, 2), (SLUG, 0)]],
    # Wherever the push happens
    *[(bash(cmd, feat), 2) for cmd in [
        f"set -e; cd {public} && git push", f'cd "{public}" && git push', f"cd {private} && git push; cd {public} && git push",
        f"git -C {private} push; git -C {public} push", f"git -c a.b=c -C {public} push",
        f"for d in {private} {public}; do git -C $d push; done",
        f"D={public}; cd $D; git push"]],
    (bash(f"cd {os.path.dirname(public)} && cd {os.path.basename(public)} && git push", feat), 2),
    (bash("git push origin --delete old", public), 0),
    (bash("git push origin :old", public), 0),
    (bash(f"git log --author={MAIL} | tail; git push origin feat", clean), 0),
    (bash(f"git commit --allow-empty -m 'ask {MAIL}' && git push", clean), 2),
    # Whichever repo and file the post uses
    *[(bash(cmd, feat), 2) for cmd in [
        f'gh api repos/o/public/pulls -f title=x -F body=@"{BODY}"', f'gh issue create -R o/public --body-file "{BODY}"',
        f"gh pr create -R o/public -F {BODY}", f"F={BODY}; gh api repos/o/public/pulls -F body=@$F",
        f'gh api repos/o/public/issues -f body="$(cat {BODY})"',
        f"cat > /tmp/not-there.md <<E\n{MAIL}\nE\ngh api repos/o/public/issues -F body=@/tmp/not-there.md",
        f"for r in public private; do gh api repos/o/$r/issues -f body={MAIL}; done",
        f"for r in o/private o/public; do gh api repos/$r/issues -f body={MAIL}; done",
        f"gh issue close 3 -R o/public -c '{MAIL}'", f"gh -R o/public issue create -b '{MAIL}'",
        f"gh repo edit o/public --description '{MAIL}'"]],
    (bash(f"gh pr create --body '{MAIL}'", proxied), 2),
    (bash(f"gh api repos/o/private/issues -f body='{MAIL} see github.com/o/public/issues/3'", feat), 0),
    (bash(f"gh api repos/o/public/issues --jq .x; gh api repos/o/private/issues -f body='{MAIL}'", feat), 0),
    (bash(f"gh api repos/o/private/issues -f body='{MAIL}'; gh api repos/o/public/issues -f body=fine", feat), 0),
    # Work in a private repo, from a session that started in a public clone
    *[(bash(cmd, clean), 0) for cmd in [
        f"cd {private} && git commit -m 'call {PHONE}' && git push origin feat",
        f"git -C {private} commit -m 'call {PHONE}' && git -C {private} push origin feat",
        f"cd {private}\ngit commit -F - <<EOF\nask {MAIL}\nEOF\ngit push",
        f"cd {private} && gh pr create --title x --body 'call {PHONE}'"]],
    (bash(f"git -C {private} push", public), 0),
    (bash("git stash push -m x", public), 0),
    (bash(f"cat > /tmp/n.md <<E\nthen cd {private} and git push\nE\ngit push", public), 2),
    (bash("cat > /tmp/n.md <<E\nthen git push it\nE\nls", public), 0),
    (bash(f"cat > /tmp/a.md <<E\n{MAIL}\nE\ngh api repos/o/private/issues -F body=@/tmp/a.md\n"
          "cat > /tmp/b.md <<E\nfine\nE\ngh api repos/o/public/issues -F body=@/tmp/b.md", feat), 0),
    (bash(f"cd {public} && git commit --allow-empty -m x; cd {private} && git push", feat), 0),
    (bash("git push", leaky("a" * 200_000 + " fine")), 0),
    (bash("git push", leaky("a" * 200_000 + " " + MAIL)), 2),
    ("garbage", 0),
    (json.dumps({"tool_name": "Bash", "tool_input": {"command": None}}), 0),
    (json.dumps({"tool_name": "Bash"}), 0),
]

failed = 0
for payload, want in CASES:
    got = rc(payload)
    if got != want:
        failed += 1
        print(f"FAIL want {want} got {got}: {payload}")
print(f"guard: {len(CASES) - failed}/{len(CASES)} passed")
sys.exit(1 if failed else 0)
