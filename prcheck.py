#!/usr/bin/env python3
"""prcheck — a friendly, local, zero-config self-check for your pull request.

It reads your git changes and prints a human-readable "evidence report" so you
can catch the obvious problems *before* a maintainer (or a CI bot) does.

No API keys. No network. Nothing leaves your machine. It never edits, comments,
or blocks anything — it is a mirror, not a gate.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass

# --- tiny git helpers --------------------------------------------------------

def _git(*args: str) -> str:
    """Run a git command, return stripped stdout. Empty string on any failure."""
    try:
        out = subprocess.run(
            ["git", *args], capture_output=True, text=True, encoding="utf-8",
            errors="replace", check=True)
        return out.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def is_git_repo() -> bool:
    return _git("rev-parse", "--is-inside-work-tree") == "true"


def detect_base(explicit: str | None) -> str | None:
    """Pick a base ref to diff against."""
    if explicit:
        return explicit if _git("rev-parse", "--verify", "--quiet", explicit) else None
    for ref in ("origin/main", "origin/master", "main", "master"):
        if _git("rev-parse", "--verify", "--quiet", ref):
            return ref
    # Fall back to the very first commit so a brand-new branch still has a diff.
    root = _git("rev-list", "--max-parents=0", "HEAD")
    return root.splitlines()[0] if root else None


@dataclass
class Change:
    path: str
    added: int
    removed: int
    binary: bool = False


def collect_changes(base: str) -> list[Change]:
    """Files changed between base and the working tree (committed + uncommitted)."""
    changes: list[Change] = []
    for line in _git("diff", "--numstat", base).splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        a, r, path = parts
        if a == "-" and r == "-":
            changes.append(Change(path, 0, 0, binary=True))
        else:
            changes.append(Change(path, int(a or 0), int(r or 0)))
    return changes


def diff_text(base: str) -> str:
    return _git("diff", base)


def branch_commits(base: str) -> list[str]:
    return [s for s in _git("log", "--format=%s", f"{base}..HEAD").splitlines() if s.strip()]


# --- classification ----------------------------------------------------------

TEST_RE = re.compile(r"(^|/)(tests?|__tests__|spec)(/|$)|(_test\.|\.test\.|\.spec\.|test_)", re.I)
CODE_EXT = {".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".java", ".rb",
            ".php", ".c", ".cpp", ".h", ".hpp", ".cs", ".kt", ".swift", ".scala"}

DEPENDENCY_FILES = {
    "cargo.lock", "cargo.toml", "composer.json", "composer.lock", "gemfile",
    "gemfile.lock", "go.mod", "go.sum", "gradle.lockfile", "package-lock.json",
    "package.json", "pipfile", "pipfile.lock", "pnpm-lock.yaml", "poetry.lock",
    "pom.xml", "pyproject.toml", "setup.cfg", "setup.py", "uv.lock", "yarn.lock",
}
SENSITIVE_PATH_PARTS = {
    "auth", "authentication", "authorization", "billing", "migration", "migrations",
    "payment", "payments", "permission", "permissions", "security",
}

SECRET_PATTERNS = [
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("OpenAI/Anthropic-style key", re.compile(r"sk-(?:ant-)?[A-Za-z0-9_\-]{16,}")),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("Google API key", re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("Slack token", re.compile(r"xox[baprs]-[0-9A-Za-z\-]{10,}")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
]
DEBUG_PATTERNS = [
    re.compile(r"\bconsole\.log\("),
    re.compile(r"^\s*print\("),
    re.compile(r"\bdebugger\b"),
    re.compile(r"\bbreakpoint\(\)"),
    re.compile(r"\bbinding\.pry\b"),
]
MARKER_RE = re.compile(r"^(<{7}|={7}|>{7})(\s|$)")
TODO_RE = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")


def _ext(path: str) -> str:
    i = path.rfind(".")
    return path[i:].lower() if i >= 0 else ""


def is_test(path: str) -> bool:
    return bool(TEST_RE.search(path))


def is_dependency_file(path: str) -> bool:
    name = path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return name in DEPENDENCY_FILES or (
        name.startswith("requirements") and name.endswith(".txt"))


def is_review_sensitive(path: str) -> bool:
    parts = set(re.split(r"[/._-]+", path.lower()))
    return bool(parts & SENSITIVE_PATH_PARTS)


def format_paths(paths: list[str], limit: int = 4) -> str:
    shown = paths[:limit]
    suffix = f" (+{len(paths) - limit} more)" if len(paths) > limit else ""
    return ", ".join(shown) + suffix


def added_lines(diff: str):
    """Yield (path, text) for each added line in a unified diff (skips +++ headers)."""
    path = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            p = line[4:]
            path = p[2:] if p.startswith("b/") else (None if p == "/dev/null" else p)
        elif line.startswith("+") and not line.startswith("+++"):
            yield path, line[1:]


@dataclass
class Check:
    level: str  # "pass" | "warn" | "info"
    title: str
    detail: str = ""


VAGUE_MSGS = {"update", "updates", "fix", "fixes", "wip", "changes", "misc",
              ".", "test", "stuff", "tmp", "asdf"}


def analyze(changes: list[Change], diff: str, commits: list[str]):
    """Pure function: turn raw git data into a list of Checks + summary stats."""
    checks: list[Check] = []
    code_files = [c for c in changes if _ext(c.path) in CODE_EXT and not is_test(c.path)]
    test_files = [c for c in changes if is_test(c.path)]
    total_added = sum(c.added for c in changes)
    total_removed = sum(c.removed for c in changes)

    # 1) Tests
    if code_files and not test_files:
        checks.append(Check("warn", "No tests touched",
            f"{len(code_files)} code file(s) changed but no test files were added or "
            "updated; reviewers will ask why."))
    elif code_files and test_files:
        checks.append(Check("pass", "Tests included",
            f"{len(test_files)} test file(s) changed alongside code."))

    # 2) Commit messages / description
    if not commits:
        checks.append(Check("info", "Nothing committed yet",
            "Your changes are uncommitted. That's fine; commit before you push."))
    elif len(commits) == 1 and commits[0].strip().lower() in VAGUE_MSGS:
        checks.append(Check("warn", "Vague commit message",
            f'"{commits[0]}" doesn\'t explain *why*. A reviewer reads this first.'))
    else:
        checks.append(Check("pass", "Commit messages present", f"{len(commits)} commit(s)."))

    # 3) Size / scope
    if total_added + total_removed > 600:
        checks.append(Check("warn", "Large change",
            f"+{total_added} / -{total_removed} lines. Big PRs review slowly; "
            "consider splitting."))
    top_dirs = {c.path.split('/')[0] for c in changes if '/' in c.path}
    if len(top_dirs) >= 5:
        checks.append(Check("warn", "Wide scope",
            f"Touches {len(top_dirs)} top-level areas. Focused PRs merge faster."))

    # 4) Review-sensitive files
    dependency_paths = [c.path for c in changes if is_dependency_file(c.path)]
    if dependency_paths:
        checks.append(Check("info", "Dependency files changed",
            format_paths(dependency_paths) +
            ". Explain why dependencies changed and verify the lockfile is intentional."))
    sensitive_paths = [c.path for c in changes if is_review_sensitive(c.path)]
    if sensitive_paths:
        checks.append(Check("info", "Review-sensitive area changed",
            format_paths(sensitive_paths) +
            ". Call out the risk, verification, and rollback plan in the PR."))

    # 5) Risk scan over added lines
    secret_names, debug_n, marker_paths, todo_n, ci_paths = set(), 0, set(), 0, set()
    for path, text in added_lines(diff):
        for name, rx in SECRET_PATTERNS:
            if rx.search(text):
                secret_names.add(name)
        if any(rx.search(text) for rx in DEBUG_PATTERNS):
            debug_n += 1
        if MARKER_RE.search(text):
            if path:
                marker_paths.add(path)
        if TODO_RE.search(text):
            todo_n += 1
        if path and path.startswith(".github/workflows"):
            ci_paths.add(path)

    if secret_names:
        checks.append(Check("warn", "Possible secret in diff",
            "Pattern(s): " + ", ".join(sorted(secret_names)) +
            ". Never commit credentials; if it is real, rotate it now."))
    else:
        checks.append(Check("pass", "No obvious secrets",
            "No credential-looking strings in added lines."))
    if marker_paths:
        checks.append(Check("warn", "Merge-conflict markers",
            "In: " + ", ".join(sorted(marker_paths))))
    if debug_n:
        checks.append(Check("info", "Possible leftover debug output",
            f"{debug_n} added line(s) look like debug prints/logs."))
    if todo_n:
        checks.append(Check("info", "TODO/FIXME added",
            f"{todo_n} added line(s). Fine; just be intentional about it."))
    if ci_paths:
        checks.append(Check("info", "Touches CI config",
            "Workflow changes get extra scrutiny; say why in the PR description."))

    return checks, {"files": len(changes), "added": total_added, "removed": total_removed}


# --- output ------------------------------------------------------------------

SYMBOL = {"pass": "[ok]", "warn": "[!]", "info": "[i]"}


def format_report(base: str, checks: list[Check], stats: dict) -> str:
    warns = sum(1 for c in checks if c.level == "warn")
    out = ["# prcheck - PR self-check", "",
           f"Comparing against `{base}` | {stats['files']} file(s) | "
           f"+{stats['added']} / -{stats['removed']}", ""]
    for c in checks:
        line = f"- {SYMBOL[c.level]} **{c.title}**"
        if c.detail:
            line += f" - {c.detail}"
        out.append(line)
    out += ["", "---", ""]
    if warns == 0:
        out.append("**Looks clean.** Still worth asking: did you read every changed "
                   "line, and did you actually run it?")
    else:
        out.append(f"**{warns} thing(s) worth a look** before you open the PR. "
                   "None of this blocks you; it's your call.")
    out += ["", "_prcheck runs locally, uses no API keys, and changes nothing._"]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="prcheck",
        description="Local, zero-config self-check for your pull request.")
    ap.add_argument("--base", help="base ref to compare against "
                                    "(default: auto-detect main/master)")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 if any warning (handy as a pre-push hook)")
    args = ap.parse_args(argv)

    if not is_git_repo():
        print("prcheck: not inside a git repository.", file=sys.stderr)
        return 2
    base = detect_base(args.base)
    if not base:
        print("prcheck: couldn't find a base ref. Try --base <ref>.", file=sys.stderr)
        return 2
    changes = collect_changes(base)
    if not changes:
        print(f"# prcheck\n\nNo changes vs `{base}`. Nothing to check yet.")
        return 0
    checks, stats = analyze(changes, diff_text(base), branch_commits(base))
    print(format_report(base, checks, stats))
    if args.strict and any(c.level == "warn" for c in checks):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
