import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

import arche  # noqa: E402
import arche_lib.report_charts as report_charts  # noqa: E402


def _files():
    return {f"pkg/m{n}.py": "".join(f"import pkg.m{k}\n" for k in range(n)) + "x = 1\n" for n in range(4)}


def test_arche_summary_carries_chart_warnings_when_a_chart_fails(make_repo, tmp_path, monkeypatch):
    monkeypatch.setattr(report_charts, "module_chart", lambda *a, **k: 1 / 0)
    summary = arche.main([str(make_repo(_files())), "--out", str(tmp_path / "out")])
    assert summary["chart_warnings"] == ["chart_failed:modules"]


def test_arche_summary_has_no_chart_warnings_key_when_every_chart_renders(make_repo, tmp_path):
    summary = arche.main([str(make_repo(_files())), "--out", str(tmp_path / "out")])
    assert "chart_warnings" not in summary
