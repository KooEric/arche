"""End-to-end tests of the pull request comparison runner."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RUNNER = REPO_ROOT / "action" / "pr_impact.py"
FIXTURE = REPO_ROOT / "evals" / "fixtures" / "column-lineage"
MARKER = "<!-- arche:pr-impact -->"


def _tree(root):
    return {str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def pr_repo(make_repo, git_cmd):
    """(repo, base_sha, head_sha): base = fixture repo, head = stage.sql overlaid."""
    repo = make_repo(_tree(FIXTURE / "repo"))
    base = git_cmd(repo, "rev-parse", "HEAD").strip()
    overlay = FIXTURE / "head" / "dags" / "sql" / "stage.sql"
    (repo / "dags" / "sql" / "stage.sql").write_text(overlay.read_text(encoding="utf-8"), encoding="utf-8")
    git_cmd(repo, "commit", "-q", "-am", "head")
    head = git_cmd(repo, "rev-parse", "HEAD").strip()
    return repo, base, head


def _run(repo, base, head, work, *extra):
    done = subprocess.run(
        [sys.executable, str(RUNNER), "--repo", str(repo), "--base-sha", base, "--head-sha", head,
         "--work", str(work), *extra],
        capture_output=True, text=True, cwd=str(REPO_ROOT),
    )
    summary = json.loads(done.stdout.strip().splitlines()[-1])
    return done, summary


def test_column_lineage_pr_puts_columns_first(pr_repo, tmp_path):
    repo, base, head = pr_repo
    done, summary = _run(repo, base, head, tmp_path / "work")
    assert done.returncode == 0, done.stderr
    assert summary["status"] == "ok", summary
    comment = Path(summary["comment"]).read_text(encoding="utf-8")
    assert comment.splitlines()[0] == MARKER
    assert "`stage.orders.ts`" in comment
    assert 0 <= comment.index("Column impact") < comment.index("File impact")
    assert Path(summary["report"]).is_file()
    assert Path(summary["map"]).is_file()


def test_dirty_merge_checkout_still_compares(pr_repo, git_cmd, tmp_path):
    repo, base, head = pr_repo
    git_cmd(repo, "checkout", "-q", base)
    (repo / "junk.txt").write_text("untracked", encoding="utf-8")
    done, summary = _run(repo, base, head, tmp_path / "work")
    assert summary["status"] == "ok", (summary, done.stderr)


def test_missing_commit_fails_softly(pr_repo, tmp_path):
    repo, _, head = pr_repo
    done, summary = _run(repo, "0" * 40, head, tmp_path / "work")
    assert done.returncode == 0
    assert summary["status"] == "failed"
    assert summary["reason"] == "missing_commit"
    assert MARKER in Path(summary["comment"]).read_text(encoding="utf-8")


def test_worktree_is_removed(pr_repo, git_cmd, tmp_path):
    repo, base, head = pr_repo
    work = tmp_path / "work"
    _run(repo, base, head, work)
    assert str(work / "src") not in git_cmd(repo, "worktree", "list")


def test_repo_untouched(pr_repo, git_cmd, tmp_path):
    repo, base, head = pr_repo
    before = (git_cmd(repo, "status", "--porcelain"), git_cmd(repo, "rev-parse", "HEAD"))
    _run(repo, base, head, tmp_path / "work")
    assert (git_cmd(repo, "status", "--porcelain"), git_cmd(repo, "rev-parse", "HEAD")) == before


def test_rerun_replaces_stale_worktree(pr_repo, git_cmd, tmp_path):
    repo, base, head = pr_repo
    work = tmp_path / "work"
    stale = work / "src" / repo.name
    git_cmd(repo, "worktree", "add", "--detach", str(stale), base)
    (stale / "leftover.txt").write_text("stale", encoding="utf-8")
    _, summary = _run(repo, base, head, work)
    assert summary["status"] == "ok", summary
    assert not stale.exists()


def test_unplanned_error_is_still_a_failed_summary(pr_repo, tmp_path):
    repo, base, head = pr_repo
    blocker = tmp_path / "blocker"
    blocker.write_text("a file, not a directory", encoding="utf-8")
    done, summary = _run(repo, base, head, blocker / "work")
    assert done.returncode == 0, done.stderr
    assert summary["status"] == "failed"
    assert summary["reason"]


def test_scan_without_report_or_map_is_a_failure():
    sys.path.insert(0, str(RUNNER.parent))
    try:
        import pr_impact
    finally:
        sys.path.remove(str(RUNNER.parent))
    for bad in ({}, {"report": "r.html"}, {"map": "m.html"}, [], None):
        with pytest.raises(pr_impact.StepFailed) as raised:
            pr_impact.require_outputs("scan_head", bad)
        assert raised.value.reason == "scan_head"
    assert pr_impact.require_outputs("scan_head", {"report": "r", "map": "m"})["report"] == "r"
