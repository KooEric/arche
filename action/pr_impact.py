#!/usr/bin/env python3
"""Compare the base and head of a pull request with the arche skill and write a comment.

Always exits 0 (argument errors exit 2); the last stdout line is a JSON summary.
Failure reasons: missing_commit, worktree, scan_base, scan_head, changes, render, comment,
internal (an unexpected error outside the named steps).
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
    try:
        with open(log_path, "a", encoding="utf-8") as handle:
            handle.write(f"== {step}\n{text}")
            if text and not text.endswith("\n"):
                handle.write("\n")
    except OSError:
        pass  # a broken log must not hide the real result


def _git(repo, *args):
    """Run git on the target repo or worktree with hooks disabled."""
    try:
        return subprocess.run([*GIT_SAFE, "-C", str(repo), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
    except OSError as error:
        return subprocess.CompletedProcess(args, 127, "", str(error))


def _script(step, log_path, name, *args):
    """Run a skill script; return its parsed JSON line, or raise StepFailed(step)."""
    command = [sys.executable, "-B", "-E", "-s", str(SCRIPTS_DIR / name), *[str(arg) for arg in args]]
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as error:
        _log(log_path, step, str(error))
        raise StepFailed(step)
    _log(log_path, step, done.stderr)
    if done.returncode != 0:
        raise StepFailed(step)
    lines = done.stdout.strip().splitlines()
    try:
        return json.loads(lines[-1]) if lines else {}
    except ValueError:
        return {}


def require_outputs(step, result):
    """A scan must report its report and map paths; otherwise raise StepFailed(step)."""
    if not isinstance(result, dict) or not result.get("report") or not result.get("map"):
        raise StepFailed(step)
    return result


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
        shutil.rmtree(out, ignore_errors=True)
    options = ["--out", out, "--lang", args.lang] + (["--no-columns"] if args.no_columns else [])
    return require_outputs(step, _script(step, log_path, "arche.py", worktree, *options))


def checkout_head(worktree, head_sha, log_path):
    done = _git(worktree, "checkout", "-q", "--detach", head_sha)
    _log(log_path, "checkout_head", done.stderr)
    if done.returncode != 0:
        raise StepFailed("scan_head")


def compare(args, merge_base, base_out, head_out, log_path):
    _script("changes", log_path, "changes.py", "--out", head_out, "--base-out", base_out,
            "--base", merge_base, "--head", args.head_sha)
    _script("render", log_path, "render.py", "--out", head_out, "--base-out", base_out, "--lang", args.lang)


def write_comment(args, head_out, comment, log_path, failed=False, base_out=None):
    options = ["--out", head_out, "--output", comment, "--lang", args.lang]
    if base_out is not None:
        options += ["--base-out", base_out]
    if getattr(args, "no_diagram", False):
        options.append("--no-diagram")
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
    write_comment(args, head_out, work / "comment.md", log_path, base_out=base_out)
    return head.get("report"), head.get("map")


def _write_failure(args, work, comment, log_path):
    try:
        write_comment(args, work / "head", comment, log_path, failed=True)
    except Exception:
        try:
            _fallback_comment(comment)
        except OSError:
            pass


def run(args):
    repo = Path(args.repo).resolve()
    work = Path(args.work).resolve()
    log_path = work / "arche.log"
    comment = work / "comment.md"
    summary = {"status": "ok", "comment": str(comment), "report": None, "map": None,
               "reason": None, "log": str(log_path)}
    try:
        work.mkdir(parents=True, exist_ok=True)
        summary["report"], summary["map"] = analyze(args, work, log_path)
    except Exception as failure:
        reason = failure.reason if isinstance(failure, StepFailed) else "internal"
        summary.update(status="failed", reason=reason, report=None, map=None)
        _log(log_path, "error", repr(failure))
        _write_failure(args, work, comment, log_path)
    finally:
        try:
            remove_worktree(repo, work / "src" / repo.name)
        except Exception:
            pass
    return summary


def parse(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--head-sha", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--lang", choices=("en", "ko"), default="en")
    parser.add_argument("--no-columns", action="store_true")
    parser.add_argument("--no-diagram", action="store_true")
    parser.add_argument("--run-url")
    return parser.parse_args(argv)


def main(argv=None):
    summary = run(parse(argv))
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
