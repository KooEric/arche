import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

from arche_lib.charts import Ids  # noqa: E402
from arche_lib.report_charts import ChartContext, activity_chart, evidence_chart, module_chart, risk_chart, safe  # noqa: E402


def ctx():
    return ChartContext(ids=Ids(), T=lambda s: s, warnings=[], strings={})


def test_evidence_takeaway_mentions_unresolved_only_above_ten_percent():
    assert "unresolved" not in evidence_chart(ctx(), Counter(verified=91, unresolved=9)).split("</figcaption>")[0]
    assert "11% are unresolved" in evidence_chart(ctx(), Counter(verified=89, unresolved=11))


def test_evidence_chart_is_empty_without_edges_and_uses_status_tones():
    assert evidence_chart(ctx(), Counter()) == ""
    html = evidence_chart(ctx(), Counter(verified=3, inferred=1, unresolved=1))
    assert "60% of 5 links were verified statically" in html
    for tone in ("accent", "warn", "bad"):
        assert f'data-tone="{tone}"' in html


def test_module_takeaway_uses_top_three_share():
    files = [{"id": f"file:{m}/x.py", "lines": n} for m, n in (("a", 50), ("b", 30), ("c", 10), ("d", 10))]
    html = module_chart(ctx(), files, lambda p: p.split("/")[0])
    assert "The top 3 modules hold 90% of the code" in html and 'data-select-module="a"' in html


def test_single_module_has_title_only():
    files = [{"id": "file:a/x.py", "lines": 5}, {"id": "file:a/y.py", "lines": 5}]
    html = module_chart(ctx(), files, lambda p: p.split("/")[0])
    assert "The top" not in html and "Code lines by module" in html


def test_risk_chart_has_no_takeaway_without_hot_files_and_skips_tests():
    files = [{"id": f"file:src/f{i}.py", "lines": 10} for i in range(10)] + [{"id": "file:tests/test_big.py", "lines": 9000}]
    html = risk_chart(ctx(), files, Counter(), {f["id"]: f"file-{i}" for i, f in enumerate(files)}, lambda p: p.startswith("tests/"))
    assert "test_big" not in html and "large file" not in html


def test_risk_chart_counts_hot_files_and_links_them():
    files = [{"id": f"file:src/f{i}.py", "lines": 10 + i} for i in range(20)]
    fan_in = Counter({"file:src/f19.py": 9, "file:src/f18.py": 8, "file:src/f0.py": 1})
    anchors = {f["id"]: f"file-{i}" for i, f in enumerate(files)}
    html = risk_chart(ctx(), files, fan_in, anchors, lambda p: False)
    assert "2 large files are imported by many others" in html
    assert 'href="#file-19"' in html
    one = Counter({"file:src/f19.py": 9})
    assert "1 large file is imported by many others" in risk_chart(ctx(), files, one, anchors, lambda p: False)


def test_risk_chart_needs_three_files():
    files = [{"id": "file:a.py", "lines": 1}, {"id": "file:b.py", "lines": 2}]
    assert risk_chart(ctx(), files, Counter(), {}, lambda p: False) == ""


def test_safe_records_the_failure_and_returns_nothing():
    c = ctx()
    assert safe(c, "modules", lambda: 1 / 0) == "" and c.warnings == ["chart_failed:modules"]


def _weeks(counts, truncated=False):
    return {"weeks": [{"start": f"2026-01-{i % 28 + 1:02d}", "count": c} for i, c in enumerate(counts)], "truncated": truncated}


def test_activity_chart_hides_below_five_and_states_the_ratio():
    assert activity_chart(ctx(), _weeks([0] * 22 + [1, 1, 1, 1])) == ""
    assert activity_chart(ctx(), None) == ""
    assert "2.0× the commits" in activity_chart(ctx(), _weeks([0] * 18 + [1, 1, 1, 1] + [2, 2, 2, 2]))


def test_activity_chart_falls_back_to_total_and_notes_truncation():
    steady = activity_chart(ctx(), _weeks([1] * 26, truncated=True))
    assert "26 commits in the last 26 weeks" in steady and "Counted up to 5,000 commits" in steady
    assert "0.5× the commits" in activity_chart(ctx(), _weeks([0] * 18 + [2, 2, 2, 2] + [1, 1, 1, 1]))
