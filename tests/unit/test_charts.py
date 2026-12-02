import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

from arche_lib.charts import Ids, bars, columns, fit_label, nice_ticks, stacked  # noqa: E402

LABELS = ("Name", "Value")


def test_empty_input_draws_nothing():
    assert bars(Ids(), [], title="t", takeaway="k", unit="", labels=LABELS) == ""
    assert stacked(Ids(), [{"label": "a", "value": 0}], title="t", takeaway="k", labels=LABELS) == ""


def test_bar_lengths_are_proportional():
    html = bars(Ids(), [{"label": "a", "value": 10}, {"label": "b", "value": 5}], title="t", takeaway="k", unit="", labels=LABELS)
    widths = [float(w) for w in re.findall(r'class="mark[^"]*"[^>]*\swidth="([\d.]+)"', html)]
    assert widths[0] == pytest.approx(2 * widths[1], rel=0.01)


def test_figure_has_takeaway_title_desc_and_table():
    html = bars(Ids(), [{"label": "a", "value": 1}, {"label": "b", "value": 2}], title="Size", takeaway="b is larger", unit="lines", labels=LABELS)
    assert '<figcaption class="chart-takeaway">b is larger</figcaption>' in html
    assert 'role="img"' in html and "<title id=" in html and "<desc id=" in html
    assert html.count("<tr>") == 3  # header + 2 rows


def test_labels_are_escaped_and_csp_safe():
    html = bars(Ids(), [{"label": '<script>"x"', "value": 1}], title="t", takeaway="k", unit="", labels=LABELS)
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "style=" not in html and not re.search(r"\son[a-z]+=", html)


def test_ids_are_unique_across_figures():
    ids = Ids()
    html = "".join(bars(ids, [{"label": "a", "value": 1}], title="t", takeaway="k", unit="", labels=LABELS) for _ in range(20))
    found = re.findall(r'\sid="([^"]+)"', html)
    assert len(found) == len(set(found))


def test_labels_truncate_by_display_width():
    assert fit_label("abcdef", 4) == "abc…"
    assert fit_label("주문상세테이블", 6) == "주문…"
    assert fit_label("short", 28) == "short"


def test_nice_ticks():
    assert nice_ticks(87) == [0, 20, 40, 60, 80, 100]
    assert nice_ticks(0.31) == [0, 0.1, 0.2, 0.3, 0.4]


def test_links_and_module_selection():
    html = bars(Ids(), [{"label": "a", "value": 1, "href": "#file-3"}, {"label": "m", "value": 2, "select": "skills"}],
                title="t", takeaway="k", unit="", labels=LABELS)
    assert '<a class="mark-link" href="#file-3"' in html
    assert 'data-select-module="skills"' in html and 'role="button"' in html


def test_bad_values_are_dropped_from_drawing_only():
    html = bars(Ids(), [{"label": "a", "value": float("nan")}, {"label": "b", "value": 3}], title="t", takeaway="k", unit="", labels=LABELS)
    assert html.count('class="mark') == 1 and html.count("<tr>") == 3


def test_stacked_segments_fill_the_width_and_columns_draw_each_period():
    s = stacked(Ids(), [{"label": "v", "value": 3, "tone": "accent"}, {"label": "u", "value": 1, "tone": "bad"}], title="t", takeaway="k", labels=LABELS)
    widths = [float(w) for w in re.findall(r'class="mark[^"]*"[^>]*\swidth="([\d.]+)"', s)]
    assert sum(widths) == pytest.approx(640, abs=1)
    c = columns(Ids(), [{"label": f"W{i}", "value": i} for i in range(26)], title="t", takeaway="k", labels=LABELS)
    assert c.count('class="mark') == 25  # a zero week draws no bar but keeps its table row


def test_strings_override_and_defaults():
    items = [{"label": f"n{i}", "value": i + 1} for i in range(8)]
    en = bars(Ids(), items, title="t", takeaway="k", unit="", labels=LABELS, limit=3)
    assert "Show data" in en and "+5 more" in en
    ko = bars(Ids(), items, title="t", takeaway="k", unit="", labels=LABELS, limit=3,
              strings={"show_data": "데이터 보기", "more": "+{count}개 더"})
    assert "데이터 보기" in ko and "+5개 더" in ko
    assert html_rows(en) == 9  # the table keeps every item


def html_rows(html):
    return html.count("<tr>")


def test_empty_takeaway_falls_back_to_title():
    html = bars(Ids(), [{"label": "a", "value": 1}], title="Sizes", takeaway="", unit="", labels=LABELS)
    assert '<figcaption class="chart-takeaway">Sizes</figcaption>' in html


def test_desc_is_limited_and_escaped_once():
    items = [{"label": "a&b", "value": i + 1} for i in range(8)]
    html = bars(Ids(), items, title="t&t", takeaway="x<y", unit="", labels=LABELS)
    assert "&amp;amp;" not in html and "x&lt;y" in html and "t&amp;t" in html
    desc = re.search(r"<desc[^>]*>(.*?)</desc>", html).group(1)
    assert "+3 more" in desc


def test_linked_mark_has_one_tab_stop_with_the_tip_on_the_link():
    html = bars(Ids(), [{"label": "a.py", "value": 3, "href": "#file-a", "tip": "a.py: 3"}],
                title="t", takeaway="k", unit="", labels=LABELS)
    link = re.search(r"<a [^>]*>", html)[0]
    assert 'href="#file-a"' in link and 'data-tip="a.py: 3"' in link and 'class="mark-link"' in link
    assert html.count('tabindex="0"') == 0  # the <a href> itself is the only tab stop
    shape = re.search(r"<a [^>]*>(<rect [^>]*/>)</a>", html)[1]
    assert "data-tip" not in shape and "tabindex" not in shape


def test_unlinked_mark_keeps_its_own_tab_stop():
    html = bars(Ids(), [{"label": "a", "value": 3}], title="t", takeaway="k", unit="", labels=LABELS)
    assert html.count('tabindex="0"') == 1 and "<a " not in html


def test_fit_path_keeps_the_tail_so_sibling_files_stay_distinct():
    from arche_lib.charts import fit_path
    a = fit_path("skills/arche/scripts/arche_lib/report.py", 28)
    b = fit_path("skills/arche/scripts/arche_lib/report_charts.py", 28)
    assert a == "…/arche_lib/report.py" and b.endswith("/report_charts.py") and b.startswith("…")
    assert a != b
    assert fit_path("short.py", 28) == "short.py"
    assert fit_path("a/" + "x" * 40 + ".py", 12).startswith("x") and len(fit_path("a/" + "x" * 40 + ".py", 12)) == 12


def test_bars_cut_path_labels_from_the_front_when_asked():
    items = [{"label": f"src/main/java/com/example/service/{name}.java", "value": v} for name, v in (("Orders", 3), ("Users", 2))]
    html = bars(Ids(), items, title="t", takeaway="k", unit="", labels=LABELS, path_labels=True)
    shown = re.findall(r'<text class="chart-label"[^>]*>([^<]*)</text>', html)
    assert len(set(shown)) == 2 and all(s.startswith("…") for s in shown)


def test_percent_unit_has_no_space():
    html = bars(Ids(), [{"label": "c", "value": 80}], title="t", takeaway="k", unit="%", labels=LABELS)
    assert ">80%</text>" in html and "<td>80%</td>" in html and "80 %" not in html


def test_bars_show_a_value_text_override_in_the_label_and_table():
    html = bars(Ids(), [{"label": "c", "value": 0.03, "shown": "<0.1"}], title="t", takeaway="k", unit="%", labels=LABELS)
    assert "&lt;0.1%</text>" in html and "<td>&lt;0.1%</td>" in html


def test_every_focusable_mark_has_an_accessible_name():
    items = [{"label": "a", "value": 3, "href": "#f-a"}, {"label": "b", "value": 2}]
    html = bars(Ids(), items, title="t", takeaway="k", unit="lines", labels=LABELS)
    assert '<a class="mark-link" href="#f-a" data-tip="a: 3 lines" aria-label="a: 3 lines">' in html
    assert re.search(r'<rect [^>]*tabindex="0" data-tip="b: 2 lines" aria-label="b: 2 lines"', html)


def test_bar_tips_carry_the_unit_and_percent_share():
    html = bars(Ids(), [{"label": "a", "value": 1}, {"label": "b", "value": 3}], title="t", takeaway="k",
                unit="", percent=True, labels=LABELS)
    assert 'data-tip="b: 75%"' in html
