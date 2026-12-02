import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

from arche_lib.charts import Ids  # noqa: E402
from arche_lib.report_charts import (ChartContext, activity_chart, evidence_chart, impact_chart, module_chart,  # noqa: E402
                                     null_chart, null_selection, risk_chart, safe)
from arche_lib.report_data import table_id  # noqa: E402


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


def test_table_ids_are_valid_and_unique():
    names = ["{}_marts.orders", '"Order Items"', "주문상세", "주문상세2", "a.b", "a-b"]
    ids = [table_id(n) for n in names]
    assert len(set(ids)) == len(ids)
    assert all(re.fullmatch(r"table-[a-z0-9-]*-[0-9a-f]{6}", i) for i in ids)


def test_null_chart_sorts_by_ratio_and_hides_when_all_zero():
    ds = {"columns": [{"name": "id", "null_ratio": 0.0}, {"name": "email", "null_ratio": 0.31, "sensitive": True}, {"name": "note", "null_ratio": 0.8}]}
    html = null_chart(ctx(), ds)
    assert html.index("note") < html.index("email") and "80% of column note is empty" in html
    assert null_chart(ctx(), {"columns": [{"name": "id", "null_ratio": 0.0}]}) == (
        '<p class="chart-note">No empty values in the sampled columns</p>')


def test_null_chart_escapes_column_names_and_respects_the_allowed_set():
    ds = {"id": "d1", "columns": [{"name": "<b>", "null_ratio": 0.5}]}
    html = null_chart(ctx(), ds)
    assert "<b>" not in html and "&lt;b&gt;" in html
    limited = ctx()
    limited.null_allowed = {"other"}
    assert null_chart(limited, ds) == ""


def test_null_selection_keeps_the_top_datasets_by_max_ratio_with_id_ties():
    datasets = [{"id": f"d{n:02}", "columns": [{"name": "c", "null_ratio": n / 100}]} for n in range(30)]
    datasets.append({"id": "aa", "columns": [{"name": "c", "null_ratio": 0.10}]})
    chosen = null_selection(datasets)
    assert chosen == {f"d{n:02}" for n in range(22, 30)}


def test_impact_chart_uses_head_paths_and_drops_files_absent_at_the_graph_revision():
    changes = {"impact_available": True, "graph_commit": "h", "base": "b", "head": "h", "files": [
        {"status": "modified", "path": "a.py", "impact": ["x.py"], "comparison": {"base": {"state": "analyzed", "paths": []}, "head": {"state": "analyzed", "paths": ["x.py", "y.py"]}}},
        {"status": "deleted", "path": "gone.py", "impact": []}]}
    html = impact_chart(ctx(), changes, {})
    assert "may reach 2 files" in html and "gone.py" not in html
    assert impact_chart(ctx(), {**changes, "impact_available": False}, {}) == ""


def test_impact_chart_links_files_with_anchors():
    changes = {"impact_available": True, "files": [{"status": "modified", "path": "a.py", "impact": ["x.py", "y.py", "z.py"]}]}
    html = impact_chart(ctx(), changes, {"file:a.py": "f-a"})
    assert 'href="#f-a"' in html and "A change to a.py may reach 3 files (static candidates)" in html


def test_a_dataset_matched_to_two_tables_is_drawn_once():
    c = ctx()
    dataset = {"id": "d", "columns": [{"name": "c", "null_ratio": 0.5}]}
    assert null_chart(c, dataset) != "" and null_chart(c, dataset) == ""


def test_korean_overflow_counter_is_items_not_places():
    from arche_lib.i18n import translator
    from arche_lib.report_charts import context
    c = context(translator("ko"))
    assert c.strings["more"] == "외 {count}개"
    ds = {"id": "d", "columns": [{"name": f"c{n}", "null_ratio": (n + 1) / 20} for n in range(11)]}
    assert "외 3개" in null_chart(c, ds)


def test_risk_chart_without_hot_files_has_no_zone_or_note_and_lists_the_top_five_by_importers():
    files = [{"id": f"file:src/f{i}.py", "lines": 10 + i} for i in range(20)]
    fan_in = Counter({f"file:src/f{i}.py": 20 - i for i in range(12)})  # big importers are the small files
    html = risk_chart(ctx(), files, fan_in, {}, lambda p: False)
    assert 'class="chart-hot"' not in html and "Only highlighted" not in html
    rows = re.findall(r"<tr><td>([^<]*)</td>", html)
    assert rows == ["src/f0.py", "src/f1.py", "src/f2.py", "src/f3.py", "src/f4.py", "The 5 highest points are listed"]


def test_all_zero_null_chart_shows_one_line_even_outside_the_drawn_selection():
    limited = ctx()
    limited.null_allowed = set()  # null_selection never picks all-zero datasets
    html = null_chart(limited, {"id": "z", "columns": [{"name": "id", "null_ratio": 0.0}]})
    assert html == '<p class="chart-note">No empty values in the sampled columns</p>'
    assert null_chart(limited, {"id": "z", "columns": [{"name": "id", "null_ratio": 0.0}]}) == ""  # once per dataset


def test_tiny_null_ratios_show_below_a_tenth_of_a_percent_not_zero():
    html = null_chart(ctx(), {"id": "t", "columns": [{"name": "id", "null_ratio": 0.0003}, {"name": "x", "null_ratio": 0.0}]})
    assert "<figure" in html and "&lt;0.1% of column id is empty" in html and "<td>&lt;0.1%</td>" in html


def test_korean_takeaways_carry_no_backticks():
    from arche_lib import i18n
    keys = ["{ratio}% of column {column} is empty", "A change to {path} may reach {count} files (static candidates)"]
    assert all(k in i18n._KO and "`" not in i18n._KO[k] for k in keys)
