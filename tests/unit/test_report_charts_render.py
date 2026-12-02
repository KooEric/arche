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
