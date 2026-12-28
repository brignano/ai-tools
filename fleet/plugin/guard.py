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
        r"(?<![A-Za-z0-9_-])(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"
        r"|sk-(?:ant|proj|svcacct|admin|or)-[A-Za-z0-9_-]{16,}|[rs]k_live_[A-Za-z0-9]{16,}"
        r"|re_[A-Za-z0-9]{8}_[A-Za-z0-9]{16,}|npm_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}"
        r"|AIza[A-Za-z0-9_-]{35}|xox[abps]-[0-9]+-\S+)"
        r"|discord(?:app)?\.com/api/webhooks/\d+/\S{20,}|-----BEGIN [A-Z ]*PRIVATE KEY")),
    ("a personal email address", re.compile(
        r"(?<![\w.+-])[\w.+-]+@(?:gmail|googlemail|icloud|me|yahoo|outlook|hotmail|live|aol|proton|protonmail|comcast)"
        r"\.(?:com|net|me)\b", re.I)),
    # Spaces or no separators only count after a +1; bare digits are too often
    # something else. 555 numbers are fictional, so they pass.
    ("a phone number", re.compile(
        r"(?<![\w.+-])(?:(?:\+?1[ .-]?)?(?:\([2-9]\d\d\) ?(?!555)[2-9]\d\d-\d{4}"
        r"|[2-9]\d\d([.-])(?!555)[2-9]\d\d\1\d{4})"
        r"|\+1[ .-]?\(?[2-9]\d\d\)?[ .-]?(?!555)[2-9]\d\d[ .-]?\d{4})(?!\w|[.-]\d)")),
]
NO_TEXT = [":!*.svg", ":!*.lock", ":!*-lock.*", ":!*.snap", ":!*.csv"]
MAX_FILE = 500_000
REPO = r"([\w-][\w.-]*)/([\w.-]+)"
PUSH = re.compile(r"\bgit\b(?![^\n;|&]*?\sstash\s)[^\n;|&]*?\spush\b([^\n;|&]*)")
COMMIT = re.compile(r"\bgit\b[^\n;|&]*\scommit\b.*?(?=[\n;&|]\s*(?:git|gh|cd)\s|\Z)", re.S)
DELETE = re.compile(r"\s(?:--delete|-d)\b|\s:\S")
HEREDOC = re.compile(r"^([^\n]*<<-?\s*['\"]?(\w+)['\"]?[^\n]*)\n(.*?)^\s*\2\s*$", re.S | re.M)
GH_WRITE = re.compile(
    r"\bgh\s(?:[^\n;|&]*?\s)?(?:(?:pr|issue|release)\s+(?:create|comment|edit|review|close|reopen|merge)"
    r"|repo\s+(?:create|edit))\b"
    r"|\bgh\s+api\b.*?\s(?:-[fF]\b|--(?:raw-)?field\b|--input\b|(?:-X|--method)[ =]?(?:POST|PATCH|PUT)\b)", re.S)
FILE_ARG = re.compile(r"""(?:=@|--(?:body|notes)-file[ =]|--input[ =]|\s-F\s+(?![\w\[\]]+=)|\$\((?:cat\s+|<\s*))["']?([^\s'"()]+)""")


def out(*args, cwd=None):
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, errors="ignore", timeout=4)
        return p.stdout if p.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def find_leak(text):
    for kind, pattern in LEAKS:
        m = pattern.search(text)
        if m:
            return f"{kind} ({m.group(0)[:4]}...)"
    return None


def is_public(repo):
    return out("gh", "api", f"repos/{repo}", "-q", ".private").strip() == "false"


def origin(gdir):
    """owner/name of a clone's origin, on github.com or behind the cloud git proxy."""
    m = re.search(rf"(?:github\.com[/:]|/git/){REPO}", out("git", "remote", "get-url", "origin", cwd=gdir).strip())
    return f"{m.group(1)}/{re.sub(r'[.]git$', '', m.group(2))}" if m else None


def expand(command):
    """The command once for each value its `for x in a b` loops and `x=value`
    assignments give, so a repo or path held in a variable can be read."""
    values = {}
    for name, items in re.findall(r"\bfor\s+(\w+)\s+in\s+([^;\n]+)", command):
        values.setdefault(name, []).extend(items.split())
    for name, value in re.findall(r"""(?:^|[\s;&|])(\w+)=["']?([^\s;&|"']+)""", command):
        values.setdefault(name, []).append(value)
    texts = [command]
    for name, options in values.items():
        use = re.compile(rf"\$(?:\{{{name}\}}|{name}\b)")
        if use.search(command):
            texts = [use.sub(lambda _: o.strip("\"'"), t) for t in texts for o in options][:40]
    return texts


def folder(command, at, cwd):
    """The directory the command is in at position `at`: the last `cd` before it.
    One that leads nowhere is skipped (a made-up path, or prose)."""
    here = cwd or "."
    for path in re.findall(r"""(?:^|[\s;&|(])cd\s+["']?([^\s;&|"')]+)""", command[:at]):
        there = os.path.normpath(os.path.join(here, os.path.expanduser(path)))
        here = there if os.path.isdir(there) else here
    return here


def git_folder(command, match, cwd):
    """The clone a git call works on: its own `-C`, or the folder it runs in."""
    here = folder(command, match.start(), cwd)
    own = re.search(r"""\s-C\s+["']?([^\s;&|"')]+)""", match.group(0))
    return os.path.normpath(os.path.join(here, os.path.expanduser(own.group(1)))) if own else here


def bare(command):
    """The command with heredoc bodies blanked, positions kept: their text is
    data, so a `cd` or `git push` in it is not a step."""
    return HEREDOC.sub(lambda m: m.group(1) + re.sub(r"[^\n]", " ", m.group(0)[len(m.group(1)):]), command)


def read(path):
    if os.path.isfile(path) and os.path.getsize(path) < MAX_FILE:
        with open(path, errors="ignore") as f:
            return f.read()
    return ""


def unpushed(gdir, command, cwd):
    """What a push would publish: messages and added lines that aren't on the
    default branch, plus uncommitted work when the same command commits it."""
    base = next((b for b in ("origin/HEAD", "origin/main", "origin/master")
                 if out("git", "rev-parse", "-q", "--verify", b, cwd=gdir)), None)
    span = f"{base}..HEAD" if base else "HEAD"
    diff = out("git", "log", "-p", "-U0", "--no-color", "--format=", span, "--", ".", *NO_TEXT, cwd=gdir)
    text = out("git", "log", "--format=%B", span, cwd=gdir)
    steps = bare(command)
    commits = [command[m.start():m.end()] for m in COMMIT.finditer(steps) if git_folder(steps, m, cwd) == gdir]
    if commits:
        text += "\n".join(commits)
        diff += out("git", "diff", "-U0", "--no-color", "HEAD", "--", ".", *NO_TEXT, cwd=gdir)
        for name in out("git", "ls-files", "-o", "--exclude-standard", "--", ".", *NO_TEXT, cwd=gdir).splitlines()[:200]:
            text += "\n" + read(os.path.join(gdir, name))
    return text + "\n" + "\n".join(x[1:] for x in diff.splitlines() if x.startswith("+"))


def body_file(path, command, here):
    """What a body file holds. One written earlier in the same command isn't on
    disk yet, so take its heredoc, or the whole command if it's written another way."""
    texts = [m.group(3) for m in HEREDOC.finditer(command) if path in m.group(1)]
    if texts:
        return "\n".join(texts)
    if re.search(rf"""(?:>|\btee\b)\s*["']?{re.escape(path)}""", command):
        return command
    return read(os.path.join(here, os.path.expanduser(path)))


def gh_posts(command, cwd):
    """(repo, text) for every `gh` write: only the repo it writes to, never one
    that is merely read or linked."""
    steps = bare(command)
    starts = [m.start() for m in re.finditer(r"\bgh\s", steps)] + [len(command)]
    for begin, end in zip(starts, starts[1:]):
        part = command[begin:end]
        if not GH_WRITE.search(part):
            continue
        here = folder(steps, begin, cwd)
        target = (re.match(rf"gh\s+api\b.*?\brepos/{REPO}", part, re.S)
                  or re.search(rf"""\s(?:--repo|-R)[ =]["']?{REPO}""", part)
                  or re.match(rf"gh\s+repo\s+(?:create|edit)\s+{REPO}", part))
        repo = "/".join(target.groups()) if target else origin(here)
        yield repo, "\n".join([part, *(body_file(p, command, here) for p in FILE_ARG.findall(part))])


def check_leaks(command, cwd):
    """Block a push or a gh write that would put something private in a public
    repo. Looks for the leak first: asking GitHub about the repo is the slow part."""
    seen = set()

    def check(repo, text, what):
        leak = repo and find_leak(text)
        if leak and (repo, leak) not in seen:
            seen.add((repo, leak))
            if is_public(repo):
                block(f"{what} holds {leak}, and {repo} is public. Take it out (use a placeholder or an "
                      "example.com address). If it's meant to be public, ask Anthony.")

    pushed = set()
    for text in expand(command):
        steps = bare(text)
        for push in PUSH.finditer(steps):
            gdir = git_folder(steps, push, cwd)
            if gdir not in pushed and not DELETE.search(push.group(1)):
                pushed.add(gdir)
                check(origin(gdir), unpushed(gdir, text, cwd), "this push")
        for repo, body in gh_posts(text, cwd):
            check(repo, body, "this GitHub post")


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
