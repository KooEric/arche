# PR 영향 댓글 GitHub Action 설계

2026-12-07 초안(빌더 점검 반영). 기준은 `main` 188d78c(v1.4.2)이다.

## 왜 만드는가

Arche의 결과물은 분석을 돌린 사람의 디스크에 있는 HTML이다. 써 본 사람이 만족해도 다른 사람에게 보일 길이 없고, 리포트에는 Arche로 돌아오는 링크도 없다. 자연스럽게 퍼지는 개발 도구는 산출물이 남의 눈에 띄는 곳에 놓인다(커버리지 댓글, 프리뷰 링크).

PR 댓글은 그런 자리다. 한 사람이 워크플로 파일 하나를 넣으면 그 레포에 PR을 올리고 리뷰하는 모든 사람이 매번 Arche의 결과를 본다. 내용도 Arche가 말하려는 것("AI가 바꾼 코드와 데이터를, 믿기 전에 확인한다")과 맞다. 이미 있는 `changes.py`가 두 커밋 사이의 영향 후보와 컬럼 영향을 계산하므로 새 분석은 필요 없다.

대상은 두 부류다. 사용자는 둘 다 받되 **SQL 우선**으로 정했다.

1. **SQL·dbt 레포의 데이터 엔지니어.** "이 PR이 바꾼 컬럼이 하류 어디까지 닿는가"를 근거 줄과 함께 보여 주는 도구가 드물다. 가장 먼저 공략할 틈새다.
2. **일반 코드 레포의 개발자.** 바뀐 파일에 의존하는 파일 목록이다. 대상은 넓지만 전이 의존이 수백 개가 될 수 있어 요약이 중요하다.

## 목표와 범위

**목표.** 같은 레포의 브랜치에서 열린 PR에 Arche가 영향 분석 댓글 하나를 달고, push마다 그 댓글을 고친다. SQL 변경이 있으면 컬럼 영향이 맨 위에 온다.

**이번 범위.**

1. 레포 루트의 `action.yml`(composite action). 사용자는 `uses: KooEric/arche@v1`을 쓴 워크플로 파일 하나만 넣는다.
2. `changes.json`을 PR 댓글 마크다운으로 바꾸는 새 스크립트 `skills/arche/scripts/pr_comment.py`.
3. 같은 마크다운을 워크플로의 Job Summary에도 쓴다. 댓글을 달 수 없을 때(포크 PR) 결과를 볼 유일한 곳이다.
4. 전체 리포트(`report.html`, `map.html`)를 워크플로 artifact로 올리고 댓글에서 그 실행으로 링크한다. 끌 수 있다.
5. Arche 레포 자신의 PR에 이 Action을 돌리는 워크플로(dogfooding이자 공개 데모).
6. README의 설치 안내와 예시 워크플로, `v1` 이동 태그 관리.

**하지 않는 것.**

- 포크 PR에 댓글 달기. 두 워크플로(`workflow_run`) 방식은 오픈소스 레포의 수요가 확인되면 문서로 더한다.
- `pull_request_target` 트리거. Arche는 대상 코드를 실행하지 않아 이론상 가능하지만, 이 트리거를 금지하는 팀이 많아 신뢰 비용이 크다.
- GitHub App이나 외부 서버. 비공개 코드를 사용자 인프라 밖으로 보내게 되어 "오프라인, 읽기 전용"이라는 신뢰를 깎는다.
- 에이전트(LLM) 호출. 댓글은 스크립트가 만든 사실만 담는다. 설명은 사용자가 에이전트에게 따로 묻는다.
- PR 체크를 실패시키는 정책(예: "영향 컬럼 N개 이상이면 실패"). 이번에는 정보 제공만 한다.
- 새 분석 로직. `changes.py`와 `column_impact`가 내는 것만 보여 준다.

**실패로 보는 것.** 동작해도 다음 중 하나면 실패다.

- 리뷰어가 댓글을 보고 무엇이 확정이고 무엇이 "가능한 영향"인지 구분하지 못한다.
- 파일 이름이나 컬럼 이름에 든 문자열이 댓글에서 마크다운·HTML·`@멘션`으로 해석된다.
- PR마다 댓글이 새로 쌓인다.
- 대상 레포의 코드나 설정이 Action 안에서 실행된다.
- 분석이 실패했는데 PR 체크도 실패해서 머지를 막는다(분석 실패는 경고로만 남긴다. 아래 "실패 처리").

## 접근

세 가지를 놓고 사용자가 A를 골랐다.

- **A. `action.yml` 하나 + `pull_request` 트리거 (선택).** 사용자는 파일 하나를 넣는다. 포크 PR에서는 토큰이 읽기 전용이라 댓글을 못 달고 Job Summary로 대신한다. dbt·SQL 영향 분석이 필요한 팀은 대부분 포크 없는 비공개 레포에서 일하므로 이 제약은 첫 대상에게 거의 영향이 없다. 설치 장벽이 가장 낮다.
- **B. 두 워크플로(`pull_request` + `workflow_run`).** 포크에 안전하지만 파일 두 개와 둘 사이의 artifact 전달을 사용자가 이해해야 한다. 나중에 A 위에 문서로 더한다.
- **C. `pull_request_target` 한 파일.** 위 "하지 않는 것" 참고.

## 사용자가 넣는 워크플로

```yaml
name: arche
on:
  pull_request:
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
      - uses: KooEric/arche@v1
```

`fetch-depth: 0`은 base 커밋과 merge-base를 찾는 데 필요하다. 이것이 없으면(얕은 클론) Action은 `fetch-depth: 0`을 넣으라는 경고를 남기고 성공으로 끝난다.

체크아웃은 `ref`를 따로 지정하지 않아도 된다. `pull_request`의 기본 체크아웃은 GitHub이 만든 병합 커밋(`refs/pull/N/merge`)인데, Action은 이 작업 트리를 스캔하지 않고 아래처럼 자기 작업 트리를 따로 만든다. 그래서 사용자의 앞 단계(dbt deps, 빌드 등)가 작업 공간에 파일을 만들어도 분석이 깨지지 않는다.

**입력(inputs).** 셋만 둔다.

| 입력 | 기본값 | 뜻 |
|---|---|---|
| `lang` | `en` | 댓글 언어. `en` 또는 `ko`. |
| `columns` | `true` | `false`면 컬럼 lineage를 끈다(`--no-columns`). SQL이 아주 많은 레포에서 시간을 줄인다. |
| `upload-report` | `true` | 전체 리포트를 artifact로 올릴지. |

`github-token`은 입력으로 받지 않고 `github.token`을 쓴다(빌더가 필요하면 기본값이 `github.token`인 입력으로 열어도 된다).

## 동작 흐름

1. **준비.** `python3`가 3.9 이상인지 확인한다. GitHub 호스티드 Ubuntu 러너에는 있다. 없으면 경고를 남기고 끝난다. `setup-python`은 쓰지 않는다(시간과 의존을 줄인다).
2. **비교할 두 커밋.** head는 PR 브랜치의 끝 커밋 `github.event.pull_request.head.sha`다. 병합 커밋이 아니다(충돌이 있는 PR에는 병합 커밋이 없다). base는 `git merge-base <pull_request.base.sha> <head>`다. base 브랜치의 최신 커밋을 그대로 쓰면 PR 이후 base에 들어온 변경까지 섞이기 때문이다.
3. **분석용 작업 트리 하나.** `git worktree add --detach "$RUNNER_TEMP/arche-src/<레포 이름>" <base>`로 깨끗한 작업 트리를 만든다. base와 head를 **같은 경로**에서 차례로 스캔해야 한다. `render.py --base-out`이 두 스냅샷의 `root`와 `name`이 같은지 검사하기 때문이다(render.py:146-150). 폴더 이름을 원래 레포 이름으로 두면 리포트의 레포 이름도 맞는다.
4. **base 스캔.** 그 작업 트리에서 `arche.py`로 스캔·import·렌더해 `$RUNNER_TEMP/arche/base`에 둔다.
5. **head 스캔.** 같은 작업 트리를 `git checkout --detach <head>`로 옮기고 같은 옵션으로 `$RUNNER_TEMP/arche/head`에 둔다. 두 스냅샷 모두 `dirty: false`여야 비교가 된다(arche_lib/changes.py:111). 스캔 출력은 작업 트리 밖에 두므로 깨끗함이 유지된다.
6. **비교.** `changes.py --out head --base-out base --base <base> --head <head>`. 두 스냅샷을 비교하므로 컬럼 영향은 `seed: column_diff`(컬럼 단위로 정확한 쪽)가 된다.
7. **리포트.** `render.py --out head --base-out base --lang <lang>`로 비교 리포트를 만든다. 리포트 언어도 `lang` 입력을 따른다.
8. **댓글 마크다운.** `pr_comment.py --out head --lang <lang> [--run-url URL]` → `comment.md`.
9. **게시.** `comment.md`를 Job Summary(`$GITHUB_STEP_SUMMARY`)에 쓴다. 그리고 PR 댓글 중 첫 줄이 표지 `<!-- arche:pr-impact -->`인 것을 찾아 있으면 고치고 없으면 새로 단다. GitHub REST API를 `gh api`로 부른다(러너에 있다). 403이면(포크 PR) 경고 한 줄을 남기고 성공으로 끝난다.
10. **artifact.** `upload-report`가 켜져 있으면 `report.html`과 `map.html`을 `actions/upload-artifact@v4`로 올린다. 댓글의 "전체 리포트" 링크는 이 워크플로 실행 페이지(`$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID`)를 가리킨다. 리포트에는 소스 줄이 들어 있지만 artifact는 같은 레포 권한 안에 남는다.

스크립트는 Action 경로(`$GITHUB_ACTION_PATH/skills/arche/scripts`)의 절대 경로로 `python3 -B -E -s`로 돌린다. `-I`는 쓰지 않는다. `-I`는 스크립트 폴더까지 import 경로에서 빼서 `arche_lib`를 못 찾는다. 스크립트를 경로로 실행하면 import 경로에는 스크립트 폴더만 들어가고 현재 폴더는 들어가지 않으므로, `-E`(PYTHON* 환경 변수 무시)와 `-s`(사용자 site-packages 무시)로 충분하다.

분석용 작업 트리의 `git` 명령에는 `-c core.hooksPath=/dev/null`을 붙여 대상 레포가 체크아웃 훅을 실행할 여지를 없앤다.

## 댓글 모양

SQL 변경이 있을 때(언어 `ko`):

```markdown
<!-- arche:pr-impact -->
### Arche 영향 분석

`a1b2c3d` → `e4f5a6b` · 바뀐 파일 4개 · [전체 리포트](RUN_URL)

#### 컬럼 영향
바뀐 컬럼 2개가 하류 컬럼 7개, 테이블 3개(그중 키로 쓰는 테이블 1개), 파일 5개에 닿습니다.

| 바뀐 컬럼 | 변경 | 정의한 파일 |
|---|---|---|
| `mart.revenue.net_amount` | 정의 변경 | `models/mart/revenue.sql` |
| `stage.orders.cust_id` | 삭제 | `models/stage/orders.sql` |

<details><summary>영향받는 하류 컬럼 7개</summary>

- `mart.ltv.total_net` (검증됨)
- `report.daily.net` (추론됨 · 확인 필요)
- `report.weekly.net` (해석 못 함 · 확인 필요)
- …

키(필터·조인·그룹·정렬)로 쓰는 테이블: `report.alerts` (필터)
</details>

#### 파일 영향
바뀐 파일 4개에 의존하는 파일 후보가 12개 있습니다.

| 바뀐 파일 | 상태 | 의존 후보 |
|---|---|---|
| `src/billing/tax.py` | 수정 | 9 |
| `src/api/routes.py` | 수정 | 3 |
| `docs/x.md` | 수정 | 분석 대상 아님 |

<details><summary>의존 후보 전체</summary>
…
</details>

<sub>의존 후보는 정적 import로 찾은 가능한 영향이며 실행 경로를 보장하지 않습니다. · arche v1.5.0</sub>
```

규칙.

- **순서.** `column_impact`에 seed가 하나라도 있으면 "컬럼 영향"이 먼저, 없으면 그 구역을 빼고 "파일 영향"만 둔다.
- **확정과 가능성.** Git 변경(바뀐 파일, 바뀐 컬럼)은 사실로, 의존 후보와 하류 컬럼은 "후보"·"닿습니다"로 쓴다. 하류 컬럼마다 `verified`면 "검증됨", `inferred`면 "추론됨 · 확인 필요", `unresolved`면 "해석 못 함 · 확인 필요"를 붙인다.
- **하류 숫자의 출처.** 컬럼 수는 `column_impact.affected`, 테이블 수는 `affected_tables`, 파일 수는 `affected_files`의 길이다. `affected_tables`에는 `used_by` 테이블도 들어 있으므로 괄호 안에 `used_by` 수를 따로 밝히고, `used_by` 테이블은 `<details>` 끝에 따로 나열한다.
- **바뀐 컬럼 순서.** `column_impact.seeds`를 변경 종류(삭제 → 정의 변경 → 추가), 다음 컬럼 이름 순으로 놓는다. seed마다 하류 수를 세지 않는다. 그러려면 그래프를 seed마다 다시 걸어야 해서 "새 분석 로직 없음"에 어긋난다. `seed: file`(한 스냅샷 비교)이면 변경 칸에 "이 파일이 씀"이라고 쓴다.
- **파일의 의존 후보.** 두 스냅샷 비교이므로 `comparison`을 쓴다. 삭제된 파일은 `comparison.base.paths`, 나머지(이름 변경 포함)는 `comparison.head.paths`다. 그 쪽의 `state`가 `unknown`이면 "분석 대상 아님", `absent`면 0으로 둔다.
- **요약 먼저.** 바뀐 파일 표는 의존 후보 수가 많은 순서, 같으면 경로 순이다. 바뀐 컬럼 표와 함께 각 최대 10개, 나머지는 "외 N개". 전체 목록은 `<details>` 안에 넣는다.
- **길이 상한.** GitHub 댓글은 65,536자까지다. 렌더러는 60,000자를 넘지 않게 `<details>` 목록부터 자르고, 잘랐으면 "목록이 길어 일부만 보입니다. 전체는 리포트에서"라고 쓴다.
- **상태 문구.** `changes.json`과 `column_impact`의 상태를 사람 말로 옮긴다.
  - `impact_available: false` → "이 커밋의 의존 그래프를 만들지 못해 의존 후보를 계산하지 않았습니다."
  - 추가·삭제·이름 변경은 상태 칸에, 이름 변경은 `old → new`로.
  - `column_impact.truncated` → "하류 탐색이 상한에 닿아 일부만 보입니다."
  - `reason: columns_disabled` → "컬럼 lineage가 꺼져 있습니다(`columns: false`)."
  - `reason: base_without_columns`·`graph_mismatch` → 원인 한 줄.
- **영향이 없을 때도** 짧은 댓글을 달아(또는 고쳐) "의존 후보가 없습니다"라고 쓴다. 이전 push의 댓글이 낡은 채 남지 않게 한다.
- **푸터.** 작은 글씨로 해석 주의 한 줄, Arche 버전, Arche 레포 링크. 이것이 입소문의 통로다.

## 신뢰할 수 없는 문자열

파일 경로, 컬럼 이름, 테이블 이름은 대상 레포에서 온 데이터다. 댓글에 넣기 전에 다음을 지킨다.

- 모든 이름은 인라인 코드로 감싼다. 이름 안의 백틱 개수보다 긴 백틱 울타리를 쓰고, 줄바꿈과 제어 문자는 `?`로 바꾼다.
- 표 칸에 들어가는 값의 `|`는 이스케이프한다.
- 인라인 코드 밖에 이름을 쓰지 않는다. 그래서 `@`, `#123`, HTML 태그, 링크 문법이 해석될 자리가 없다.
- 이름 하나는 200자에서 자르고 `…`를 붙인다.

렌더러 단위 테스트가 이 규칙을 직접 검사한다(`` a`b ``, `<img src=x>`, `@team`, `|`, 줄바꿈이 든 이름).

## 실패 처리

분석은 PR을 막지 않는다. 다음 경우 Action은 **경고(`::warning::`)와 Job Summary 한 줄을 남기고 성공으로 끝난다**.

- 얕은 클론이라 base나 merge-base를 찾지 못함.
- Python이 없거나 3.9 미만.
- 스캔·비교·렌더 중 하나가 0이 아닌 코드로 끝남(stderr 마지막 20줄을 Job Summary에 접어서 넣는다).
- 댓글 API가 403·404.

이때 이미 달린 댓글이 있으면 "이번 커밋은 분석하지 못했습니다(실행 링크)"로 고친다. 낡은 결과가 최신처럼 보이지 않게 하기 위해서다.

`pull_request`가 아닌 이벤트에서 실행되면 "PR 이벤트에서만 동작합니다"라는 경고를 남기고 끝난다.

## 버전과 배포

- `action.yml`은 레포 루트에 둔다. Marketplace 등록 조건이다. `name`은 Marketplace에서 겹치지 않게 `Arche PR impact`로 하고 `branding`(아이콘, 색)을 넣는다.
- 사용자는 `@v1`을 쓴다. 버전을 고정하려면 `@v1.5.0`처럼 정확한 태그를 쓴다.
- `v1` 이동 태그는 `release.yml`의 release 잡이 `vX.Y.Z` 형식(정식 릴리스) 태그를 처리할 때만 그 커밋으로 강제 이동한다. 프리릴리스 태그(`-rc` 등)에서는 옮기지 않는다. 이 잡은 이미 `contents: write`를 가지고, `GITHUB_TOKEN`으로 push한 태그는 새 워크플로를 시작하지 않으므로 `release.yml`(`tags: ['v*']`)이 다시 돌지 않는다. 사람이 `v1`을 직접 push하면 `release.yml`이 돌다 `vX.Y.Z` 검사(tools/package-release.py)에서 실패하므로 README에 손으로 옮기지 말라고 적는다. 메이저가 바뀌면 새 이동 태그를 쓴다.
- Marketplace 게시는 릴리스 화면에서 사람이 체크하는 단계라 자동화하지 않는다. README에 절차를 적는다.
- 버전은 1.5.0으로 올린다(새 사용자 기능).

## 테스트

- **렌더러 단위 테스트**(`tests/unit/test_pr_comment.py`). 손으로 만든 `changes.json` fixture로 검사한다: 컬럼 영향 있음·없음, `impact_available: false`, 각 `reason`, 이름 변경·삭제, 10개 넘는 목록의 "외 N개", 60,000자 상한, 신뢰할 수 없는 문자열, `en`·`ko`. 결과는 기대 마크다운 파일과 비교한다.
- **head 커밋과 작업 공간 테스트.** 작업 공간에 추적되지 않은 파일이 있고 체크아웃이 병합 커밋이어도 비교가 성공하는지 본다.
- **끝에서 끝 테스트.** 임시 Git 레포(`evals/fixtures/column-lineage`를 복사)에서 두 커밋을 만들고 Action의 셸 단계를 GitHub 없이 돌리는 스크립트를 테스트에서 부른다. 댓글 API 호출만 빼고 `comment.md`와 Job Summary 파일이 생기는지, 컬럼 영향이 먼저 오는지 본다. 그러려면 Action의 셸 로직을 `action.yml` 안이 아니라 `skills/arche/scripts/` 아래의 스크립트 하나에 두고, `action.yml`은 그것을 부르기만 한다(빌더 판단으로 Python이든 셸이든 된다).
- **dogfooding.** Arche 레포에 `uses: ./`로 이 Action을 돌리는 워크플로를 더한다. 이 레포의 PR이 실제 댓글을 받는 첫 사례이자 README에서 보여 줄 예시가 된다.

## 빌더에게 맡기는 것

- 셸·Python 분담과 파일 배치(위 테스트 조건만 지키면 된다).
- 댓글 문구의 세부 표현과 영어판 번역.
- 하류 컬럼 목록을 파일별로 묶을지 평평하게 둘지.
- 댓글 찾기에 쓰는 API 페이지 처리 방식.
