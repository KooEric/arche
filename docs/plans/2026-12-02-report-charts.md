# 리포트 차트 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `report.html`의 주요 섹션마다 결론 문장이 붙은 정적 SVG 차트를 넣는다. 섹션은 개요, 모듈, 핵심 파일, 이력, 테이블, 변경이다.

**Architecture:** 코드는 세 층으로 나눈다.
- `charts.py`와 `charts_xy.py`: 숫자를 받아 `<figure>` HTML을 만드는 순수 함수들이다. 리포트 도메인은 모른다.
- `report_charts.py`: graph, profile, changes, 주별 커밋에서 차트 데이터와 결론 문장을 만든다.
- `report.py`, `report_data.py`, `render.py`: 이 함수들을 부르기만 한다.

CSS와 JS는 템플릿의 기존 `<style>` 블록과 `<script>` 블록에 더한다. 그래서 CSP 코드는 바뀌지 않는다.

설계 문서는 차트 함수를 `charts.py` 하나에 두라고 했다. 이 계획은 400줄 상한을 지키려고 2차원 배치(treemap, 산점도)를 `charts_xy.py`로 나눈다. 책임과 인터페이스는 같다.

**Tech Stack:** Python 3.9+ 표준 라이브러리, pytest, 템플릿 안의 vanilla JS와 CSS.

**Spec:** [docs/specs/2026-12-02-report-charts-design.md](../specs/2026-12-02-report-charts-design.md)

## Global Constraints

- Python 3.9에서 동작해야 한다. `match` 문, 런타임 `X | Y` 타입 표기, 3.10 이상 전용 API는 쓰지 않는다. 표준 라이브러리만 쓴다(`tests/test_stdlib_only.py`).
- 외부 차트 라이브러리, CDN, 웹 폰트, 새 `<style>` 블록, 새 `<script>` 블록은 쓰지 않는다. 템플릿의 기존 블록에만 더한다.
- 차트 출력에 `style=` 속성과 `on*=` 속성이 있으면 안 된다. CSP가 `default-src 'none'`이기 때문이다. 기하는 프레젠테이션 속성으로, 색은 `class`와 `data-tone`으로 정한다.
- `report.py`는 800줄 미만을 유지한다(현재 741줄, `tests/unit/test_report_size.py`). 새 모듈은 각각 400줄 안팎으로 둔다.
- 색은 기존 토큰만 쓴다. 상태색은 `--accent`, `--warn`, `--bad`, 범주색은 `--c0`부터 `--c5`다. 새 토큰을 만들면 라이트와 다크 양쪽에 정의하고, 배경 대비 3:1 이상을 맞춘다.
- 모든 문자열은 `i18n.T()`를 거친다. 한국어는 `i18n._KO`에 영어 원문을 키로 더한다. 자리표시는 `{name}` 형식이고 `.format()`으로 채운다(기존 `"+{count} more"` 방식).
- 라벨, 경로, 컬럼 이름은 모두 `html.escape`를 거친다.
- 결론 문장에서 추정 값은 "candidate"나 "possible"(한국어로는 "후보")로 쓴다. `verified`가 아닌 것을 확정처럼 쓰지 않는다.
- 차트 하나가 실패해도 리포트는 만든다. 실패는 `chart_warnings`에 `chart_failed:<name>`으로 남긴다.
- 크기 예산: 차트 여섯 종을 합쳐 리포트 증가 30KB 이하, `render.py` 시간 증가 5% 이하.
- 커밋 메시지는 `feat:`, `test:`, `docs:`, `chore:` 접두사에 영어 한 문장으로 쓴다.
- 모든 명령은 worktree 루트 `/Users/koo/dev/Arche/.claude/worktrees/report-charts`에서 실행한다.

## Review Focus

1. **한 리포트에 차트가 여럿일 때 SVG id가 겹친다.** null 차트가 최대 20개라서 `<title id>`와 `<desc id>`가 반복되면 스크린 리더가 엉뚱한 차트를 읽는다. id는 렌더 한 번 안에서 유일해야 한다. → Task 1 `test_ids_are_unique_across_figures`
2. **긴 경로와 한글 라벨이 SVG 밖으로 넘친다.** `skills/arche/scripts/arche_lib/langs/...`나 한글 컬럼명 같은 라벨은 표시 폭을 기준으로 줄여야 한다. 한글과 전각 문자는 폭 2로 센다. 줄일 때는 끝에 `…`을 붙이고, 툴팁과 데이터 표에는 원문 전체를 남긴다. → Task 1 `test_labels_truncate_by_display_width`
3. **값이 0이거나 하나뿐인 경우.** fan-in이 전부 0인 산점도, 모듈이 하나인 treemap, 커밋이 한 주에만 있는 경우에 0으로 나누거나 로그 축에서 0을 만나도 깨지면 안 된다. → Task 2 `test_degenerate_inputs_draw_without_error`
4. **테이블 이름에 특수문자가 들어간 앵커.** `{}_marts.orders`, `"Order Items"`, 한글 테이블명 같은 이름도 유효하고 유일한 `id`가 되어야 한다. → Task 6 `test_table_ids_are_valid_and_unique`
5. **큰 레포에서 크기가 폭증한다.** 파일 수천 개짜리 레포에서도 산점도 점은 2,000개 이하, treemap 칸은 13개 이하(12개와 "기타"), null 차트는 20개 이하여야 한다. 차트 HTML 합계는 30KB 이하다. → Task 7 `test_chart_bytes_stay_within_budget`

---

## File Structure

| 파일 | 책임 |
|---|---|
| `skills/arche/scripts/arche_lib/charts.py` (신규) | 공통 `<figure>` 틀, id 발급기, 눈금, 라벨 줄이기, `bars`, `stacked`, `columns` |
| `skills/arche/scripts/arche_lib/charts_xy.py` (신규) | 2차원 배치가 필요한 `treemap`(squarified)과 `scatter` |
| `skills/arche/scripts/arche_lib/report_charts.py` (신규) | 리포트 데이터를 차트 입력으로 바꾸고 결론 문장 규칙을 적용한다. 실패를 격리한다 |
| `skills/arche/scripts/arche_lib/report.py` | 섹션 본문에 차트를 끼우는 호출과 `render()`의 새 키워드 인자 |
| `skills/arche/scripts/arche_lib/report_data.py` | 테이블 블록의 `id`, 데이터셋별 null 차트 |
| `skills/arche/scripts/arche_lib/gitinfo.py` | `weekly_commits()` |
| `skills/arche/scripts/render.py` | 주별 커밋 전달, 요약의 `chart_warnings` |
| `skills/arche/scripts/arche_lib/i18n.py` | 차트 문자열의 한국어 |
| `skills/arche/assets/report-template.html` | 차트 CSS, 툴팁/재생/모듈 선택 JS |
| `evals/synthetic_repo.py` (신규) | 시드를 고정한 3,000파일 합성 레포 생성기(속도 측정용) |
| 테스트 | `tests/unit/test_charts.py`, `test_charts_xy.py`, `test_report_charts.py`, `test_report_charts_render.py`, `test_gitinfo_weekly.py` |

**공통 테스트 헤더**(기존 테스트와 같은 방식):

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))
```

---

### Task 1: 차트 틀과 1차원 차트 (`charts.py`)

**Files:**
- Create: `skills/arche/scripts/arche_lib/charts.py`
- Test: `tests/unit/test_charts.py`

**Interfaces:**
- Produces:
  - `class Ids: def __init__(self, prefix: str = "c"); def next(self) -> str`: `"c1"`, `"c2"`처럼 렌더 한 번 안에서 유일한 id를 준다.
  - `Item = dict`: 키는 `label: str`, `value: float`이고, 선택 키로 `href: str`(`"#file-3"`), `select: str`(모듈 이름), `tone: str`(`"accent"|"warn"|"bad"|"c0".."c5"`), `tip: str`이 있다.
  - `figure(ids: Ids, kind: str, title: str, takeaway: str, svg_body: str, height: int, desc: str, table: list[tuple[str, str]], headers: tuple[str, str], note: str = "") -> str`
  - `nice_ticks(maximum: float, count: int = 4) -> list[float]`: 1, 2, 5 배수 눈금이다. 0부터 시작하고 마지막 값은 maximum 이상이다.
  - `fit_label(text: str, width: int) -> str`: 표시 폭을 기준으로 줄인다. 한글과 전각 문자는 폭 2로 센다(`unicodedata.east_asian_width`가 `W`나 `F`). 넘치면 끝에 `…`을 붙인다.
  - `mark(shape: str, attrs: dict, item: Item) -> str`: `<a href>`로 감싸기, `data-select-module`과 `role="button"`, `tabindex="0"`, `data-tip`을 한 곳에서 처리한다.
  - `bars(ids, items: list[Item], *, title, takeaway, unit: str, limit: int = 12, percent: bool = False, labels: tuple[str, str]) -> str`
  - `stacked(ids, items: list[Item], *, title, takeaway, labels: tuple[str, str]) -> str`
  - `columns(ids, items: list[Item], *, title, takeaway, labels: tuple[str, str], note: str = "") -> str`
  - 상수: `WIDTH = 640`, `DESC_LIMIT = 5`, `LABEL_WIDTH = 28`
  - 모든 함수는 그릴 값이 없으면(`items`가 비었거나 합이 0 이하) `""`를 돌려준다. 입력에서 음수, NaN, inf는 그림에서 빼고 표에만 남긴다.

- [ ] **Step 1: 실패하는 테스트를 쓴다**

```python
from arche_lib.charts import Ids, bars, columns, fit_label, nice_ticks, stacked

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
    assert '<a href="#file-3">' in html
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
```

(`import re, pytest`는 파일 머리에 둔다.)

- [ ] **Step 2: 테스트를 돌려 실패를 확인한다**

Run: `python3 -m pytest tests/unit/test_charts.py -q`
Expected: FAIL. `ModuleNotFoundError: arche_lib.charts`가 나와야 한다.

- [ ] **Step 3: `charts.py`를 구현한다**

`figure()`가 다음 구조를 만든다(설계 문서의 "차트 공통 형식" 그대로다).

```
<figure class="chart" data-chart="{kind}">
  <figcaption class="chart-takeaway">…</figcaption>
  <svg class="chart-svg" viewBox="0 0 640 {height}" role="img" aria-labelledby="{t} {d}">
    <title id="{t}">…</title><desc id="{d}">…</desc>…
  </svg>
  {note}
  <details class="chart-data"><summary>{T("Show data")}</summary><table>…</table></details>
</figure>
```

- takeaway가 빈 문자열이면 figcaption에 title을 넣는다.
- `desc`는 상위 `DESC_LIMIT`개를 쓰고 나머지는 `"+{count} more"`로 묶는다.
- 막대의 기준선 쪽 끝은 `data-origin="left"` 또는 `"bottom"`으로 표시한다(CSS 애니메이션이 쓴다).
- 숫자는 소수 첫째 자리까지 쓴다.
- `charts.py`는 `i18n`을 직접 import하지 않는다. "Show data"와 "+{count} more" 같은 문구는 호출자가 `strings: dict` 인자로 넘긴다. 기본값은 영어로 둔다. 시그니처는 위 목록에 `strings: Optional[dict] = None`을 덧붙인 형태다.

- [ ] **Step 4: 테스트를 돌려 통과를 확인한다**

Run: `python3 -m pytest tests/unit/test_charts.py tests/test_stdlib_only.py -q`
Expected: PASS

- [ ] **Step 5: 커밋한다**

```bash
git add skills/arche/scripts/arche_lib/charts.py tests/unit/test_charts.py
git commit -m "feat: draw bar, stacked and column charts as CSP-safe SVG figures with a takeaway and a data table"
```

---

### Task 2: treemap과 산점도 (`charts_xy.py`)

**Files:**
- Create: `skills/arche/scripts/arche_lib/charts_xy.py`
- Test: `tests/unit/test_charts_xy.py`

**Interfaces:**
- Consumes: Task 1의 `Ids`, `Item`, `figure`, `fit_label`, `mark`, `nice_ticks`
- Produces:
  - `treemap(ids, items: list[Item], *, title, takeaway, unit: str, limit: int = 12, other_label: str, labels, strings=None) -> str`: 상위 `limit`개를 그리고 나머지는 `other_label` 칸 하나로 합친다. 칸이 가로 48px 미만이거나 세로 18px 미만이면 라벨을 생략한다.
  - `Point = dict`: 키는 `label`, `x: float`, `y: float`이고 선택 키로 `href`, `tip`이 있다.
  - `scatter(ids, points: list[Point], *, title, takeaway, x_label: str, y_label: str, hot: tuple[float, float] | None, label_limit: int = 5, max_points: int = 2000, labels, strings=None) -> str`
    - `hot=(x0, y0)`이면 x ≥ x0이고 y ≥ y0인 구역을 `class="chart-hot"` 사각형으로 칠한다. 그 안의 점 중 y가 큰 순으로 최대 `label_limit`개에 라벨을 단다.
    - 로그 축은 축별로 정한다. 그 축의 양수 최대/최소 비가 100을 넘을 때만 log10 축을 쓴다. 0 이하 값은 축 최솟값에 붙인다.
    - 점이 `max_points`를 넘으면 hot 구역의 점은 모두 남긴다. 나머지는 label 정렬 순서로 균등 간격으로 뽑는다. 이때 `note`에 `"Showing {shown} of {total} points"`를 넣는다.
  - `squarify(values: list[float], x: float, y: float, w: float, h: float) -> list[tuple[float, float, float, float]]`: 공개 함수로 두어 테스트할 수 있게 한다.

- [ ] **Step 1: 실패하는 테스트를 쓴다**

```python
from arche_lib.charts import Ids
from arche_lib.charts_xy import scatter, squarify, treemap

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
    assert html.count('class="point-label"') == 5

def test_scatter_samples_large_inputs_but_keeps_hot_points():
    pts = [{"label": f"f{i:05}", "x": i, "y": 1} for i in range(5000)] + [{"label": "hub", "x": 9999, "y": 900}]
    html = scatter(Ids(), pts, title="t", takeaway="k", x_label="x", y_label="y", hot=(9000, 800), labels=("a", "b"))
    assert html.count('class="mark') <= 2000 and "hub" in html and "Showing 2,000 of 5,001 points" in html

def test_degenerate_inputs_draw_without_error():
    assert treemap(Ids(), [{"label": "only", "value": 5}], title="t", takeaway="", unit="", other_label="Other", labels=("a", "b")).count('class="mark') == 1
    flat = scatter(Ids(), [{"label": "a", "x": 0, "y": 0}, {"label": "b", "x": 10, "y": 0}], title="t", takeaway="", x_label="x", y_label="y", hot=None, labels=("a", "b"))
    assert flat.count('class="mark') == 2 and "nan" not in flat.lower()
    assert scatter(Ids(), [], title="t", takeaway="", x_label="x", y_label="y", hot=None, labels=("a", "b")) == ""
```

- [ ] **Step 2: 테스트를 돌려 실패를 확인한다**

Run: `python3 -m pytest tests/unit/test_charts_xy.py -q`
Expected: FAIL. `ModuleNotFoundError: arche_lib.charts_xy`가 나와야 한다.

- [ ] **Step 3: `charts_xy.py`를 구현한다**

`squarify`는 Bruls, Huizing, van Wijk의 squarified 알고리즘이다. 값을 내림차순으로 받아, 짧은 변을 따라 한 줄씩 채운다. 칸을 하나 더했을 때 그 줄의 최악 가로세로비가 나빠지면 줄을 닫는다. treemap과 산점도 모두 Task 1의 `figure()`로 감싼다.

- [ ] **Step 4: 테스트를 돌려 통과를 확인한다**

Run: `python3 -m pytest tests/unit/test_charts.py tests/unit/test_charts_xy.py -q`
Expected: PASS

- [ ] **Step 5: 커밋한다**

```bash
git add skills/arche/scripts/arche_lib/charts_xy.py tests/unit/test_charts_xy.py
git commit -m "feat: draw squarified treemaps and scatter plots with a shaded hot corner and bounded point counts"
```

---

### Task 3: 템플릿의 차트 CSS와 JS

**Files:**
- Modify: `skills/arche/assets/report-template.html`. 기존 `<style>`의 끝과 기존 `<script>`의 끝에 더한다.
- Test: `tests/unit/test_report_charts_render.py` (신규, 이후 Task에서 계속 늘린다)

**Interfaces:**
- Consumes: Task 1과 Task 2가 내는 클래스와 속성이다. `.chart`, `.chart-takeaway`, `.chart-svg`, `.chart-data`, `.chart-hot`, `.chart-note`, `.mark[data-tone]`, `.mark[data-origin]`, `.axis`, `.grid`, `.point-label`, `[data-tip]`, `[data-select-module]`
- Produces:
  - CSS 클래스 `.chart.is-playing`: JS가 붙이고, 이 클래스가 있을 때만 애니메이션이 재생된다.
  - 툴팁 요소 `#chart-tip`: JS가 한 번만 만든다.
  - 이벤트 위임: SVG 안의 `[data-select-module]`을 클릭하거나 그 위에서 Enter나 Space를 누르면 기존 모듈 필터를 실행한다. 기존 `.module` 버튼의 `data-select-module` 처리 함수를 재사용한다.

- [ ] **Step 1: 실패하는 테스트를 쓴다**

```python
import re
from arche_lib.report import _csp

TEMPLATE = (Path(__file__).resolve().parents[2] / "skills/arche/assets/report-template.html").read_text()

def test_template_keeps_one_style_and_one_script_block():
    assert TEMPLATE.count("<style>") == 1
    assert len(re.findall(r"<script>", TEMPLATE)) == 1  # data blocks use <script type=...>

def test_template_styles_charts_for_both_themes_and_reduced_motion():
    assert ".chart-takeaway" in TEMPLATE and ".mark[data-tone=" in TEMPLATE
    assert re.search(r"@media \(prefers-reduced-motion: reduce\)[^}]*\{[^}]*\.chart", TEMPLATE, re.S)
    assert "is-playing" in TEMPLATE and "chart-tip" in TEMPLATE

def test_chart_tooltip_uses_text_content_not_html():
    script = re.search(r"<script>(.*?)</script>", TEMPLATE, re.S)[1]
    tip_code = script[script.index("chart-tip"):]
    assert "textContent" in tip_code and "innerHTML" not in tip_code[:2000]
```

- [ ] **Step 2: 테스트를 돌려 실패를 확인한다**

Run: `python3 -m pytest tests/unit/test_report_charts_render.py -q`
Expected: FAIL. `.chart-takeaway`가 템플릿에 없어서 실패해야 한다.

- [ ] **Step 3: CSS를 더한다**

- 차트 카드는 `.card`와 같은 표면, 테두리, 둥근 모서리를 쓴다.
- 결론 문장은 본문보다 한 단계 크게, 굵기 600으로 둔다.
- 축과 격자는 `--line` 계열 색이다. 마크 색은 `[data-tone]`에 따라 토큰에 연결한다.
- 기본 상태는 최종 모양이다. `.chart.is-playing .mark[data-origin="left"]`일 때만 `scaleX(0)`에서 `1`로 300ms 커진다. `bottom`은 `scaleY`, 그 밖은 `opacity`다.
- `transform-box: fill-box`를 쓰고, `transform-origin`은 data-origin에 맞춘다.
- `prefers-reduced-motion: reduce`이면 animation과 transition을 끈다.
- `@media (max-width: 420px)`이면 `.axis text`와 `.point-label`을 숨긴다.
- `.mark:focus-visible`에는 기존 포커스 링을 쓴다.
- `#chart-tip`은 고정 위치이고 `pointer-events: none`이다.

- [ ] **Step 4: JS를 더한다**

함수 세 개를 더하고, 합쳐서 2KB 안쪽으로 유지한다.
1. **재생**: `IntersectionObserver`가 처음 화면에 들어온 `.chart`에 `is-playing`을 붙이고 관찰을 끊는다. `IntersectionObserver`가 없으면 아무것도 하지 않는다. 그러면 최종 모양이 그대로 보인다.
2. **툴팁**: `pointerover`, `focusin`, `pointerout`, `focusout`을 위임으로 받는다. `data-tip`을 `textContent`로 넣고, 마크의 `getBoundingClientRect()` 위쪽에 둔다.
3. **모듈 선택**: `click`과 `keydown`(Enter, Space)을 위임으로 받는다. SVG의 `[data-select-module]`이면 기존 모듈 선택 함수를 부르고 `#files`로 스크롤한다.

- [ ] **Step 5: 테스트와 기존 리포트 테스트를 돌린다**

Run: `python3 -m pytest tests/unit/test_report_charts_render.py tests/unit/test_report_navigation.py tests/unit/test_render_cli.py -q`
Expected: PASS

- [ ] **Step 6: 커밋한다**

```bash
git add skills/arche/assets/report-template.html tests/unit/test_report_charts_render.py
git commit -m "feat: style report charts for both themes and add tooltips, play-on-view and module selection to the report script"
```

---

### Task 4: 개요, 모듈, 핵심 파일 차트 (`report_charts.py`)

**Files:**
- Create: `skills/arche/scripts/arche_lib/report_charts.py`
- Modify: `skills/arche/scripts/arche_lib/report.py`. 대상은 `render()`의 시그니처, `_render()`의 섹션 목록, 템플릿 치환이다.
- Modify: `skills/arche/assets/report-template.html`. `$stats` 바로 아래에 `$overview_chart` 자리를 더한다.
- Modify: `skills/arche/scripts/arche_lib/i18n.py`
- Test: `tests/unit/test_report_charts.py`, `tests/unit/test_report_charts_render.py`

**Interfaces:**
- Consumes: Task 1, 2의 차트 함수
- Produces (`report_charts.py`):
  - `class ChartContext: ids: Ids; T: Callable[[str], str]; warnings: list[str]; strings: dict`. 렌더 한 번에 하나를 만든다.
  - `safe(ctx: ChartContext, name: str, build: Callable[[], str]) -> str`: `build()`가 예외를 내면 `ctx.warnings.append(f"chart_failed:{name}")`를 하고 `""`를 돌려준다. `Exception`만 잡는다.
  - `evidence_chart(ctx, statuses: Counter) -> str`: 결론 규칙은 둘이다. 기본은 `"{share}% of {total} links were verified statically"`이다. unresolved 비율이 10%를 넘으면 `"{share}% of {total} links were verified statically; {unresolved}% are unresolved"`를 쓴다. 톤은 verified=accent, inferred=warn, unresolved=bad다.
  - `module_chart(ctx, files: list[dict], module_of: Callable[[str], str]) -> str`: 모듈별 줄 수 treemap이다. 결론은 `"The top {count} modules hold {share}% of the code"`이고, count는 min(3, 모듈 수)다. 모듈이 하나뿐이면 결론 없이 제목만 둔다. 칸에는 `select`=모듈 이름을 단다.
  - `risk_chart(ctx, files: list[dict], fan_in: Counter, anchors: dict, is_test: Callable[[str], bool]) -> str`
    - 산점도다. x는 줄 수, y는 fan-in이고 테스트 파일은 뺀다.
    - hot 구역은 x와 y가 각각 상위 10% 경계(90번째 백분위수) 이상이면서 fan-in ≥ 2인 곳이다.
    - hot 파일이 n ≥ 1개면 결론은 `"{n} large files are imported by many others; changes there reach the most files"`다. 하나면 `"1 large file is imported by many others; …"`, 0개면 결론 없이 둔다.
    - 파일이 3개 미만이면 `""`다.
- Produces (`report.py`):
  - `render(..., activity=None, chart_warnings=None)`: 두 인자 모두 기본값을 둔다. `chart_warnings`가 list면 렌더가 끝난 뒤 `ctx.warnings`를 거기에 extend한다.
  - 템플릿 치환 키 `overview_chart`를 더한다.
  - 모듈 섹션은 `module_chart`와 기존 `_modules` 순서로, 핵심 파일 섹션은 `risk_chart`와 기존 `_key_files` 순서로 둔다.

- [ ] **Step 1: 결론 규칙의 실패하는 테스트를 쓴다** (`test_report_charts.py`)

```python
from collections import Counter
from arche_lib.charts import Ids
from arche_lib.report_charts import ChartContext, evidence_chart, module_chart, risk_chart, safe

def ctx():
    return ChartContext(ids=Ids(), T=lambda s: s, warnings=[], strings={})

def test_evidence_takeaway_mentions_unresolved_only_above_ten_percent():
    assert "unresolved" not in evidence_chart(ctx(), Counter(verified=91, unresolved=9)).split("</figcaption>")[0]
    assert "11% are unresolved" in evidence_chart(ctx(), Counter(verified=89, unresolved=11))

def test_module_takeaway_uses_top_three_share():
    files = [{"id": f"file:{m}/x.py", "lines": n} for m, n in (("a", 50), ("b", 30), ("c", 10), ("d", 10))]
    html = module_chart(ctx(), files, lambda p: p.split("/")[0])
    assert "The top 3 modules hold 90% of the code" in html and 'data-select-module="a"' in html

def test_risk_chart_has_no_takeaway_without_hot_files_and_skips_tests():
    files = [{"id": f"file:src/f{i}.py", "lines": 10} for i in range(10)] + [{"id": "file:tests/test_big.py", "lines": 9000}]
    html = risk_chart(ctx(), files, Counter(), {f["id"]: f"file-{i}" for i, f in enumerate(files)}, lambda p: p.startswith("tests/"))
    assert "test_big" not in html and "large file" not in html

def test_safe_records_the_failure_and_returns_nothing():
    c = ctx()
    assert safe(c, "modules", lambda: 1 / 0) == "" and c.warnings == ["chart_failed:modules"]
```

- [ ] **Step 2: 렌더 통합의 실패하는 테스트를 쓴다** (`test_report_charts_render.py`에 추가)

`test_report_navigation.py`의 `sample()` 형태를 확장해서, 파일 12개, 모듈 3개, verified/unresolved 엣지가 있는 graph를 만든다. 그다음 `render(TEMPLATE, graph, None, "match", modules=..., lang="ko")`를 호출한다.

```python
def test_overview_module_and_risk_charts_render_in_korean():
    html = render(TEMPLATE, graph(), None, "match", modules=modules(), lang="ko")
    assert html.count('<figure class="chart"') == 3
    assert "정적으로 확인했습니다" in html  # Korean takeaway

def test_render_reports_chart_failures_without_failing(monkeypatch):
    import arche_lib.report_charts as rc
    monkeypatch.setattr(rc, "module_chart", lambda *a, **k: 1 / 0)
    warnings = []
    html = render(TEMPLATE, graph(), None, "match", modules=modules(), chart_warnings=warnings)
    assert "<html" in html and warnings == ["chart_failed:modules"]
```

(`report.py`는 `report_charts.module_chart`를 모듈 속성으로 찾아야 한다. 그래야 monkeypatch가 먹는다.)

- [ ] **Step 3: 테스트를 돌려 실패를 확인한다**

Run: `python3 -m pytest tests/unit/test_report_charts.py tests/unit/test_report_charts_render.py -q`
Expected: FAIL. `arche_lib.report_charts`가 없어서 실패해야 한다.

- [ ] **Step 4: `report_charts.py`를 구현하고 `report.py`에 연결하고 `i18n._KO`를 채운다**

한국어 문구:

| 원문 | 번역 |
|---|---|
| `"{share}% of {total} links were verified statically"` | `"연결 {total}개 중 {share}%를 정적으로 확인했습니다"` |
| `"; {unresolved}% are unresolved"` | `". {unresolved}%는 해석하지 못했습니다"` |
| `"The top {count} modules hold {share}% of the code"` | `"상위 {count}개 모듈이 코드의 {share}%를 차지합니다"` |
| `"{n} large files are imported by many others; changes there reach the most files"` | `"크고 많이 의존되는 파일이 {n}개 있습니다. 바꿀 때 영향이 큽니다"` |
| 차트 제목과 축 라벨 | 같은 방식으로 번역한다 |
| `"Show data"` | `"데이터 보기"` |
| `"Other"` | `"기타"` |

`report.py`에는 import 한 줄, `ChartContext` 생성, 섹션 세 곳의 문자열 연결, 치환 키 하나만 더한다. 그래야 800줄 미만이 유지된다.

- [ ] **Step 5: 테스트를 돌려 통과를 확인한다**

Run: `python3 -m pytest tests/unit -q`
Expected: PASS. `test_report_size.py`도 포함이다.

- [ ] **Step 6: 커밋한다**

```bash
git add skills/arche/scripts/arche_lib/report_charts.py skills/arche/scripts/arche_lib/report.py skills/arche/scripts/arche_lib/i18n.py skills/arche/assets/report-template.html tests/unit/test_report_charts.py tests/unit/test_report_charts_render.py
git commit -m "feat: chart evidence status, module size and large hub files in the report with rule-based takeaways"
```

---

### Task 5: 주별 커밋 차트 (`gitinfo.weekly_commits`, 이력 섹션)

**Files:**
- Modify: `skills/arche/scripts/arche_lib/gitinfo.py`
- Modify: `skills/arche/scripts/render.py`. 대상은 `render()` 호출부와 요약 dict다.
- Modify: `skills/arche/scripts/arche_lib/report_charts.py`, `report.py`(이력 섹션), `i18n.py`
- Test: `tests/unit/test_gitinfo_weekly.py`, `tests/unit/test_report_charts.py`, `tests/unit/test_render_cli.py`

**Interfaces:**
- Consumes: Task 4의 `ChartContext`, `safe`, `render(activity=, chart_warnings=)`
- Produces:
  - `gitinfo.weekly_commits(root: Path, commit: str, weeks: int = 26, limit: int = 5000) -> Optional[dict]`: 돌려주는 값은 `{"weeks": [{"start": "YYYY-MM-DD", "count": int}, ...], "truncated": bool}`이다.
    - 목록은 정확히 `weeks`개이고 오래된 주가 먼저 온다.
    - 기준은 스캔 커밋의 커미터 날짜가 속한 ISO 주(월요일 시작)이며, 그 주를 포함한다.
    - git 명령은 `log --no-show-signature --no-notes --no-decorate --format=%cI --since=<기준 주 월요일 − (weeks−1)주> --max-count=<limit> <commit> -- .`이다. 기존 `_git()`을 쓴다.
    - git이 없거나 실패하면 `None`이다.
  - `report_charts.activity_chart(ctx, activity: Optional[dict]) -> str`
    - 26주 합이 5 미만이면 `""`다.
    - 결론은 최근 4주 합 r과 직전 4주 합 p로 정한다. p가 0보다 크고 r/p ≥ 1.5면 `"The last 4 weeks had {ratio}× the commits of the 4 weeks before"`, p가 0보다 크고 r/p ≤ 0.5면 같은 문장을 쓴다(배수가 1보다 작게 나온다). 그 밖이면 `"{total} commits in the last 26 weeks"`다.
    - `truncated`이면 note에 `"Counted up to {limit} commits"`를 넣는다.
  - `render.py` 요약: `chart_warnings`가 비어 있지 않을 때만 `summary["chart_warnings"]`에 넣는다. `record_step(..., extra=...)`에도 같은 키를 넣어 `run.json`에 남긴다.

- [ ] **Step 1: 실패하는 테스트를 쓴다**

`test_gitinfo_weekly.py`는 conftest의 throwaway git 레포 픽스처를 쓴다. 날짜를 고정한 커밋을 만들고(`GIT_COMMITTER_DATE`와 `GIT_AUTHOR_DATE`), 결과를 확인한다.

```python
def test_weekly_commits_counts_iso_weeks_back_from_the_scanned_commit(git_repo_with_dates):
    root, head = git_repo_with_dates(["2026-11-30T10:00:00+09:00", "2026-11-24T10:00:00+09:00", "2026-11-23T10:00:00+09:00", "2026-06-01T10:00:00+09:00"])
    result = weekly_commits(root, head)
    assert len(result["weeks"]) == 26 and result["weeks"][-1] == {"start": "2026-11-30", "count": 1}
    assert result["weeks"][-2] == {"start": "2026-11-23", "count": 2}
    assert sum(w["count"] for w in result["weeks"]) == 3  # June is outside the window
    assert result["truncated"] is False

def test_weekly_commits_returns_none_outside_git(tmp_path):
    assert weekly_commits(tmp_path, "0" * 40) is None
```

(`git_repo_with_dates`는 이 테스트 파일 안의 픽스처로 둔다. conftest의 `make_repo`와 `git_cmd` 픽스처 위에 만들고, 커밋마다 `GIT_COMMITTER_DATE`를 환경 변수로 준다.)

`test_report_charts.py`에 추가할 테스트:

```python
def test_activity_chart_hides_below_five_and_states_the_ratio():
    weeks = lambda counts: {"weeks": [{"start": f"w{i}", "count": c} for i, c in enumerate(counts)], "truncated": False}
    assert activity_chart(ctx(), weeks([0] * 22 + [1, 1, 1, 1])) == ""
    assert "2.0× the commits" in activity_chart(ctx(), weeks([0] * 18 + [1, 1, 1, 1] + [2, 2, 2, 2]))
```

`test_render_cli.py`에는 `chart_warnings`가 없을 때 요약에 키가 없는지 확인하는 테스트를 더한다.

- [ ] **Step 2: 테스트를 돌려 실패를 확인한다**

Run: `python3 -m pytest tests/unit/test_gitinfo_weekly.py tests/unit/test_report_charts.py -q`
Expected: FAIL. `weekly_commits`와 `activity_chart`가 아직 없어서 실패해야 한다.

- [ ] **Step 3: 구현하고 연결한다**

- `render.py`는 `commits`를 구하는 줄 옆에서 `activity = gitinfo.weekly_commits(root, commit) if commit else None`를 구한다. 그다음 `render(..., activity=activity, chart_warnings=chart_warnings)`로 넘긴다.
- 이력 섹션은 `activity_chart`와 기존 `_history(commits)` 순서로 둔다.

- [ ] **Step 4: 테스트를 돌려 통과를 확인한다**

Run: `python3 -m pytest tests/unit -q`
Expected: PASS

- [ ] **Step 5: 커밋한다**

```bash
git add skills/arche/scripts/arche_lib/gitinfo.py skills/arche/scripts/render.py skills/arche/scripts/arche_lib/report_charts.py skills/arche/scripts/arche_lib/report.py skills/arche/scripts/arche_lib/i18n.py tests/unit/test_gitinfo_weekly.py tests/unit/test_report_charts.py tests/unit/test_render_cli.py
git commit -m "feat: chart weekly commits for the 26 weeks up to the scanned commit and record chart failures in the render summary"
```

---

### Task 6: null 비율 차트와 변경 영향 차트

**Files:**
- Modify: `skills/arche/scripts/arche_lib/report_data.py`. 대상은 `_table_block`(105-124줄)과 `table_data`다.
- Modify: `skills/arche/scripts/arche_lib/report_charts.py`, `report.py`(`_changes`, `_tables` 호출부), `i18n.py`
- Test: `tests/unit/test_report_charts.py`, `tests/unit/test_report_tables.py`, `tests/unit/test_audit_changes_report.py`

**Interfaces:**
- Consumes: Task 4의 `ChartContext`, `safe`
- Produces:
  - `report_data.table_id(table: str) -> str`: `"table-" + slug + "-" + sha1(table)[:6]`이다. slug는 영숫자와 `-` 외의 문자를 `-`로 바꾸고 소문자로 만든 뒤 32자로 자른다. 한글은 slug에서 빠지고 해시로 유일성을 지킨다.
    - `_table_block`이 만드는 `<details>`에 `id="{table_id(table)}"`를 붙인다.
  - `report_charts.null_chart(ctx, dataset: dict) -> str`
    - 대상은 `null_ratio`가 있는 컬럼이고, 비율이 높은 순으로 12개를 그린다. `percent=True`다.
    - 전부 0이면 `""`다.
    - 결론은 `"{ratio}% of `{column}` is empty"`다. 표에 나타나는 컬럼명은 escape한다.
    - `sensitive` 컬럼도 비율은 그린다.
  - null 차트 상한: `report_charts.NULL_CHART_LIMIT = 20`. `ctx`에 `null_budget`(남은 개수)을 두고, 블록이 그려지는 순서대로 쓴다.
    - 설계 문서는 "null 비율 최댓값이 큰 순"을 요구한다. 그래서 `table_data`가 블록을 그리기 전에 데이터셋별 최대 null 비율로 상위 20개 집합을 먼저 정한다. `null_chart`는 그 집합에 든 데이터셋만 그린다.
  - `report_data._table_block(..., chart: Optional[Callable[[dict], str]] = None)`: 데이터셋 `<div class="dataset">` 안, 컬럼 표 앞에 `chart(item)`을 넣는다.
  - `report_charts.impact_chart(ctx, changes: dict, anchors: dict) -> str`
    - `impact_available`이 거짓이면 `""`다.
    - 값은 파일마다 `len(item["comparison"]["head"]["paths"])`(comparison이 있을 때) 또는 `len(item["impact"])`다.
    - graph 리비전에 없는 파일은 뺀다. 판정은 기존 `_changes`의 `absent` 규칙과 같다.
    - 상위 12개를 그리고, 결론은 `"A change to `{path}` may reach {count} files (static candidates)"`다.
    - `column_impact`는 쓰지 않는다.
    - `_changes()`는 `availability` 경고 다음, 목록 앞에 이 차트를 넣는다.

- [ ] **Step 1: 실패하는 테스트를 쓴다**

```python
def test_table_ids_are_valid_and_unique():
    names = ["{}_marts.orders", '"Order Items"', "주문상세", "주문상세2", "a.b", "a-b"]
    ids = [table_id(n) for n in names]
    assert len(set(ids)) == len(ids)
    assert all(re.fullmatch(r"table-[a-z0-9-]*-[0-9a-f]{6}", i) for i in ids)

def test_null_chart_sorts_by_ratio_and_hides_when_all_zero():
    ds = {"columns": [{"name": "id", "null_ratio": 0.0}, {"name": "email", "null_ratio": 0.31, "sensitive": True}, {"name": "note", "null_ratio": 0.8}]}
    html = null_chart(ctx(), ds)
    assert html.index("note") < html.index("email") and "80% of `note` is empty" in html
    assert null_chart(ctx(), {"columns": [{"name": "id", "null_ratio": 0.0}]}) == ""

def test_impact_chart_uses_head_paths_and_drops_files_absent_at_the_graph_revision():
    changes = {"impact_available": True, "graph_commit": "h", "base": "b", "head": "h", "files": [
        {"status": "modified", "path": "a.py", "impact": ["x.py"], "comparison": {"base": {"state": "analyzed", "paths": []}, "head": {"state": "analyzed", "paths": ["x.py", "y.py"]}}},
        {"status": "deleted", "path": "gone.py", "impact": []}]}
    html = impact_chart(ctx(), changes, {})
    assert "may reach 2 files" in html and "gone.py" not in html
    assert impact_chart(ctx(), {**changes, "impact_available": False}, {}) == ""
```

`test_report_tables.py`에 추가할 테스트: 데이터셋 25개(각각 null 비율이 다름)를 가진 profile로 렌더한다. 그러면 `data-chart="bars"`인 null 차트가 정확히 20개여야 하고, 남은 것은 null 최댓값이 가장 큰 20개여야 한다.

- [ ] **Step 2: 테스트를 돌려 실패를 확인한다**

Run: `python3 -m pytest tests/unit/test_report_charts.py tests/unit/test_report_tables.py -q`
Expected: FAIL. `table_id`, `null_chart`, `impact_chart`가 아직 없어서 실패해야 한다.

- [ ] **Step 3: 구현하고 연결한다. 한국어 문구를 더한다**

| 원문 | 번역 |
|---|---|
| `"{ratio}% of `{column}` is empty"` | `` "`{column}` 컬럼의 {ratio}%가 비어 있습니다" `` |
| `"A change to `{path}` may reach {count} files (static candidates)"` | `` "`{path}` 변경이 파일 {count}개에 닿을 수 있습니다(정적 후보)" `` |

- [ ] **Step 4: 테스트를 돌려 통과를 확인한다**

Run: `python3 -m pytest tests/unit -q`
Expected: PASS

- [ ] **Step 5: 커밋한다**

```bash
git add skills/arche/scripts/arche_lib/report_data.py skills/arche/scripts/arche_lib/report_charts.py skills/arche/scripts/arche_lib/report.py skills/arche/scripts/arche_lib/i18n.py tests/unit/test_report_charts.py tests/unit/test_report_tables.py tests/unit/test_audit_changes_report.py
git commit -m "feat: chart null ratios inside each table block and the static impact of each changed file"
```

---

### Task 7: 예산, 속도, 화면 확인, 문서

**Files:**
- Create: `evals/synthetic_repo.py`
- Modify: `docs/release-notes.md`, `skills/arche/SKILL.md`, `skills/arche/scripts/arche_lib/__init__.py`(`__version__`)
- Test: `tests/unit/test_report_charts_render.py`, `tests/evals/test_fixtures.py`(기존. 통과만 확인한다)

**Interfaces:**
- Consumes: Task 1~6 전부
- Produces:
  - `python3 evals/synthetic_repo.py OUT_DIR --files 3000 --seed 7`: Python, TS, SQL 파일이 섞인 레포를 만든다. import 그래프는 거듭제곱 분포를 따라 허브가 생기게 한다. 같은 시드면 바이트까지 같은 결과가 나온다. 실행 뒤 `git init`과 커밋 하나를 만든다(날짜는 고정).

- [ ] **Step 1: 크기 예산의 실패하는 테스트를 쓴다**

```python
def test_chart_bytes_stay_within_budget():
    graph, profile = large_sample(files=3000, datasets=25)  # built in the test from loops, no disk
    full = render(TEMPLATE, graph, None, "match", modules=..., profile=profile, activity=weeks_full())
    figures = re.findall(r'<figure class="chart".*?</figure>', full, re.S)
    assert sum(len(f.encode()) for f in figures) <= 30_000
    assert max(f.count('class="mark') for f in figures if 'data-chart="scatter"' in f) <= 2000
```

차트를 뺀 리포트와 비교하지 않고, `<figure class="chart">` 바이트의 합계만 잰다.

- [ ] **Step 2: 테스트를 돌려 본다**

Run: `python3 -m pytest tests/unit/test_report_charts_render.py::test_chart_bytes_stay_within_budget -q`
Expected: PASS. 실패하면 무엇이 큰지 찾는다. 대개 산점도 좌표의 자릿수, `data-tip` 길이, `desc` 길이다. 그것을 줄인 뒤 다시 돌린다.

- [ ] **Step 3: `evals/synthetic_repo.py`를 쓰고 속도를 잰다**

```bash
python3 evals/synthetic_repo.py /tmp/arche-synth --files 3000 --seed 7
for ref in main claude/report-charts-design; do  # 각 ref의 worktree에서
  python3 -B skills/arche/scripts/arche.py /tmp/arche-synth --out /tmp/out-$ref --lang ko
  for i in 1 2 3 4 5; do /usr/bin/time -p python3 -B skills/arche/scripts/render.py --out /tmp/out-$ref --lang ko; done
done
```

Expected: 이 브랜치의 `render.py` 중앙값이 `main` 대비 1.05배 이하다. Arche 자체 레포에서도 한 번 더 잰다. 넘으면 산점도 표본 상한이나 squarify 반복을 먼저 줄인다.

- [ ] **Step 4: 화면을 확인한다**

다음 대상을 렌더해서 스크린샷으로 본다.
- Arche 자체 레포
- `evals/fixtures/hono-mobile/repo`
- `evals/fixtures/dbt-docs/repo`. `data-profile` fixture로 `--data`를 준다.

각각 라이트/다크와 320·768·1440px에서 본다. 확인할 것은 다음과 같다.
- 글자가 겹치거나 넘치지 않는다.
- 다크 모드에서 마크 대비가 충분하다.
- 동작 줄이기를 켜면 애니메이션이 없다.
- JS를 끄면 차트가 최종 모양으로 보인다.
- 모듈 칸을 클릭하면 파일 목록이 그 모듈로 걸러진다.
- 산점도 점에 키보드 포커스를 주면 툴팁이 뜬다.

발견한 문제는 CSS나 차트 상수로 고친다. 고칠 때마다 `python3 -m pytest tests/unit -q`가 통과해야 한다.

- [ ] **Step 5: 문서와 버전을 고친다**

- `docs/release-notes.md` 맨 위에 새 버전 절을 더한다. 내용은 차트 여섯 종, 결론 문장 규칙, `chart_warnings`, 측정 숫자다. 측정 숫자는 Step 3의 main 대비 값으로 쓰고, 1.3.2 숫자와 직접 비교하지 않는다고 적는다.
- `skills/arche/SKILL.md`의 리포트 설명 근처에 한 줄을 더한다: "Chart takeaways in the report are rule-based summaries; say that an impact count is a static candidate, and read `chart_warnings` in the render summary when a chart is missing."
- `__version__`을 다음 마이너(1.4.0)로 올린다.

- [ ] **Step 6: 전체 테스트와 평가 게이트를 돌린다**

Run: `python3 -m pytest -q && python3 evals/score.py`
Expected: 테스트가 모두 PASS이고, `evals/score.py` 게이트도 통과한다.

- [ ] **Step 7: 커밋한다**

```bash
git add evals/synthetic_repo.py docs/release-notes.md skills/arche/SKILL.md skills/arche/scripts/arche_lib/__init__.py tests/unit/test_report_charts_render.py
git commit -m "docs: record report charts, their size and render time against main, and release 1.4.0"
```
