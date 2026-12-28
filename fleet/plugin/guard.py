#!/usr/bin/env python3
"""PreToolUse guard of the fleet plugin: enforces three hard rules from
fleet/README.md ("Hard rules for every agent") so they hold without anyone
having to remember them.

- Never push to the default branch (main or master), including force pushes.
  One exception: the first push to a brand-new repo whose remote has no
  branches yet (nothing to open a PR against).
- Never write secrets files (.env, .env.local, ...; .env.example and other
  templates are fine).
- Nothing private goes to a public repo ("Public repos" there): a push, or a
  `gh` write, to a public repo is blocked when it holds a key, a personal email
  address or a phone number. Names, health and money can't be spotted by a
  pattern, and listing them here would publish them; those stay a rule.

Exit 2 blocks the tool call and shows stderr to the model. Anything this script
can't parse is allowed: it must never break a session.
"""
import json
import os
import re
import shlex
import subprocess
import sys

DEFAULT = {"main", "master"}
TEMPLATE = re.compile(r"\.(example|sample|template|dist)$")


def block(msg):
    print(f"Blocked by the fleet plugin: {msg}", file=sys.stderr)
    sys.exit(2)


def is_secret_file(path):
    name = os.path.basename(path or "")
    return (name == ".env" or name.startswith(".env.")) and not TEMPLATE.search(name)


def current_branch(cwd):
    try:
        out = subprocess.run(["git", "-C", cwd or ".", "symbolic-ref", "--short", "-q", "HEAD"],
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip()
    except Exception:
        return ""


def remote_is_empty(cwd, remote):
    """True only when `git ls-remote --heads` succeeds and lists no branches:
    a brand-new repo with nothing to open a PR against. Any error is False."""
    try:
        out = subprocess.run(["git", "-C", cwd or ".", "ls-remote", "--heads", remote],
                             capture_output=True, text=True, timeout=15,
                             env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        return out.returncode == 0 and not out.stdout.strip()
    except Exception:
        return False


GLOBAL_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}


def git_subcommand(words, i):
    """Index of git's subcommand in words, given words[i] == 'git'."""
    i += 1
    while i < len(words):
        w = words[i]
        if w in GLOBAL_WITH_ARG:
            i += 2
        elif w.startswith("-"):
            i += 1
        else:
            return i
    return None


def check_push(command, cwd):
    cdir = cwd or "."
    # Drop redirections (2>&1, > log, <in) so they never read as refspecs.
    command = re.sub(r"\d*(>>|>&|<&|>|<)\s*\S*", " ", command)
    for part in re.split(r"&&|\|\||[;|&\n]", command):
        try:
            words = shlex.split(part)
        except ValueError:
            continue
        if not words:
            continue
        if words[0] == "cd" and len(words) > 1:
            cdir = os.path.join(cdir, os.path.expanduser(words[1]))
            continue
        if words[0] != "git":
            continue
        sub = git_subcommand(words, 0)
        if sub is None or words[sub] != "push":
            continue
        gdir = cdir
        if "-C" in words[1:sub]:
            k = words.index("-C", 1)
            gdir = os.path.join(cdir, os.path.expanduser(words[k + 1]))
        args = [w for w in words[sub + 1:] if not w.startswith("-")]
        refspecs = args[1:]  # args[0] is the remote
        remote = args[0] if args else "origin"
        branch = current_branch(gdir)
        targets = []
        for ref in refspecs:
            dst = ref.lstrip("+").split(":")[-1]
            if dst.startswith("refs/heads/"):
                dst = dst[len("refs/heads/"):]
            if dst in ("HEAD", "@"):
                dst = branch
            if dst in DEFAULT:
                targets.append(dst)
        if not refspecs and branch in DEFAULT:
            targets.append(branch)
        if targets and not remote_is_empty(gdir, remote):
            block(f"`{part.strip()}` pushes to {targets[0]}. Push a branch and open a PR.")


LEAKS = [
    ("a key or token", re.compile(
        r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z]+-[A-Za-z0-9_-]{16,}"
        r"|[rs]k_live_[A-Za-z0-9]{16,}|\bre_[A-Za-z0-9]{8}_[A-Za-z0-9]{16,}|npm_[A-Za-z0-9]{30,}"
        r"|AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_-]{35}|xox[abps]-[0-9]+-\S+"
        r"|discord(?:app)?\.com/api/webhooks/\d+/\S{20,}|-----BEGIN [A-Z ]*PRIVATE KEY")),
    ("a personal email address", re.compile(
        r"[\w.+-]+@(?:gmail|googlemail|icloud|me|yahoo|outlook|hotmail|live|aol|proton|protonmail|comcast)"
        r"\.(?:com|net|me)\b", re.I)),
    # 555 numbers are fictional, so they pass.
    ("a phone number", re.compile(
        r"(?<![\w.-])(?:\([2-9]\d\d\) ?(?!555)[2-9]\d\d-\d{4}|[2-9]\d\d([.-])(?!555)[2-9]\d\d\1\d{4})(?![\w.-])")),
]
NO_TEXT = [":!*.svg", ":!*.lock", ":!*-lock.*", ":!*.snap", ":!*.csv"]
OWNER_REPO = re.compile(r"(?:github\.com[/:]|repos/|(?:--repo|-R)[ =])([\w.-]+)/([\w.-]+)")
GH_WRITE = re.compile(r"\bgh\s+(?:(?:pr|issue|release)\s+(?:create|comment|edit|review)\b"
                      r"|api\b.*?\s(?:-f|-F|--field|--raw-field|--input|-X\s*(?:POST|PATCH|PUT))\b)", re.S)


def out(*args, cwd=None, timeout=4):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, errors="ignore", timeout=timeout)
    return p.stdout if p.returncode == 0 else ""


def is_public(owner, repo):
    repo = re.sub(r"\.git$", "", repo)
    return out("gh", "api", f"repos/{owner}/{repo}", "-q", ".private").strip() == "false"


def check_text(text, where):
    for kind, pattern in LEAKS:
        m = pattern.search(text)
        if m:
            block(f"{where} holds {kind} ({m.group(0)[:4]}...), and that repo is public. Take it out "
                  "(use a placeholder or an example.com address). If it's meant to be public, ask Anthony.")


def unpushed(gdir, command):
    """Text a push would publish: messages and added lines not on the default
    branch, plus uncommitted work when the same command commits it."""
    base = next((b for b in ("origin/HEAD", "origin/main", "origin/master")
                 if out("git", "rev-parse", "-q", "--verify", b, cwd=gdir)), None)
    span = [f"{base}..HEAD"] if base else ["HEAD"]
    text = out("git", "log", "-p", "-U0", "--no-color", "--format=+%B", *span, "--", ".", *NO_TEXT, cwd=gdir)
    text += out("git", "log", "--format=+%B", *span, cwd=gdir)
    if "commit" in command:
        text += out("git", "diff", "-U0", "--no-color", "HEAD", "--", ".", *NO_TEXT, cwd=gdir)
        for name in out("git", "ls-files", "-o", "--exclude-standard", "--", ".", *NO_TEXT, cwd=gdir).splitlines()[:200]:
            path = os.path.join(gdir, name)
            if os.path.getsize(path) < 500_000:
                with open(path, errors="ignore") as f:
                    text += "".join("+" + line for line in f)
    return "\n".join(line[1:] for line in text.splitlines() if line.startswith("+"))


def check_leaks(command, cwd):
    """Block a push or a gh write that would put something private in a public repo."""
    cdir = cwd or "."
    first = re.match(r"\s*cd\s+([^\s;&|]+)", command)
    if first:
        cdir = os.path.join(cdir, os.path.expanduser(first.group(1)))
    if re.search(r"\bgit\b[^\n;|&]*\bpush\b", command):
        at = re.search(r"\bgit\s+-C\s+(\S+)[^\n;|&]*\bpush\b", command)
        gdir = os.path.join(cdir, os.path.expanduser(at.group(1))) if at else cdir
        m = OWNER_REPO.search(out("git", "remote", "get-url", "origin", cwd=gdir)) or re.search(
            r"/git/([\w.-]+)/([\w.-]+)", out("git", "remote", "get-url", "origin", cwd=gdir))
        if m and is_public(*m.groups()):
            check_text(unpushed(gdir, command), "this push")
            check_text(command, "this command")
    if GH_WRITE.search(command):
        repos = set(OWNER_REPO.findall(command))
        if not repos:
            repos = set(OWNER_REPO.findall(out("git", "remote", "get-url", "origin", cwd=cdir)))
        text = command
        for path in re.findall(r"(?:=@|--body-file[ =]|--input[ =]|--notes-file[ =])([^\s'\"]+)", command):
            path = os.path.join(cdir, os.path.expanduser(path))
            if os.path.isfile(path) and os.path.getsize(path) < 500_000:
                with open(path, errors="ignore") as f:
                    text += "\n" + f.read()
        # Look for a leak first: asking GitHub about the repo is the slow part.
        if any(p.search(text) for _, p in LEAKS) and any(is_public(*r) for r in repos):
            check_text(text, "this GitHub post")


def main():
    try:
        data = json.load(sys.stdin)
        tool = data.get("tool_name") or ""
        inp = data.get("tool_input") or {}
        if tool == "Bash":
            cmd = inp.get("command") or ""
            if "push" in cmd and "git" in cmd:
                check_push(cmd, data.get("cwd"))
            if "push" in cmd or "gh " in cmd:
                check_leaks(cmd, data.get("cwd"))
            m = re.search(r"(>|>>|\btee\b)\s*(\S*\.env(\.[\w-]+)?)(\s|$)", cmd)
            if m and is_secret_file(m.group(2)):
                block(f"writing {m.group(2)}. Secrets files are Anthony's to edit.")
        elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            path = inp.get("file_path") or inp.get("notebook_path") or ""
            if is_secret_file(path):
                block(f"editing {path}. Secrets files are Anthony's to edit.")
    except SystemExit:
        raise
    except Exception:
        return  # fail open: never break a session


if __name__ == "__main__":
    main()
