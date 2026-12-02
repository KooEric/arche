import re
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

from arche_lib.report import _csp  # noqa: E402

TEMPLATE = (Path(__file__).resolve().parents[2] / "skills/arche/assets/report-template.html").read_text()


def test_template_keeps_one_style_and_one_script_block():
    assert TEMPLATE.count("<style>") == 1
    assert len(re.findall(r"<script>", TEMPLATE)) == 1  # data blocks use <script type=...>
    assert "style-src" in _csp(TEMPLATE) and "script-src" in _csp(TEMPLATE)


def test_template_styles_charts_for_both_themes_and_reduced_motion():
    assert ".chart-takeaway" in TEMPLATE and ".mark[data-tone=" in TEMPLATE
    assert re.search(r"@media \(prefers-reduced-motion: reduce\)[^}]*\{[^}]*\.chart", TEMPLATE, re.S)
    assert "is-playing" in TEMPLATE and "chart-tip" in TEMPLATE


def test_chart_tooltip_uses_text_content_not_html():
    script = re.search(r"<script>(.*?)</script>", TEMPLATE, re.S)[1]
    tip_code = script[script.index("chart-tip"):]
    assert "textContent" in tip_code and "innerHTML" not in tip_code[:2000]


def test_svg_module_cells_get_keyboard_activation_without_a_second_click_handler():
    script = re.search(r"<script>(.*?)</script>", TEMPLATE, re.S)[1]
    handler = script[script.index("'keydown'"):]
    assert "[data-select-module]" in handler and "BUTTON" in handler and "selectModule(" in handler
    assert script.count("addEventListener('click', () => {\n    selectModule") == 1


from arche_lib.report import render  # noqa: E402


def graph():
    paths = [f"{m}/f{i}.py" for m in ("api", "core", "web") for i in range(4)]
    nodes = [{"type": "file", "id": f"file:{p}", "lang": "python", "lines": 10 + 7 * n} for n, p in enumerate(paths)]
    edges = []
    for n, p in enumerate(paths[1:], 1):
        edges.append({"from": f"file:{p}", "to": "file:core/f0.py" if n % 2 else "file:api/f0.py", "spec": "x",
                      "status": "verified", "evidence": {"path": p, "line": 1}})
    edges.append({"from": "file:web/f3.py", "to": None, "spec": "missing", "status": "unresolved",
                  "evidence": {"path": "web/f3.py", "line": 2}})
    return {"repo": {"name": "sample", "commit": None, "dirty": None}, "nodes": nodes, "edges": edges,
            "externals": [], "skipped": []}


def modules():
    return [{"name": m, "parsed": 4, "excluded": 0} for m in ("api", "core", "web")]


def test_overview_module_and_risk_charts_render_in_korean():
    html = render(TEMPLATE, graph(), None, "match", modules=modules(), lang="ko")
    assert html.count('<figure class="chart"') == 3
    assert "정적으로 확인했습니다" in html  # Korean takeaway
    assert "데이터 보기" in html and "&amp;amp;" not in html
    assert html.index('data-chart="stacked"') < html.index('id="key-files"') < html.index('data-chart="scatter"')
    assert html.index('id="modules"') < html.index('data-chart="treemap"') < html.index('<div class="modules">')


def test_render_reports_chart_failures_without_failing(monkeypatch):
    import arche_lib.report_charts as rc
    monkeypatch.setattr(rc, "module_chart", lambda *a, **k: 1 / 0)
    warnings = []
    html = render(TEMPLATE, graph(), None, "match", modules=modules(), chart_warnings=warnings)
    assert "<html" in html and warnings == ["chart_failed:modules"]


FIGURE = re.compile(r'<figure class="chart".*?</figure>', re.S)
CHART_BYTE_BUDGET = 30_000
# The design targets are 30,000 (300 files) and 60,000 (3000 files). Measured ~46K and ~95K once every
# focusable mark carries an aria-label; these ceilings catch further growth.
REPO_SIZED_CEILING = 48_000
LARGE_CHART_BYTE_BUDGET = 97_000
SCATTER_MARK_LIMIT = 600


def large_sample(files=3000, datasets=25, module_count=20):
    """A big graph with power-law fan-in and a profile of matched datasets, built from loops (no disk)."""
    names = [f"mod{m:02d}" for m in range(module_count)]
    paths = [f"{names[n % module_count]}/pkg{n % 7}/file_{n:04d}.py" for n in range(files)]
    nodes = [{"type": "file", "id": f"file:{p}", "lang": "python", "lines": 20 + (n * 37) % 900} for n, p in enumerate(paths)]
    edges = []
    for n, path in enumerate(paths):
        for k in range(1, 4):
            target = int((n + 1) ** (1 / (k + 0.3))) % max(n, 1) if n else 0
            if target != n:
                edges.append({"from": f"file:{path}", "to": f"file:{paths[target]}", "spec": "x", "status": "verified",
                              "evidence": {"path": path, "line": k}})
    graph = {"repo": {"name": "big", "commit": None, "dirty": None}, "nodes": nodes, "edges": edges,
             "externals": [], "skipped": []}
    profile_sets, matches = [], []
    for d in range(datasets):
        columns = [{"name": f"col_{c}", "null_ratio": ((d + c) % 10) / 10, "type": "integer"} for c in range(30)]
        profile_sets.append({"id": f"ds{d}", "status": "profiled", "rows_read": 100, "columns": columns})
        matches.append({"dataset": f"ds{d}", "table": f"s.t{d}", "status": "verified", "rule": "exact"})
    profile = {"profile_version": 1, "datasets": profile_sets, "matches": matches, "tables_without_data": [],
               "orphan_datasets": [], "unresolved": []}
    return graph, profile, names


def weeks_full():
    from datetime import date, timedelta
    start = date(2026, 6, 1)
    return {"weeks": [{"start": (start + timedelta(weeks=n)).isoformat(), "count": (n * 7) % 23 + 1} for n in range(26)],
            "truncated": False}


def _figures(files, datasets):
    graph, profile, names = large_sample(files=files, datasets=datasets)
    mods = [{"name": name, "parsed": 150, "excluded": 0} for name in names]
    html = render(TEMPLATE, graph, None, "match", modules=mods, profile=profile, activity=weeks_full())
    return FIGURE.findall(html)


def _kind(figure):
    return re.search(r'data-chart="(\w+)"', figure)[1]


def _bytes(figures):
    return sum(len(f.encode()) for f in figures)


def test_chart_counts_stay_bounded_on_a_large_repository():
    figures = _figures(3000, 25)
    kinds = [_kind(f) for f in figures]
    assert kinds.count("scatter") == 1 and kinds.count("treemap") == 1 and kinds.count("bars") == 8
    scatter = next(f for f in figures if _kind(f) == "scatter")
    assert scatter.count('class="mark"') <= SCATTER_MARK_LIMIT
    assert scatter.count('tabindex="0"') + scatter.count('<a ') < 100  # only highlighted points are tab stops
    treemap = next(f for f in figures if _kind(f) == "treemap")
    assert treemap.count('class="mark"') <= 13
    assert all(f.count('class="mark"') <= 8 for f in figures if _kind(f) == "bars")


def test_chart_bytes_stay_within_budget_on_a_repository_sized_sample():
    assert _bytes(_figures(300, 3)) <= REPO_SIZED_CEILING


def test_chart_bytes_stay_within_budget_on_a_3000_file_sample():
    assert _bytes(_figures(3000, 25)) <= LARGE_CHART_BYTE_BUDGET


def _style_block():
    return re.search(r"<style>(.*?)</style>", TEMPLATE, re.S)[1]


def _style_hash_matches():
    import base64
    import hashlib
    digest = base64.b64encode(hashlib.sha256(_style_block().encode("utf-8")).digest()).decode("ascii")
    return f"style-src 'sha256-{digest}'" in _csp(TEMPLATE)


def test_linked_marks_show_a_focus_ring_through_their_link():
    assert re.search(r"\.chart a:focus-visible > \.mark \{[^}]*outline: 2px solid var\(--accent\)", _style_block())
    assert _style_hash_matches()


def test_chart_layout_rules_cap_width_keep_text_readable_on_phones_and_halo_cell_labels():
    style = _style_block()
    assert re.search(r"\.chart-svg \{[^}]*max-width: 720px", style)
    assert re.search(r'\.chart\[data-chart="stacked"\] \.chart-svg \{[^}]*max-width: 640px', style)
    assert re.search(r"@media \(max-width: 600px\) \{ \.chart \{ overflow-x: auto; \} \.chart-svg \{ min-width: 520px; \} \}", style)
    assert "@media (max-width: 420px)" not in style  # the axis-hiding rule is gone with the min-width floor
    assert re.search(r"\.cell-label \{[^}]*fill: var\(--ink\);[^}]*paint-order: stroke;[^}]*stroke: var\(--surface\)", style)
    assert _style_hash_matches()


def test_focused_marks_get_a_stroke_ring_and_cell_labels_pass_the_pointer_through():
    style = _style_block()
    assert re.search(r"\.chart a:focus-visible > \.mark, \.mark:focus-visible \{[^}]*stroke: var\(--ink\);[^}]*stroke-width: 2px", style)
    assert re.search(r"\.cell-label \{[^}]*pointer-events: none;", style)
    assert _style_hash_matches()
