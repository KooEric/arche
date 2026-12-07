import json

from arche_lib.pr_comment import MARKER


def _snapshot(repo, out, run_script):
    for script, args in [("scan.py", [repo, "--out", out]), ("imports.py", ["--out", out])]:
        result = run_script(script, *args)
        assert result.returncode == 0, result.stderr


def test_cli_writes_comment(make_repo, git_cmd, run_script, tmp_path):
    repo = make_repo({"a.py": "x = 1\n", "b.py": "import a\n"})
    base = git_cmd(repo, "rev-parse", "HEAD").strip()
    out = tmp_path / "run"
    _snapshot(repo, out, run_script)
    (repo / "a.py").write_text("x = 2\n")
    git_cmd(repo, "add", "-A")
    git_cmd(repo, "commit", "-qm", "change")
    head = git_cmd(repo, "rev-parse", "HEAD").strip()
    assert run_script("changes.py", "--out", out, "--base", base, "--head", head).returncode == 0
    target = tmp_path / "elsewhere" / "comment.md"
    target.parent.mkdir()
    result = run_script("pr_comment.py", "--out", out, "--output", target, "--lang", "ko",
                        "--run-url", "https://example.com/run/1")
    assert result.returncode == 0, result.stderr
    text = target.read_text(encoding="utf-8")
    assert text.splitlines()[0] == MARKER
    summary = json.loads(result.stdout)
    assert summary == {"step": "pr_comment", "output": str(target), "chars": len(text)}


def test_cli_failed_needs_no_changes(run_script, tmp_path):
    out = tmp_path / "run"
    out.mkdir()
    target = tmp_path / "comment.md"
    result = run_script("pr_comment.py", "--out", out, "--output", target, "--failed")
    assert result.returncode == 0, result.stderr
    assert target.read_text(encoding="utf-8").splitlines()[0] == MARKER


def test_cli_missing_changes_fails(run_script, tmp_path):
    out = tmp_path / "run"
    out.mkdir()
    result = run_script("pr_comment.py", "--out", out, "--output", tmp_path / "c.md")
    assert result.returncode != 0
    assert "changes.json" in result.stderr


def test_cli_non_object_changes_fails(run_script, tmp_path):
    out = tmp_path / "run"
    out.mkdir()
    (out / "changes.json").write_text("[]")
    result = run_script("pr_comment.py", "--out", out, "--output", tmp_path / "c.md")
    assert result.returncode != 0
    assert "changes.json" in result.stderr
