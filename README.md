<a href="https://meerkatia.github.io/"><img src="docs/assets/meerkatia.svg" width="168" alt="Meerkatia"></a>

[Install](https://meerkatia.github.io/#install) · [Demo](https://meerkatia.github.io/#demo) · [Guide](https://meerkatia.github.io/projects/arche/)

<img src="docs/assets/meerkatia.webp" width="160" height="160" alt="Meerkatia · Map Room · Cartographer">

# arche

### Change one line of SQL. See what it affects.

<img src="docs/assets/terminal/arche.gif" width="760" alt="Real Bash session: arche maps a two-file orders folder (report.py, sales.sql), reports 2 files analyzed, and traces the column sales.amount into CAST(sum(amount) AS DECIMAL(12,2)) AS revenue, marked inferred">

<sub>A real run, recorded in Bash: arche maps a small repository and traces <code>sales.amount</code> into <code>revenue</code>. [How it was recorded](https://github.com/Meerkatia/meerkatia.github.io/tree/main/_demo/terminal)</sub>

arche shows what a change touches before you merge it. The GitHub Action comments on pull requests with the downstream SQL columns, tables and files its changes can reach, from a static scan of the base and head commits. Each downstream column says whether the link was verified or inferred, so a reviewer knows what to check. The agent skill maps a whole repository locally and links every claim to a source line.

**[Try the demo](https://meerkatia.github.io/impact/)** · [GitHub Marketplace](https://github.com/marketplace/actions/arche-pr-impact) · [Example reports](https://meerkatia.github.io/arche/) · [Map gallery](https://meerkatia.github.io/arche/gallery/) · [Releases](https://github.com/Meerkatia/arche/releases) · [한국어](#한국어)

## Map a repository locally

### Claude Code

```text
/plugin marketplace add Meerkatia/skills
/plugin install arche@meerkatia
```

Then open a repository and run `/arche:arche`, or ask "map this repository with arche". It needs Python 3.9 or later. [More on the skill](#map-a-codebase-as-an-agent-skill) · [Codex and ZIP installs](#설치와-실행)

### Codex

With Python 3.9+ available, run these commands in your terminal:

```sh
codex plugin marketplace add Meerkatia/skills
codex plugin add arche@meerkatia
```

Restart Codex, open a repository and ask:

> $arche Trace one request from the entry point to its output. Where should I read first?

Open **map.html** for connections and **report.html** for details. Check which
links are inferred before relying on them. [Preview a report](https://meerkatia.github.io/arche/).
The local skill works without setting up the PR workflow below.

### Command line

The same scripts install as the `arche` command from PyPI. The arche plugin in the Claude
directory uses this command instead of bundled scripts.

```sh
uv tool install meerkatia-arche   # or: pipx install meerkatia-arche
arche run path/to/repo --out /tmp/arche-run --lang en
```

`arche --help` lists the other steps (`scan`, `imports`, `render`, `map`, `describe`,
`changes`, `data-profile`, `fons-link` and more), each named after the skill's script.

### What you get

<table>
<tr>
<td width="50%"><b>Before you merge: PR impact</b><br><sub>The downstream columns, tables and files a change reaches, in one PR comment, split into verified and inferred.</sub></td>
<td width="50%"><b>On a new codebase: the map</b><br><sub>Key files, the dependency map, screen to code, SQL column lineage. Every claim cites a source line.</sub></td>
</tr>
<tr>
<td><img src="docs/examples/promo/arche-en.gif" alt="Arche PR impact demo: a change to how amount is computed in stage.sql makes stage.orders.amount reach eight downstream columns, five verified and three inferred, summarized in a PR comment"></td>
<td><img src="docs/examples/promo/arche-map-en.gif" alt="Arche codebase map demo: repository overview, key files, dependency map, a screen control linked to lines in app.js, mart.revenue column lineage, and the evidence app.js:4-8 matched against the real code"></td>
</tr>
</table>

## With fons: answers in your company's definitions

<img src="docs/examples/with-fons/same-question-en.png" width="760" alt="Same question asked three times: Claude with fons only answered 581, 2,592 and 4,260 active customers; with fons + arche it answered 1,834 each time">

[fons](https://github.com/Meerkatia/fons) lets an AI agent query your data read-only, but it
cannot know what your company means by "active customer". arche reads that from your SQL code:
`arche run REPO --fons` writes `fons-context.json` (each table's joins, row filters and column
formulas, with file and line), and `fons mcp --context` hands it to the agent. Six questions,
three runs each, Claude Code (Sonnet 5.5): fons alone got 0/18 right, fons + arche 18/18, with
about half the input tokens of a shell agent that read the code itself. On TPC-H with 200 SQL models:
3/18 against 18/18, at half the shell agent's cost.
**[Demo, numbers and limits](docs/examples/with-fons/)**

## PR impact comment

```yaml
name: arche
on:
  pull_request:
concurrency:
  group: arche-${{ github.event.pull_request.number }}
  cancel-in-progress: true
permissions:
  contents: read
  pull-requests: write
jobs:
  impact:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: Meerkatia/arche@v1
```

![Arche comment on a pull request that changes how stage.orders.amount is computed: one changed column reaches eight downstream columns, each marked verified or inferred, and seven dependent files](docs/examples/pr-comment/en.png)

- Column impact (SQL, dbt) comes first, then changed files and the files that depend on them.
- After those: the hotspots the change edits (complex files that are also coupled or often changed, with the branch count before and after) and a folded change map of the parts it touches.
- One comment per pull request, updated on every push. A failed analysis leaves a warning and never blocks the pull request.
- Inputs: `lang` (`en` or `ko`), `columns` (`false` turns column lineage off), `diagram` (`false` leaves out the Mermaid path diagram and the change map), `upload-report` (the full HTML report as the `arche-report` artifact).
- `fetch-depth: 0` is required. Pull requests from forks get a read-only token, so the result goes to the Job Summary only.

## Map a codebase as an Agent Skill

Arche is also an [Agent Skill](https://agentskills.io/specification) (`arche`): it scans a repository and builds an offline report of key files, dependencies, feature flows and column lineage, with every claim pinned to a source line. Install it with the [two lines above](#claude-code), then open the repository and run `/arche:arche`. Python 3.9 or later is required. Codex and ZIP installs are described below (in Korean). The plugin's own page says [what it reads and where data goes](plugins/arche/README.md#where-data-goes).

---

## 한국어

### SQL 한 줄을 바꾸면, 어디에 영향이 가는지 본다

<img src="docs/assets/terminal/arche.gif" width="760" alt="실제 Bash 실행: arche가 report.py와 sales.sql 두 파일이 든 orders 폴더를 분석해 2개 파일을 읽었다고 출력하고, sales.amount 컬럼이 CAST(sum(amount) AS DECIMAL(12,2)) AS revenue로 이어진다고 추정됨으로 표시하는 장면">

<sub>실제 Bash 실행 기록입니다. arche가 작은 레포를 분석해 <code>sales.amount</code>가 <code>revenue</code>로 이어지는 흐름을 찾습니다. [녹화 방법](https://github.com/Meerkatia/meerkatia.github.io/tree/main/_demo/terminal)</sub>

PR에서는 바뀐 컬럼이 닿는 하류 컬럼·테이블·파일을 댓글로 남기고, 연결마다 확인됨과 추정됨을 나눠 표시합니다. 처음 보는 코드나 AI가 고친 코드는 [Agent Skill](https://agentskills.io/specification)로 레포를 스캔해 핵심 파일, 의존성, 화면·명령에서 코드까지의 흐름을 오프라인 HTML로 그리고, 모든 설명에 소스 줄을 붙입니다. 스킬 식별자는 **`arche`**입니다.

**[설치 없이 체험하기](https://meerkatia.github.io/ko/impact/)** · [예제 리포트](https://meerkatia.github.io/arche/) · [지도 갤러리](https://meerkatia.github.io/arche/gallery/) · [PR 댓글 Action](#pr-댓글-github-action) · [공개 로드맵](docs/ROADMAP.md) · [에이전트 평가](docs/evaluation.md) · [릴리스](https://github.com/Meerkatia/arche/releases)

### fons와 함께: 회사 정의대로 답하는 AI

<img src="docs/examples/with-fons/same-question-ko.png" width="760" alt="같은 질문을 세 번: fons만 준 Claude는 활성 고객을 581, 2,592, 4,260명이라고 답했고, fons와 arche를 함께 준 Claude는 세 번 모두 1,834명이라고 답했습니다">

[fons](https://github.com/Meerkatia/fons)는 AI 에이전트가 데이터를 읽기 전용으로 조회하게 해 주지만, 회사가 말하는 "활성 고객"이 무엇인지는 모릅니다. arche가 그 정의를 SQL 코드에서 읽습니다. `arche run REPO --fons`가 `fons-context.json`(테이블마다 조인, 남기는 행, 컬럼 계산식과 파일·줄 번호)을 만들고, `fons mcp --context`가 이것을 에이전트에게 넘깁니다. 질문 6개를 3번씩 Claude Code(Sonnet 5.5)에 물었더니 fons만 준 경우 0/18, fons와 arche를 함께 준 경우 18/18이었고, 코드를 직접 읽은 셸 에이전트보다 입력 토큰이 약 절반이었습니다. SQL 모델 200개짜리 TPC-H 레포에서는 3/18 대 18/18이었고, 비용은 셸 에이전트의 절반이었습니다. **[데모, 숫자, 한계](docs/examples/with-fons/#한국어)**

## 설치와 실행

### Claude Code: 두 줄

```text
/plugin marketplace add Meerkatia/skills
/plugin install arche@meerkatia
```

Python 3.9 이상이 필요합니다. 분석할 레포에서 새 세션을 열고 `/arche:arche 레포 분석`을 입력하거나 "arche로 이 레포 분석해 줘"라고 말하면 됩니다. 답변에 있는 로컬 HTML을 열면 대표 기능과 소스 근거를 볼 수 있습니다. 최신 Claude Code에서는 `/plugin install arche --marketplace Meerkatia/skills` 한 줄로도 설치됩니다.

### Codex

Python 3.9 이상을 준비하고 터미널에서 실행하세요.

```sh
codex plugin marketplace add Meerkatia/skills
codex plugin add arche@meerkatia
```

설치가 끝나면 분석할 레포에서 새 세션을 열고 `$arche 레포 분석`을 입력합니다. 특정 릴리스 버전으로 고정하려면 아래 ZIP 설치를 쓰세요.

### 명령줄: PyPI

같은 스크립트를 `arche` 명령으로 설치할 수 있습니다. Claude 디렉터리의 arche 플러그인은 스크립트를 담지 않고 이 명령을 씁니다.

```sh
uv tool install meerkatia-arche   # 또는 pipx install meerkatia-arche
arche run 레포경로 --out /tmp/arche-run --lang ko
```

### Cursor·직접 설치·버전 고정: ZIP

1. Python 3.9 이상을 준비하고 [GitHub Releases](https://github.com/Meerkatia/arche/releases)에서 선택한 버전의 분석 스킬 ZIP을 내려받아 압축을 풉니다.
2. `skills/arche/SKILL.md`가 있는 폴더에서 사용하는 클라이언트에 맞게 설치합니다. 다음 명령은 Codex의 사용자 설치 예시입니다. 기존 설치가 있으면 위치를 출력합니다.

```sh
skill_home="$HOME/.agents/skills"
if [ -e "$skill_home/arche" ] || [ -L "$skill_home/arche" ]; then
  printf '기존 설치 경로: %s/arche\n' "$skill_home"
else
  mkdir -p "$skill_home" && cp -R skills/arche "$skill_home/arche"
fi
```

3. 분석할 레포에서 새 세션을 열고 아래처럼 호출합니다.

| 클라이언트 | 사용자 설치 위치 | 호출 예 |
|---|---|---|
| Codex | `~/.agents/skills/arche` | `$arche 레포 분석` |
| Claude Code (ZIP 설치) | `~/.claude/skills/arche` | `/arche 레포 분석` |
| Cursor Agent | `~/.cursor/skills/arche` | `arche 스킬로 레포 분석해 줘` |

[프로젝트별 설치, 수동 실행 및 실제 검증 기록](docs/installation-and-reuse.md)

## PR 댓글: GitHub Action

PR이 바꾼 컬럼과 파일이 어디까지 닿는지 PR 댓글로 받습니다. 컬럼 영향(SQL)이 먼저, 파일 영향이 그다음에 나오고, 같은 PR에서는 push마다 댓글 하나를 고칩니다. 분석이 실패해도 PR은 막지 않고 경고만 남깁니다.

![dags/sql/stage.sql에서 stage.orders.amount 계산식을 바꾼 PR에 달린 Arche 댓글. 바뀐 컬럼 1개가 닿는 하류 컬럼 8개를 검증됨과 추론됨으로 나누고, 의존 후보 파일 7개를 보여 준다](docs/examples/pr-comment/ko.png)

<sub>컬럼 lineage 평가용 예제 레포(`evals/fixtures/column-lineage`)에서 `stage.orders.amount`를 `o.amt / 100`으로 바꾼 커밋에 `action/pr_impact.py --lang ko`를 돌린 실제 출력입니다. 보기 좋게 접힌 목록을 펼쳤습니다. [영어 댓글(`lang: en`)](docs/examples/pr-comment/en.png)</sub>

```yaml
name: arche
on:
  pull_request:
concurrency:
  group: arche-${{ github.event.pull_request.number }}
  cancel-in-progress: true
permissions:
  contents: read
  pull-requests: write
jobs:
  impact:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: Meerkatia/arche@v1
```

`fetch-depth: 0`이 있어야 base 커밋과 merge-base를 찾습니다. 없으면 Action이 이를 알리는 경고를 남기고 성공으로 끝납니다. 정확한 버전을 고정하려면 `@v1.5.0`처럼 태그를 씁니다.

| 입력 | 기본값 | 뜻 |
|---|---|---|
| `lang` | `en` | 댓글 언어. `en` 또는 `ko`. |
| `columns` | `true` | `false`면 컬럼 lineage를 끕니다. SQL이 아주 많은 레포에서 시간을 줄입니다. |
| `diagram` | `true` | 컬럼 영향 아래의 Mermaid 경로 그림과, 바뀐 부품을 보여 주는 변경 지도를 붙입니다. `false`면 둘 다 뺍니다. |
| `upload-report` | `true` | 전체 리포트와 지도를 `arche-report` artifact로 올립니다. |

- 댓글은 `github-actions[bot]`이 쓴 것만 찾아 고칩니다. 기본 `GITHUB_TOKEN`을 쓰세요. PAT나 앱 토큰을 쓰면 실행마다 새 댓글이 달립니다.
- 포크에서 온 PR은 토큰이 읽기 전용이라 댓글을 달 수 없습니다. 이때는 Job Summary에만 결과가 남습니다.
- `v1` 태그는 `release.yml`이 정식 릴리스(`v1.X.Y`)마다 옮깁니다. 손으로 옮기거나 push하지 마세요. 릴리스 워크플로가 실패합니다.
- GitHub Marketplace 게시는 자동이 아닙니다. 릴리스 화면에서 사람이 "Publish this Action to the GitHub Marketplace"를 체크합니다.

## 어떤 결과가 나오나요?

<table>
<tr>
<td width="50%"><b>처음 볼 때: 코드 지도</b><br><sub>핵심 파일, 의존성 맵, 화면에서 코드로, SQL 컬럼 흐름. 모든 설명에 소스 줄 근거.</sub></td>
<td width="50%"><b>고칠 때: PR 영향 범위</b><br><sub>바뀐 컬럼이 닿는 하류 컬럼·테이블·파일을 PR 댓글로. 검증됨과 추론됨을 나눠서.</sub></td>
</tr>
<tr>
<td><img src="docs/examples/promo/arche-map-ko.gif" alt="Arche 코드 지도 데모: 레포 개요, 핵심 파일, 의존성 맵, 화면 컨트롤에서 app.js 줄로, mart.revenue 컬럼 lineage, 근거 app.js:4-8을 실제 코드와 맞춰 보는 장면"></td>
<td><img src="docs/examples/promo/arche-ko.gif" alt="Arche PR 영향 데모: stage.sql에서 amount 계산식을 바꾸자 stage.orders.amount가 하류 컬럼 8개로 이어지고, 검증됨 5개와 추론됨 3개가 PR 댓글로 정리되는 장면"></td>
</tr>
</table>

> arche는 [de-arsenal](https://github.com/Meerkatia/de-arsenal)과 함께 **AI가 바꾼 코드와 데이터를, 믿기 전에 확인한다**는 생각으로 묶여 있습니다. arche가 코드 변경이 어디까지 닿는지 짚고, de-arsenal의 `libra diff`가 그 SQL 변경으로 결과 데이터가 얼마나 달라졌는지 웨어하우스 안에서 잽니다. arche의 변경 스냅샷을 넘기면 데이터 차이마다 원인일 가능성이 높은 코드 줄이 붙습니다.

**화면에서 코드로.** 합성 수령 확인 앱에서 ‘수령 처리’를 누르면 상태가 ‘수령 완료’로 바뀌고 ‘처리 취소’가 나타납니다. 리포트의 **화면과 기능**에서 이 전환을 설명하는 `app.js` 줄을 찾을 수 있습니다.

![수령 확인 화면의 상태와 버튼을 app.js의 근거 줄에 연결한 리포트](docs/examples/first-run/ui.png)

[UI 소스](evals/walkthrough-fixtures/ui) · [UI 리포트 열기](https://meerkatia.github.io/arche/ui.html) · [리포트에 쓴 투어](docs/examples/first-run/ui-tour.json)

**명령에서 출력으로.** 합성 CLI에서 `python3 count_tags.py red red blue`의 예상 출력은 순서대로 `blue 1`, `red 2`입니다. **파일 의존성**에서 `count_tags.py`를 펼치면 집계를 담당하는 `tally.py`로 이어지는 import를 확인할 수 있습니다.

![count_tags.py와 tally.py의 핵심 파일 순위와 의존성 맵을 보여 주는 리포트](docs/examples/first-run/cli.png)

[CLI 소스](evals/walkthrough-fixtures/cli) · [CLI 리포트 열기](https://meerkatia.github.io/arche/cli.html)

HTML 예제는 [웹에서 바로](https://meerkatia.github.io/arche/) 열어 볼 수 있습니다. 직접 설치를 시험해 볼 수 있는 [첫 사용자 과제](docs/first-use.md)도 있습니다.

스킬은 결과를 레포 밖의 새 디렉터리에 씁니다. HTML은 브라우저에서 오프라인으로 열 수 있고 라이트·다크 테마와 한국어·영어 화면을 지원합니다. 리포트는 다음 순서로 읽습니다.

- **개요와 요약**: 파일·줄·심볼·의존성 수, 언어 비율, 에이전트가 소스를 읽고 쓴 요약을 봅니다.
- **핵심 파일**: 진입점 후보, 가장 많이 의존되는 파일, 가장 큰 파일에서 읽기 시작할 곳을 고릅니다.
- **핫스팟 (1.10.1)**: 복잡도와 결합도, 또는 잦은 변경이 겹치는 코드 파일을 10곳까지 보여 줍니다. 결함이 아니라 먼저 볼 곳이고, 항목마다 에이전트에 붙여 넣을 수정 작업을 복사할 수 있습니다. 지도의 핫스팟 탭과 PR 댓글에도 나옵니다.
- **의존성 맵**: 폴더를 눌러 펼치며 import 방향을 따라갑니다. 서로 순환하는 파일은 같은 열에 놓입니다.
- **화면과 기능, 근거 투어**: 버튼과 단계마다 설명과 소스 줄 범위를 확인합니다.
- **파일 의존성**: 파일명을 검색하고 파일을 펼쳐 심볼, 들어오고 나가는 의존성, 외부 패키지, 근거 위치를 봅니다.
- **빈칸 (1.4.0)**: 스캔이 확신하지 못한 동적 import, 해석하지 못한 참조, 매칭하지 못한 HTTP 요청, 읽지 못한 라우트 줄을 `gaps.json`에 모아 에이전트에게 넘깁니다. 에이전트가 소스를 읽고 `map.json`의 `links`에 근거와 함께 답하면 지도에 인용선으로 나타나고, 리포트의 빈칸 구역에서 열린 것·답한 것·닫은 것을 봅니다. 답은 다음 실행으로 이어집니다.

같은 폴더에 **지도**(`map.html`)도 함께 만들어집니다. 시스템을 부품 카드와 연결선으로 보여 주고, 카드를 열면 하위 부품과 파일까지 들어갑니다. 에이전트가 `map.json`에 부품 이름과 설명, 흐름을 적으면 그 내용이 지도에 실리고, 적지 않으면 폴더 기준으로 자동으로 그립니다. 실선은 스캔이 해석한 import, 점선은 추론, 파란 선은 작성자가 근거 줄과 함께 적은 연결입니다.

에이전트 없이 직접 실행하려면 한 줄이면 됩니다. 출력의 `map`과 `report` 경로를 브라우저로 여세요.

```sh
python3 -B skills/arche/scripts/arche.py /path/to/repo --lang ko
```
 리포트에는 분석 제외 사유, 최근 Git 커밋, 검증된 정적 import의 대표 순환 참조가 포함됩니다. 파일의 역할과 배경은 에이전트가 소스 근거를 바탕으로 대화에서 설명합니다.

## SQL·데이터 레포에서

Airflow·HQL·dbt처럼 SQL 파일이 많은 레포에서는 리포트의 **테이블** 구역에 테이블과 컬럼의 흐름이 나옵니다. 모든 연결에는 근거 줄이 붙고, 이름만으로 맞춘 연결은 "추론됨"으로 표시합니다.

- **테이블 lineage**: SQL 파일이 읽고 쓰는 테이블을 따라 파일을 잇습니다. 스캔한 SQL 중 아무도 쓰지 않는 테이블은 외부 테이블로 보여 줍니다.
- **컬럼 lineage (1.3.0)**: 테이블에 쓰는 컬럼마다 어느 상류 컬럼에서 어떤 식으로 오는지 남깁니다. 예를 들어 `mart.revenue.net_amount` ← `SUM(o.amount)` ← `billing.orders.amount`처럼 CTE, 서브쿼리, `UNION`, `INSERT`, `MERGE`를 지나며 따라갑니다. 필터·JOIN 키·GROUP BY에 쓰인 컬럼도 기록합니다. 결과는 `columns.json`과 리포트의 컬럼 패널에 나옵니다.
- **컬럼 변경 영향**: `changes.py`로 두 커밋을 비교하면, 사라지거나 정의가 바뀐 컬럼에서 영향받는 하류 컬럼·파일·테이블을 `changes.json`의 `column_impact`로 보여 줍니다. 두 스냅샷(`--base-out`)을 주면 컬럼 단위로 정확하고, 하나만 주면 바뀐 SQL 파일이 쓰는 컬럼 전부에서 시작합니다.
- **dbt**: `{{ ref() }}`·`{{ source() }}`를 모델과 원천 테이블로 잇고, 모델이 만드는 테이블(스키마는 변수)과 `schema.yml`의 설명·컬럼·테스트를 읽습니다.
- **로컬 데이터 프로파일**: 레포 밖 폴더의 CSV·TSV·JSON·JSONL·Parquet을 `arche.py REPO --data DIR`로 읽어 테이블과 맞춥니다. 테이블마다 컬럼 타입, null 비율, 키 후보, 문서와 데이터의 컬럼 차이를 보여 주고, 문자열 값은 기본으로 보여 주지 않습니다.
- **fons 소스 연결**: [fons](https://github.com/Meerkatia/fons)에 등록한 데이터 소스(Redshift, Trino, Postgres, 파일 등)와 코드의 SQL 테이블을 `arche.py REPO --fons`로 맞춥니다. `fons catalog --json`이 주는 테이블 이름만 쓰고 데이터 행은 읽지 않습니다. 리포트의 "fons 소스" 블록에 테이블마다 어느 소스에 있는지(검증됨/추론됨)와 바로 볼 수 있는 `fons peek` 명령이 나옵니다. 같은 실행에서 `fons-context.json`도 만듭니다. 코드가 만드는 테이블마다 읽는 테이블, 조인 조건, 남기는 행(`WHERE`, `HAVING`), 컬럼 계산식, SQL 주석을 파일과 줄 번호와 함께 정리한 것으로, `fons mcp --context fons-context.json`으로 넘기면 fons로 질문하는 에이전트가 처음부터 회사의 정의대로 쿼리를 씁니다. fons 벤치마크에서 회사 정의가 필요한 질문 6개를 3번씩 물었을 때, 이 맥락을 받은 fons 에이전트는 18/18 정답에 입력 토큰 6,822(중앙값), 턴 2였고, 분석 코드를 직접 읽은 셸 에이전트는 18/18에 14,704, 턴 4였습니다. 맥락이 없으면 18개 모두 틀렸습니다. 모델이 많아 정의가 약 4,000자에 다 들어가지 않으면 맥락에는 테이블 이름만 넣고, 에이전트가 fons의 `definitions` 도구로 질문에 필요한 정의만 꺼내 씁니다(모델 200개에서 14/14). 또 [Libra](https://github.com/Meerkatia/de-arsenal/tree/main/packages/libra)는 두 커밋의 arche 실행 결과에서 조건이 바뀐 필터나 조인 줄을 찾아, 변경 확인 결과에 원인 후보로 붙입니다. 자세한 숫자: [fons bench/tokens](https://github.com/Meerkatia/fons/tree/main/bench/tokens). 2026-12-16에 다시 잰 결과와 데모: [docs/examples/with-fons](docs/examples/with-fons/#한국어).

SQL이 아주 많은 레포에서 컬럼 lineage가 필요 없으면 `--no-columns`로 끄세요. 테이블 lineage는 그대로 나오고 실행 시간과 메모리가 컬럼 lineage 이전 수준으로 돌아갑니다. 컬럼 edge가 50만 개 상한에서 잘리면(`columns.json`의 `truncated: true`) `--max-column-edges N`으로 상한을 올리거나 하위 폴더만 분석하세요. 메모리는 edge 수에 비례해 늘어납니다.

에이전트에게는 "`mart.revenue.net_amount`는 어디서 와?", "`stage.orders.cust_id`를 지우면 뭐가 깨져?", "이 PR이 바꾼 컬럼의 영향 범위를 보여줘"처럼 물으면 됩니다. Python 문자열 안의 SQL, 기본 스키마, 레포 밖에서 정의된 뷰, `ALTER`로 바뀐 이름, 매크로가 만드는 컬럼은 따라가지 않습니다.

## 검증과 범위

정적 분석 어댑터는 Python·TypeScript·JavaScript·Dart·Go·Java·Kotlin·Jsonnet·Terraform을 지원합니다. Terraform은 `module` 블록의 `source`를 모듈 폴더의 대표 파일(`main.tf`)로 연결하고, `file()`·`templatefile()`·`fileset()`과 `${path.module}/…` 경로로 읽는 파일도 연결합니다. YAML은 Docker Compose·GitHub Actions·Helm 차트·dbt에 적힌 경로를 **설정 파일 참조**로 연결하고, 모든 YAML에서 SQL 파일 경로를 찾습니다. 스키마를 모르는 YAML도 값이 실제 소스 파일을 가리키면 추정으로 연결하고, Python이 읽는 YAML(파일 이름, 패턴, 같은 폴더 관례)도 연결합니다. YAML이 왜 연결되지 않는지는 `diagnose_yaml.py REPO --output DIR`로 키 구조별 진단을 볼 수 있습니다(값은 출력하지 않음). dbt SQL의 `{{ ref() }}`는 그 모델 파일로 연결합니다. Java와 Kotlin은 서로의 클래스를 import할 수 있고, import 문 없이 쓰는 같은 패키지의 타입은 "추론됨"으로 표시합니다. 합성 레포 11개의 정답과 import 관계를 대조합니다. Dart·TypeScript·JavaScript의 HTTP 요청과 Hono·Express·Fastify·FastAPI·Flask·Go(gin, echo, chi, fiber, net/http)·Spring MVC(Java·Kotlin의 `@RequestMapping`·`@GetMapping` 등) 라우트가 발견되면 HTML의 **HTTP connections**에서 메서드·경로와 양쪽 소스 위치를 볼 수 있습니다. 유일하게 매칭된 후보도 배포 호스트와 런타임 호출은 별도 확인이 필요합니다. Python 파일에 문자열로 적힌 SQL 파일 경로는 **SQL 파일 참조**로 연결하고, f-string처럼 실행 시점에 만들어지는 경로는 따라가지 않고 건수만 보여 줍니다. Jsonnet 라이브러리 폴더를 `jsonnet -J`로 지정하는 레포는 같은 폴더를 `--jpath DIR`(레포 기준 상대 경로, 여러 번 가능)로 넘기면 그 import가 확정으로 연결됩니다.

```sh
python3 evals/score.py
python3 evals/score_profile.py
python3 evals/score_columns.py
```

스킬을 설치한 Codex에서 `$arche 레포 분석`으로 시작하세요. 이어서 “번역기가 없을 때 흐름을 보여줘”, “이 두 커밋의 변경과 영향 후보를 설명해줘”, “이 투어를 Mermaid로 내보내줘”처럼 요청할 수 있습니다. Git 변경 목록에는 정적 의존성으로 찾은 영향 후보가 표시됩니다. 감사 규칙은 근거 줄과 함께 순환·반복 import를 표시합니다.

[클라이언트별 호출과 투어 재사용](docs/installation-and-reuse.md) · [Terra on/off 실험과 재채점](skills/arche-eval/scripts/studies/README.md)

[공개 후보 변경 사항](docs/release-notes.md) · [MIT 라이선스](LICENSE)

[공개 개발과 PR 절차](CONTRIBUTING.md)

## 평가 및 1.0 개발

`arche-eval`로 합성 레포의 코드 이해와 수정 행동을 평가하고, 저장된 실행을 모델 재호출 없이 채점할 수 있습니다.

[평가 사용법](docs/evaluation.md) · [정적 감사](docs/audit.md) · [RC 자료 호환성](docs/artifact-compatibility.md) · [릴리스 패키징](docs/releasing.md)
