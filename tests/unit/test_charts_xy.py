import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

from arche_lib.charts import Ids  # noqa: E402
from arche_lib.charts_xy import scatter, squarify, treemap  # noqa: E402


def test_squarify_areas_match_values_and_fill_the_box():
    rects = squarify([6, 6, 4, 3, 2, 2, 1], 0, 0, 600, 400)
    areas = [w * h for _, _, w, h in rects]
    assert sum(areas) == pytest.approx(240000, rel=1e-6)
    assert areas[0] / areas[-1] == pytest.approx(6, rel=1e-6)


def test_treemap_folds_the_rest_into_other():
    items = [{"label": f"m{i}", "value": 20 - i} for i in range(15)]
    html = treemap(Ids(), items, title="t", takeaway="k", unit="lines", other_label="Other", labels=("Module", "Lines"))
    assert html.count('class="mark') == 13 and ">Other<" in html


def test_scatter_shades_the_hot_corner_and_labels_at_most_five():
    pts = [{"label": f"f{i}", "x": i, "y": i} for i in range(1, 51)]
    html = scatter(Ids(), pts, title="t", takeaway="k", x_label="Lines", y_label="Importers", hot=(40, 40), labels=("File", "Lines · Importers"))
    assert 'class="chart-hot"' in html
    assert 1 <= html.count('class="point-label"') <= 5  # neighbours on the diagonal overlap and are skipped
    spread = [{"label": f"f{i}", "x": i, "y": 10} for i in range(1, 40)] + [{"label": f"h{k}", "x": 50, "y": 100 * k} for k in range(1, 8)]
    html = scatter(Ids(), spread, title="t", takeaway="k", x_label="x", y_label="y", hot=(45, 50), labels=("a", "b"))
    assert html.count('class="point-label"') == 5


def test_scatter_samples_large_inputs_but_keeps_hot_points():
    pts = [{"label": f"f{i:05}", "x": i, "y": 1} for i in range(5000)] + [{"label": "hub", "x": 9999, "y": 900}]
    html = scatter(Ids(), pts, title="t", takeaway="k", x_label="x", y_label="y", hot=(9000, 800), labels=("a", "b"))
    assert html.count('class="mark') <= 600 and "hub" in html and "Showing 600 of 5,001 points" in html


def test_degenerate_inputs_draw_without_error():
    assert treemap(Ids(), [{"label": "only", "value": 5}], title="t", takeaway="", unit="", other_label="Other", labels=("a", "b")).count('class="mark') == 1
    flat = scatter(Ids(), [{"label": "a", "x": 0, "y": 0}, {"label": "b", "x": 10, "y": 0}], title="t", takeaway="", x_label="x", y_label="y", hot=None, labels=("a", "b"))
    assert flat.count('class="mark') == 2 and "nan" not in flat.lower()
    assert scatter(Ids(), [], title="t", takeaway="", x_label="x", y_label="y", hot=None, labels=("a", "b")) == ""


def test_scatter_uses_log_axis_only_for_wide_ranges_and_escapes_labels():
    pts = [{"label": "<b>", "x": 1, "y": 0}, {"label": "c", "x": 10000, "y": 5}]
    html = scatter(Ids(), pts, title="t", takeaway="", x_label="x", y_label="y", hot=(0, 0), labels=("a", "b"))
    assert "&lt;b&gt;" in html and "<b>" not in html and "style=" not in html
    assert "inf" not in html.lower()


def test_only_highlighted_points_are_interactive_and_listed():
    pts = [{"label": f"f{i}", "x": i, "y": i} for i in range(1, 51)]
    html = scatter(Ids(), pts, title="t", takeaway="k", x_label="x", y_label="y", hot=(45, 45), labels=("a", "b"))
    assert html.count('tabindex="0"') == 6 and html.count("data-tip=") == 6
    assert '<g aria-hidden="true">' in html and html.count('r="3"') == 44
    assert "Only highlighted files are listed" in html and "<td>f1</td>" not in html and "<td>f50</td>" in html


def test_scatter_labels_keep_the_path_tail_and_skip_overlaps():
    import re
    base = "skills/arche/scripts/arche_lib/"
    pts = [{"label": f"f{i}", "x": i, "y": 1} for i in range(1, 40)]
    pts += [{"label": base + "graph.py", "x": 900, "y": 14}, {"label": base + "report.py", "x": 905, "y": 14},
            {"label": base + "charts.py", "x": 100, "y": 30}]
    html = scatter(Ids(), pts, title="t", takeaway="k", x_label="x", y_label="y", hot=(50, 10), labels=("a", "b"))
    shown = re.findall(r'<text class="point-label"[^>]*>([^<]*)</text>', html)
    assert len(shown) == 2 and len(set(shown)) == 2  # the two same-height neighbours would overlap
    assert all(s.startswith("…/") or "/" not in s for s in shown)


def test_scatter_y_title_has_its_own_band_above_the_top_tick():
    import re
    pts = [{"label": f"f{i}", "x": i, "y": i} for i in range(1, 30)]
    html = scatter(Ids(), pts, title="t", takeaway="k", x_label="X", y_label="Importers", hot=None, labels=("a", "b"))
    title = re.search(r'<text class="chart-axis" x="([\d.]+)" y="([\d.]+)"[^>]*>Importers</text>', html)
    assert title and float(title[1]) == 0 and float(title[2]) == 12 and 'text-anchor' not in title[0]
    tick_ys = [float(y) for y in re.findall(r'<text class="chart-axis" x="42" y="([\d.]+)" text-anchor="end">', html)]
    assert tick_ys and min(tick_ys) - 11 >= float(title[2])  # the top tick label starts below the title's baseline


def test_treemap_cell_labels_use_their_own_halo_class():
    html = treemap(Ids(), [{"label": "core", "value": 10}, {"label": "web", "value": 8}], title="t", takeaway="",
                   unit="", other_label="Other", labels=("a", "b"))
    assert html.count('class="cell-label"') == 2 and 'class="chart-label"' not in html


def test_scatter_without_highlights_says_its_table_is_the_top_points():
    pts = [{"label": f"f{i}", "x": i, "y": i} for i in range(1, 30)]
    html = scatter(Ids(), pts, title="t", takeaway="k", x_label="X", y_label="Y", hot=None, labels=("a", "b"))
    assert "<td>The 5 highest points are listed</td>" in html and "<td>f29</td>" in html and "<td>f20</td>" not in html


def test_fit_path_skips_empty_segments():
    from arche_lib.charts import fit_path
    shortened = fit_path("a_very_long_prefix_folder_name//module_file.py", 28)
    assert "//" not in shortened and shortened.endswith("module_file.py") and shortened.startswith("…/")
