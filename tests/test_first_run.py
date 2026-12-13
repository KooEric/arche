"""Exercise the shipped plugin from outside its installation directory."""

import subprocess
import sys
from pathlib import Path


def test_first_run(tmp_path):
    root = Path(__file__).resolve().parents[1]
    script = root / "plugins/arche/skills/arche/scripts/arche.py"
    repo = tmp_path / "sample project"
    repo.mkdir()
    (repo / "main.py").write_text("import helper\nhelper.run()\n")
    (repo / "helper.py").write_text("def run(): return 42\n")
    out = tmp_path / "results"
    subprocess.run(
        [sys.executable, "-B", str(script), ".", "--out", str(out), "--lang", "ko"],
        cwd=repo,
        check=True,
    )
    for page in ("map.html", "report.html"):
        assert "helper.py" in (out / page).read_text(encoding="utf-8")
    assert sorted(p.name for p in repo.iterdir()) == ["helper.py", "main.py"]
