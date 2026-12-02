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
