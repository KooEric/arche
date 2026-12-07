#!/usr/bin/env python3
"""Compare the base and head of a pull request with the arche skill and write a comment.

Always exits 0 (argument errors exit 2); the last stdout line is a JSON summary.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "arche" / "scripts"
MARKER = "<!-- arche:pr-impact -->"
GIT_SAFE = ["git", "-c", "core.hooksPath=/dev/null"]


class StepFailed(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _log(log_path, step, text):
    with open(log_path, "a", encoding="utf-8") as handle:
        handle.write(f"== {step}\n{text}")
        if text and not text.endswith("\n"):
            handle.write("\n")


def _git(repo, *args):
    """Run git on the target repo or worktree with hooks disabled."""
    return subprocess.run([*GIT_SAFE, "-C", str(repo), *args], capture_output=True, text=True)


def _script(step, log_path, name, *args):
    """Run a skill script; return its parsed JSON line, or raise StepFailed(step)."""
    command = [sys.executable, "-B", "-E", "-s", str(SCRIPTS_DIR / name), *[str(arg) for arg in args]]
    done = subprocess.run(command, capture_output=True, text=True)
    _log(log_path, step, done.stderr)
    if done.returncode != 0:
        raise StepFailed(step)
    lines = done.stdout.strip().splitlines()
    try:
        return json.loads(lines[-1]) if lines else {}
    except ValueError:
        return {}


def check_commits(repo, base_sha, head_sha):
    """Return the merge base of both commits, or raise StepFailed('missing_commit')."""
    for sha in (head_sha, base_sha):
        if _git(repo, "cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
            raise StepFailed("missing_commit")
    merged = _git(repo, "merge-base", base_sha, head_sha)
    if merged.returncode != 0 or not merged.stdout.strip():
        raise StepFailed("missing_commit")
    return merged.stdout.strip()


def remove_worktree(repo, path):
    if path.exists():
        _git(repo, "worktree", "remove", "--force", str(path))
    _git(repo, "worktree", "prune")
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def add_worktree(repo, path, commit, log_path):
    remove_worktree(repo, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    done = _git(repo, "worktree", "add", "--detach", str(path), commit)
    _log(log_path, "worktree", done.stderr)
    if done.returncode != 0:
        raise StepFailed("worktree")


def scan(step, worktree, out, args, log_path):
    if out.exists():
        shutil.rmtree(out)
    options = ["--out", out, "--lang", args.lang] + (["--no-columns"] if args.no_columns else [])
    return _script(step, log_path, "arche.py", worktree, *options)


def checkout_head(worktree, head_sha, log_path):
    done = _git(worktree, "checkout", "-q", "--detach", head_sha)
    _log(log_path, "checkout_head", done.stderr)
    if done.returncode != 0:
        raise StepFailed("scan_head")


def compare(args, merge_base, base_out, head_out, log_path):
    _script("changes", log_path, "changes.py", "--out", head_out, "--base-out", base_out,
            "--base", merge_base, "--head", args.head_sha)
    _script("render", log_path, "render.py", "--out", head_out, "--base-out", base_out, "--lang", args.lang)


def write_comment(args, head_out, comment, log_path, failed=False):
    options = ["--out", head_out, "--output", comment, "--lang", args.lang]
    if args.run_url:
        options += ["--run-url", args.run_url]
    if failed:
        options.append("--failed")
    _script("comment", log_path, "pr_comment.py", *options)


def _fallback_comment(comment):
    comment.parent.mkdir(parents=True, exist_ok=True)
    comment.write_text(f"{MARKER}\nArche could not analyze this pull request.\n", encoding="utf-8")


def analyze(args, work, log_path):
    """Run steps 1-7; return (report, map) paths. Raises StepFailed(reason)."""
    repo = Path(args.repo).resolve()
    merge_base = check_commits(repo, args.base_sha, args.head_sha)
    worktree = work / "src" / repo.name
    add_worktree(repo, worktree, merge_base, log_path)
    base_out, head_out = work / "base", work / "head"
    scan("scan_base", worktree, base_out, args, log_path)
    checkout_head(worktree, args.head_sha, log_path)
    head = scan("scan_head", worktree, head_out, args, log_path)
    compare(args, merge_base, base_out, head_out, log_path)
    write_comment(args, head_out, work / "comment.md", log_path)
    return head.get("report"), head.get("map")


def run(args):
    work = Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    log_path = work / "arche.log"
    comment = work / "comment.md"
    summary = {"status": "ok", "comment": str(comment), "report": None, "map": None,
               "reason": None, "log": str(log_path)}
    try:
        summary["report"], summary["map"] = analyze(args, work, log_path)
    except StepFailed as failure:
        summary.update(status="failed", reason=failure.reason)
        try:
            write_comment(args, work / "head", comment, log_path, failed=True)
        except StepFailed:
            _fallback_comment(comment)
    finally:
        remove_worktree(Path(args.repo).resolve(), work / "src" / Path(args.repo).resolve().name)
    return summary


def parse(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--head-sha", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--lang", choices=("en", "ko"), default="en")
    parser.add_argument("--no-columns", action="store_true")
    parser.add_argument("--run-url")
    return parser.parse_args(argv)


def main(argv=None):
    summary = run(parse(argv))
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
