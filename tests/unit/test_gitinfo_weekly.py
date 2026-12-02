import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

from arche_lib.gitinfo import weekly_commits  # noqa: E402


@pytest.fixture
def git_repo_with_dates(make_repo, git_cmd):
    def _make(dates):
        root = make_repo({"a.txt": "0\n"}, commit=False)
        for n, date in enumerate(sorted(dates)):
            (root / "a.txt").write_text(f"{n}\n")
            git_cmd(root, "add", "-A")
            env = {**os.environ, "GIT_COMMITTER_DATE": date, "GIT_AUTHOR_DATE": date}
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                            "-C", str(root), "commit", "-q", "-m", f"c{n}"], check=True, env=env, capture_output=True)
        return root, git_cmd(root, "rev-parse", "HEAD").strip()

    return _make


def test_weekly_commits_counts_iso_weeks_back_from_the_scanned_commit(git_repo_with_dates):
    root, head = git_repo_with_dates(["2026-11-30T10:00:00+09:00", "2026-11-24T10:00:00+09:00", "2026-11-23T10:00:00+09:00", "2026-06-01T10:00:00+09:00"])
    result = weekly_commits(root, head)
    assert len(result["weeks"]) == 26 and result["weeks"][-1] == {"start": "2026-11-30", "count": 1}
    assert result["weeks"][-2] == {"start": "2026-11-23", "count": 2}
    assert sum(w["count"] for w in result["weeks"]) == 3  # June is outside the window
    assert result["truncated"] is False


def test_weekly_commits_marks_truncation_at_the_limit(git_repo_with_dates):
    root, head = git_repo_with_dates(["2026-11-30T10:00:00+09:00", "2026-11-24T10:00:00+09:00", "2026-11-23T10:00:00+09:00"])
    result = weekly_commits(root, head, limit=2)
    assert result["truncated"] is True and sum(w["count"] for w in result["weeks"]) == 2


def test_weekly_commits_returns_none_outside_git(tmp_path):
    assert weekly_commits(tmp_path, "0" * 40) is None
