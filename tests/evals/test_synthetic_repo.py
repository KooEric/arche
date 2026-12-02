import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "evals" / "synthetic_repo.py"


def _make(out, seed):
    done = subprocess.run([sys.executable, "-B", str(SCRIPT), str(out), "--files", "40", "--seed", str(seed)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def _head(out):
    return subprocess.run(["git", "-C", str(out), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout


def test_the_same_seed_gives_the_same_commit(tmp_path):
    _make(tmp_path / "a", 7)
    _make(tmp_path / "b", 7)
    _make(tmp_path / "c", 8)

    assert _head(tmp_path / "a") == _head(tmp_path / "b") != _head(tmp_path / "c")


def test_the_repository_mixes_languages(tmp_path):
    _make(tmp_path / "a", 7)

    names = {p.suffix for p in (tmp_path / "a").rglob("*.*") if ".git" not in p.parts}
    assert {".py", ".ts", ".sql"} <= names
