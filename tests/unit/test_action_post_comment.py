"""Tests of the PR comment posting script, using a fake `gh` on PATH."""
import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = REPO_ROOT / "action" / "post_comment.sh"
SEP = "\x1f"

FAKE_GH = """#!/bin/bash
args=("$@")
joined=""
for a in "${args[@]}"; do joined="$joined$a\x1f"; done
printf '%s\\n' "$joined" >> "$FAKE_GH_LOG"
is_write=0
for a in "${args[@]}"; do
  if [ "$a" = "POST" ] || [ "$a" = "PATCH" ]; then is_write=1; fi
done
if [ "$is_write" = 1 ]; then
  exit "${FAKE_GH_WRITE_EXIT:-0}"
fi
printf '%b' "${FAKE_GH_LIST_OUTPUT:-}"
exit "${FAKE_GH_LIST_EXIT:-0}"
"""


@pytest.fixture
def run_script(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    log = tmp_path / "gh.log"
    comment = tmp_path / "comment.md"
    comment.write_text("<!-- arche:pr-impact -->\nSECRET-BODY\n", encoding="utf-8")

    def run(extra_env=None, args=None, drop=()):
        env = {
            "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"],
            "GH_TOKEN": "tok-SECRET",
            "GITHUB_REPOSITORY": "o/r",
            "PR_NUMBER": "7",
            "FAKE_GH_LOG": str(log),
        }
        env.update(extra_env or {})
        for k in drop:
            env.pop(k, None)
        argv = ["bash", str(SCRIPT)] + ([str(comment)] if args is None else args)
        proc = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=30)
        calls = []
        if log.exists():
            calls = [line.rstrip(SEP).split(SEP) for line in log.read_text().splitlines() if line]
        return proc, calls, comment

    return run


def test_updates_existing_bot_comment(run_script):
    proc, calls, comment = run_script({"FAKE_GH_LIST_OUTPUT": "123\\n456\\n"})
    assert proc.returncode == 0
    assert proc.stdout.strip() == "updated 123"
    assert len(calls) == 2
    assert "PATCH" in calls[1]
    assert "repos/o/r/issues/comments/123" in calls[1]
    assert "body=@" + str(comment) in calls[1]


def test_creates_when_none(run_script):
    proc, calls, comment = run_script({"FAKE_GH_LIST_OUTPUT": "\\n"})
    assert proc.returncode == 0
    assert proc.stdout.strip() == "created"
    assert "POST" in calls[1]
    assert "repos/o/r/issues/7/comments" in calls[1]
    assert "body=@" + str(comment) in calls[1]


def test_ignores_marker_from_other_users(run_script):
    _, calls, _ = run_script()
    jq = calls[0][calls[0].index("--jq") + 1]
    assert 'github-actions[bot]' in jq
    assert "<!-- arche:pr-impact -->" in jq
    assert "--paginate" in calls[0]
    assert "repos/o/r/issues/7/comments" in calls[0]


def test_forbidden_warns_and_succeeds(run_script):
    proc, _, _ = run_script({"FAKE_GH_WRITE_EXIT": "1"})
    assert proc.returncode == 0
    assert "::warning::" in proc.stdout
    assert "skipped" in proc.stdout


def test_list_failure_warns_and_skips(run_script):
    proc, calls, _ = run_script({"FAKE_GH_LIST_EXIT": "1"})
    assert proc.returncode == 0
    assert "::warning::" in proc.stdout and "skipped" in proc.stdout
    assert len(calls) == 1


@pytest.mark.parametrize("missing", ["GITHUB_REPOSITORY", "PR_NUMBER"])
def test_missing_env_skips(run_script, missing):
    proc, calls, _ = run_script(drop=(missing,))
    assert proc.returncode == 0
    assert "::warning::" in proc.stdout and "skipped" in proc.stdout
    assert calls == []


def test_missing_file_skips(run_script, tmp_path):
    proc, calls, _ = run_script(args=[str(tmp_path / "nope.md")])
    assert proc.returncode == 0
    assert "::warning::" in proc.stdout and "skipped" in proc.stdout
    assert calls == []


def test_no_argument_skips(run_script):
    proc, calls, _ = run_script(args=[])
    assert proc.returncode == 0
    assert "skipped" in proc.stdout
    assert calls == []


def test_does_not_echo_token_or_body(run_script):
    proc, _, _ = run_script({"FAKE_GH_WRITE_EXIT": "1"})
    assert "tok-SECRET" not in proc.stdout + proc.stderr
    assert "SECRET-BODY" not in proc.stdout + proc.stderr
