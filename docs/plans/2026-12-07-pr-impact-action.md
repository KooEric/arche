# PR 영향 댓글 GitHub Action Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 같은 레포 브랜치의 PR마다 Arche가 영향 분석 댓글 하나를 달고 push마다 고치는 composite GitHub Action(`uses: KooEric/arche@v1`)을 만든다. SQL 변경이 있으면 컬럼 영향이 맨 위에 온다.

**Architecture:** 댓글 마크다운은 스킬 안의 순수 렌더러 `arche_lib/pr_comment.py`와 CLI `scripts/pr_comment.py`가 `changes.json`에서 만든다(오프라인, 네트워크 없음). GitHub 전용 부분은 스킬 밖 `action/`에 둔다: `action/pr_impact.py`가 자기 작업 트리에서 base·head를 같은 경로로 차례로 스캔하고 `changes.py`·`render.py`·`pr_comment.py`를 부르며, `action/post_comment.sh`가 `gh api`로 표지 댓글을 찾아 고치거나 새로 단다. 루트 `action.yml`은 이 둘과 Job Summary, artifact 업로드를 잇기만 한다.

**Tech Stack:** Python 3.9+ 표준 라이브러리, bash, `gh` CLI(러너 기본 제공), pytest.

**Spec:** [docs/specs/2026-12-07-pr-impact-action-design.md](../specs/2026-12-07-pr-impact-action-design.md)

## Global Constraints

- Python 3.9에서 동작한다. `match` 문, 런타임 `X | Y` 타입을 쓰지 않는다. 표준 라이브러리만 쓴다(`tests/test_stdlib_only.py`가 스킬 폴더를 검사한다. `action/`도 같은 규칙을 따른다).
- 스킬 폴더(`skills/arche`)에는 네트워크 코드를 넣지 않는다. GitHub API 호출은 `action/post_comment.sh`에만 있다.
- 스크립트는 절대 경로로 `python3 -B -E -s`로 실행한다. `-I`는 쓰지 않는다(`arche_lib` import가 깨진다).
- 분석 작업 트리의 git 명령에는 `-c core.hooksPath=/dev/null`을 붙인다. 대상 레포의 코드·훅·설정을 실행하지 않는다.
- 댓글 첫 줄은 정확히 `<!-- arche:pr-impact -->`다. 댓글은 60,000자를 넘지 않는다(`MAX_CHARS = 60000`). 표는 최대 10행(`TOP = 10`), 이름 하나는 200자(`NAME_LIMIT = 200`)에서 자르고 `…`를 붙인다.
- 대상 레포에서 온 이름(경로, 컬럼, 테이블)은 언제나 인라인 코드 안에만 쓴다.
- 분석 실패는 PR을 막지 않는다: `::warning::`과 Job Summary 한 줄, 성공 종료.
- Action 입력은 `lang`(`en`|`ko`, 기본 `en`), `columns`(기본 `true`), `upload-report`(기본 `true`) 셋뿐이다.
- 버전은 `1.5.0`.
- 문구는 i18n 규칙을 따른다: 영어 원문을 키로 `arche_lib/i18n.py`의 `_KO`에 한국어를 더한다.

## Review Focus

1. **바뀐 파일이 수백 개인 PR(대규모 리포맷).** 댓글이 60,000자 안에 들고 "목록이 길어 일부만" 문구가 나와야 한다 → Task 2 `test_huge_change_stays_under_limit`.
2. **PR 작업 공간이 지저분하거나 병합 커밋으로 체크아웃된 경우.** 그래도 비교가 성공해야 한다 → Task 4 `test_dirty_merge_checkout_still_compares`.
3. **이름에 백틱·`|`·줄바꿈·`<img>`·`@team`이 든 파일.** 렌더된 마크다운에서 해석되지 않아야 한다 → Task 1 `test_hostile_names_stay_inert`.
4. **다른 사람이 표지 문자열로 시작하는 댓글을 단 경우.** 봇 자신의 댓글만 고치고 남의 댓글은 건드리지 않아야 한다 → Task 5 `test_ignores_marker_from_other_users`.
5. **영향이 사라진 push(되돌림 커밋).** 이전 댓글이 "의존 후보가 없습니다"로 고쳐져야 한다 → Task 2 `test_no_impact_still_renders_short_comment`.

---

### Task 1: 안전한 이름 표기와 문구

**Files:**
- Create: `skills/arche/scripts/arche_lib/pr_comment.py`
- Modify: `skills/arche/scripts/arche_lib/i18n.py` (`_KO`에 이 계획의 문구 추가)
- Test: `tests/unit/test_pr_comment.py`

**Interfaces:**
- Produces: `MARKER: str`, `MAX_CHARS = 60000`, `TOP = 10`, `NAME_LIMIT = 200`, `code(text: str) -> str`(인라인 코드 한 덩이), `cell(text: str) -> str`(`code` 결과에서 `|`를 `\|`로)

- [ ] **Step 1: 실패하는 테스트**

```python
from arche_lib import pr_comment as pc

def test_code_wraps_with_longer_fence():
    assert pc.code("a`b") == "`` a`b ``"
    assert pc.code("plain") == "`plain`"

def test_hostile_names_stay_inert():
    for name in ["<img src=x>", "@team", "#12", "[x](http://e)", "a\nb", "a\x07b"]:
        out = pc.code(name)
        assert out.startswith("`") and out.endswith("`")
        assert "\n" not in out and "\x07" not in out
    assert pc.cell("a|b") == "`a\\|b`"

def test_long_names_are_cut():
    out = pc.code("x" * 500)
    assert out.endswith("…`") and len(out) <= pc.NAME_LIMIT + 4
```

`pyproject.toml`의 `pythonpath`에 `skills/arche/scripts`가 있으므로 `from arche_lib import pr_comment as pc`로 바로 import한다.

- [ ] **Step 2: 실행해 실패 확인** — `python -m pytest tests/unit/test_pr_comment.py -q` → `ModuleNotFoundError: arche_lib.pr_comment`.
- [ ] **Step 3: 구현** — 제어 문자와 줄바꿈은 `?`로 바꾸고, 200자 넘으면 199자 + `…`. 울타리는 이름 안 가장 긴 백틱 연속보다 한 개 길게, 이름이 백틱으로 시작·끝나면 양쪽에 공백.
- [ ] **Step 4: 통과 확인** — 같은 명령 → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: PR 댓글용 안전한 이름 표기"`

---

### Task 2: 댓글 본문 렌더러

**Files:**
- Modify: `skills/arche/scripts/arche_lib/pr_comment.py`
- Modify: `skills/arche/scripts/arche_lib/i18n.py`
- Test: `tests/unit/test_pr_comment.py`

**Interfaces:**
- Consumes: Task 1의 `code`, `cell`, 상수들. `changes.json`(두 스냅샷 비교 결과: `base`, `head`, `impact_available`, `files[].status|path|old_path|comparison.{base,head}.{state,paths}`, 선택 `column_impact.{available,reason,seeds,affected,used_by,affected_files,affected_tables,truncated}`).
- Produces: `build(changes: dict, lang: str, version: str, run_url: Optional[str] = None) -> str`, `failure(lang: str, version: str, run_url: Optional[str] = None) -> str`

규칙(스펙 "댓글 모양" 그대로):
- 머리: `MARKER`, `### Arche impact`(ko: `### Arche 영향 분석`), 커밋 7자 `base → head`, 바뀐 파일 수, `run_url`이 있으면 "전체 리포트" 링크.
- 컬럼 구역은 `column_impact.seeds`가 비어 있지 않을 때만, 파일 구역보다 먼저. seed 순서: `removed` → `redefined` → `added` → `file`, 그다음 `column`. 요약 문장의 수는 `len(affected)`, `len(affected_tables)`(괄호에 `len(used_by)`), `len(affected_files)`.
- 하류 컬럼 라벨: `verified` "검증됨", `inferred` "추론됨 · 확인 필요", `unresolved` "해석 못 함 · 확인 필요". `used_by`는 `<details>` 끝에 따로.
- 파일 의존 후보: `deleted`는 `comparison.base`, 나머지는 `comparison.head`. `state: unknown` → "분석 대상 아님", `absent` → 0. 정렬은 후보 수 내림차순, 같으면 경로. 이름 변경은 `old → new`.
- 상태 문구: `impact_available: false`, `column_impact.truncated`, `reason` 세 종류(`columns_disabled`, `base_without_columns`, `graph_mismatch`). 영향이 하나도 없으면 "의존 후보가 없습니다" 한 줄.
- 표 10행 초과분은 "외 N개", 전체 목록은 `<details>`. 합이 `MAX_CHARS`를 넘으면 `<details>` 목록을 뒤에서부터 줄이고 "목록이 길어 일부만 보입니다. 전체는 리포트에서" 문구.
- 푸터: `<sub>` 해석 주의 한 줄 · `arche v{version}` · `https://github.com/KooEric/arche` 링크.
- `failure()`: `MARKER` + 머리 + "이번 커밋은 분석하지 못했습니다" + 실행 링크 + 푸터.

- [ ] **Step 1: 실패하는 테스트** — 손으로 만든 `changes` dict를 돌려주는 도우미 `_changes(**over)`를 두고 다음을 쓴다.
  - `test_columns_come_before_files`: seeds가 있으면 `out.index("Column impact") < out.index("File impact")`.
  - `test_no_columns_section_without_seeds`
  - `test_seed_order_removed_redefined_added`
  - `test_downstream_status_labels` (`verified`/`inferred`/`unresolved` 세 문구가 모두 나옴, ko)
  - `test_used_by_tables_counted_and_listed` (요약의 괄호 수와 `<details>` 끝 목록)
  - `test_deleted_file_uses_base_side`, `test_unknown_state_reads_not_analyzed`, `test_rename_shows_old_and_new`
  - `test_files_sorted_by_candidates_then_path`, `test_more_than_top_rows_says_and_n_more`
  - `test_impact_unavailable_message`, `test_each_column_reason_message` (parametrize 세 reason), `test_truncated_message`
  - `test_no_impact_still_renders_short_comment` (files 있음, 모든 paths 빈 목록 → "No dependent candidates" 문구와 `MARKER`)
  - `test_huge_change_stays_under_limit` (파일 3,000개, 각 후보 50개 → `len(out) <= MAX_CHARS`, 잘림 문구 있음, 표는 10행)
  - `test_first_line_is_marker_and_footer_has_version` (`out.splitlines()[0] == MARKER`, `"arche v1.5.0"` in out)
  - `test_failure_comment`
  - `test_english_and_korean` (같은 입력의 en/ko가 다르고 ko에 영어 머리가 없음)
- [ ] **Step 2: 실패 확인** — `python -m pytest tests/unit/test_pr_comment.py -q` → `AttributeError: build`.
- [ ] **Step 3: 구현** — `build`, `failure`와 구역별 비공개 도우미. 문구는 영어 원문으로 쓰고 `i18n.translator(lang)`로 옮긴다. `_KO`에 모든 새 문구를 넣는다.
- [ ] **Step 4: 통과 확인** — 같은 명령 → PASS. `python -m pytest tests/test_stdlib_only.py -q` → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: changes.json을 PR 댓글 마크다운으로 렌더"`

---

### Task 3: `pr_comment.py` CLI

**Files:**
- Create: `skills/arche/scripts/pr_comment.py`
- Test: `tests/unit/test_pr_comment_cli.py`

**Interfaces:**
- Consumes: `pr_comment.build`, `pr_comment.failure`, `arche_lib.__version__`, `cli.run`, `jsonio.read_json`.
- Produces: `pr_comment.py --out RUN --output FILE [--lang en|ko] [--run-url URL] [--failed]`. `--failed`면 `RUN/changes.json` 없이 `failure()`를 쓴다. `FILE`은 `RUN` 밖이어도 된다. 요약 JSON `{"step": "pr_comment", "output": FILE, "chars": N}`. `changes.json`이 없거나 깨졌으면 `IntegrityError`.

- [ ] **Step 1: 실패하는 테스트** — `test_changes_cli.py`의 `_snapshot` 방식으로 두 커밋 레포를 만들고 `changes.py`를 돌린 뒤:
  - `test_cli_writes_comment` (returncode 0, 파일 첫 줄이 MARKER, 요약의 `chars` = 파일 길이)
  - `test_cli_failed_needs_no_changes` (`--failed`, 빈 RUN 폴더 → returncode 0)
  - `test_cli_missing_changes_fails` (returncode != 0, stderr에 `changes.json`)
- [ ] **Step 2: 실패 확인** — `python -m pytest tests/unit/test_pr_comment_cli.py -q` → FAIL(스크립트 없음).
- [ ] **Step 3: 구현** — 기존 스크립트처럼 3.9 검사, `argparse`, `cli.run(main)`. 버전은 `arche_lib.__version__`.
- [ ] **Step 4: 통과 확인** — 같은 명령 → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: pr_comment.py CLI"`

---

### Task 4: base·head 비교 실행기 `action/pr_impact.py`

**Files:**
- Create: `action/pr_impact.py`
- Test: `tests/unit/test_action_pr_impact.py`

**Interfaces:**
- Consumes: 스킬 스크립트 `arche.py`, `changes.py`, `render.py`, `pr_comment.py`(하위 프로세스, `[sys.executable, "-B", "-E", "-s", 스크립트 절대 경로, ...]`).
- Produces: `pr_impact.py --repo WORKSPACE --base-sha SHA --head-sha SHA --work DIR [--lang en|ko] [--no-columns] [--run-url URL]`. 항상 종료 코드 0(인자 오류만 2). 마지막 줄 요약 JSON:
  `{"status": "ok"|"failed", "comment": "<DIR>/comment.md", "report": path|null, "map": path|null, "reason": str|null, "log": "<DIR>/arche.log"}`.
  `failed`여도 `comment.md`(실패 댓글)를 쓴다. 각 하위 프로세스의 stderr는 `arche.log`에 이어 쓴다.

흐름(스펙 "동작 흐름" 2-8):
1. `git -C REPO cat-file -e HEAD_SHA^{commit}`, `BASE_SHA^{commit}` 확인. 없으면 `reason: "missing_commit"`(얕은 클론). `merge-base BASE HEAD` 실패도 같은 reason.
2. `DIR/src/<REPO 폴더 이름>`에 `git -c core.hooksPath=/dev/null -C REPO worktree add --detach <경로> <merge-base>`.
3. `arche.py <경로> --out DIR/base --lang L [--no-columns]`.
4. `git -c core.hooksPath=/dev/null -C <경로> checkout -q --detach HEAD_SHA`, `arche.py ... --out DIR/head`.
5. `changes.py --out DIR/head --base-out DIR/base --base <merge-base> --head HEAD_SHA`.
6. `render.py --out DIR/head --base-out DIR/base --lang L`.
7. `pr_comment.py --out DIR/head --output DIR/comment.md --lang L [--run-url]`.
8. 끝나면(성공·실패 모두) `git -C REPO worktree remove --force <경로>`.
단계가 실패하면 `reason`은 단계 이름(`scan_base`, `scan_head`, `changes`, `render`, `comment`)이고 `pr_comment.py --failed`로 실패 댓글을 쓴다.

- [ ] **Step 1: 실패하는 테스트**
  - `test_column_lineage_pr_puts_columns_first`: `make_repo`로 `evals/fixtures/column-lineage/repo` 내용을 커밋(base), `head/dags/sql/stage.sql`을 덮어 커밋(head). 실행 → `status == "ok"`, `comment.md`에 `` `stage.orders.ts` `` 와 "Column impact"가 "File impact"보다 앞, report·map 파일 존재. (컬럼 id 표기는 렌더러 출력을 보고 맞춘다.)
  - `test_dirty_merge_checkout_still_compares`: 위 레포에서 작업 트리를 base로 되돌리고(`checkout -q <base>`) 추적 안 된 파일 `junk.txt`를 만든 뒤 같은 SHA로 실행 → `status == "ok"`.
  - `test_missing_commit_fails_softly`: 존재하지 않는 base SHA → returncode 0, `status == "failed"`, `reason == "missing_commit"`, `comment.md`에 MARKER.
  - `test_worktree_is_removed`: 실행 후 `git worktree list`에 `DIR/src`가 없음.
  - `test_repo_untouched`: 실행 전후 `git status --porcelain`과 `HEAD`가 같음.
- [ ] **Step 2: 실패 확인** — `python -m pytest tests/unit/test_action_pr_impact.py -q` → FAIL.
- [ ] **Step 3: 구현** — `subprocess.run(..., capture_output=True, text=True)`, 단계 하나에 함수 하나(각 50줄 미만). 스킬 스크립트 경로는 `Path(__file__).resolve().parent.parent / "skills/arche/scripts"`.
- [ ] **Step 4: 통과 확인** — 같은 명령 → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: PR base·head 비교 실행기"`

---

### Task 5: 댓글 게시 스크립트 `action/post_comment.sh`

**Files:**
- Create: `action/post_comment.sh`
- Test: `tests/unit/test_action_post_comment.py`

**Interfaces:**
- Consumes: 환경 변수 `GH_TOKEN`, `GITHUB_REPOSITORY`, `PR_NUMBER`, 인자 `COMMENT_FILE`.
- Produces: 종료 코드 항상 0. 표지 댓글을 고쳤으면 stdout `updated <id>`, 새로 달았으면 `created`, 권한 문제면 `::warning::`로 시작하는 줄과 `skipped`.

동작: `gh api --paginate "repos/$GITHUB_REPOSITORY/issues/$PR_NUMBER/comments" --jq '.[] | select(.user.login == "github-actions[bot]" and (.body | startswith("<!-- arche:pr-impact -->"))) | .id'`의 첫 id가 있으면 `gh api -X PATCH repos/.../issues/comments/<id> -F body=@FILE`, 없으면 `gh api -X POST repos/.../issues/$PR_NUMBER/comments -F body=@FILE`. `gh`가 0이 아니면 경고 후 `skipped`. `set -u`, `set -e`는 쓰지 않는다(실패를 직접 다룬다).

- [ ] **Step 1: 실패하는 테스트** — `tmp_path/bin/gh` 가짜 스크립트(호출 인자를 파일에 적고, 환경 변수로 정한 출력·종료 코드를 낸다)를 `PATH` 앞에 둔다.
  - `test_updates_existing_bot_comment` (목록 호출이 `123` 출력 → PATCH `.../comments/123`, stdout `updated 123`)
  - `test_creates_when_none` (목록 빈 출력 → POST, `created`)
  - `test_ignores_marker_from_other_users` (`--jq` 필터 문자열에 `github-actions[bot]` 조건이 들어 있는지 인자 기록으로 확인)
  - `test_forbidden_warns_and_succeeds` (POST가 종료 코드 1 → returncode 0, stdout에 `::warning::`, `skipped`)
- [ ] **Step 2: 실패 확인** — `python -m pytest tests/unit/test_action_post_comment.py -q` → FAIL.
- [ ] **Step 3: 구현** — bash 스크립트, 실행 권한(`chmod +x`, git에 `100755`).
- [ ] **Step 4: 통과 확인** — 같은 명령 → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: PR 댓글 게시 스크립트"`

---

### Task 6: `action.yml`, dogfooding, 릴리스, 문서

**Files:**
- Create: `action.yml`
- Create: `.github/workflows/arche-pr.yml`
- Modify: `.github/workflows/release.yml` (release 잡 끝에 `v1` 이동 단계)
- Modify: `skills/arche/scripts/arche_lib/__init__.py` (`__version__ = "1.5.0"`)
- Modify: `README.md`, `docs/release-notes.md`
- Test: `tests/unit/test_action_manifest.py`

**Interfaces:**
- Consumes: Task 4 `pr_impact.py`의 요약 JSON, Task 5 `post_comment.sh`.

`action.yml`(composite): `name: Arche PR impact`, `description`, `branding: {icon: map, color: blue}`, 입력 셋(Global Constraints). 단계:
1. 이벤트가 `pull_request`가 아니면 `::warning::Arche PR impact runs on pull_request events only.` 후 이후 단계 건너뜀(`if:`).
2. `python3` 3.9 이상 확인. 아니면 경고, 건너뜀.
3. `python3 -B -E -s "$GITHUB_ACTION_PATH/action/pr_impact.py" --repo "$GITHUB_WORKSPACE" --base-sha <pull_request.base.sha> --head-sha <pull_request.head.sha> --work "$RUNNER_TEMP/arche" --lang ... [--no-columns] --run-url "$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"`. 요약 JSON의 `status`, `report`, `map`, `reason`을 step output으로. `failed`면 `::warning::`과 `arche.log` 마지막 20줄을 Job Summary의 `<details>`에. `reason`이 `missing_commit`이면 경고 문구에 "actions/checkout에 `fetch-depth: 0`을 넣으세요"를 쓴다.
4. `comment.md`를 `$GITHUB_STEP_SUMMARY`에 덧붙인다.
5. `GH_TOKEN: ${{ github.token }}`, `PR_NUMBER`로 `post_comment.sh`.
6. `upload-report == 'true'`이고 report가 있으면 `actions/upload-artifact@v4`로 report·map 업로드(이름 `arche-report`).
입력값은 `${{ inputs.* }}`를 셸에 바로 넣지 말고 `env:`로 넘긴다.

`.github/workflows/arche-pr.yml`: 스펙의 사용자 워크플로와 같되 `uses: ./`, `with: {lang: ko}`.

`release.yml` 추가 단계: `RELEASE_TAG`가 `^v1\.[0-9]+\.[0-9]+$`일 때만 `git tag -f v1 "$RELEASE_TAG^{commit}" && git push -f origin refs/tags/v1`(잡의 `GITHUB_TOKEN`, 이미 `contents: write`).

README: "Claude Code: 두 줄" 다음에 "PR 댓글: GitHub Action" 절 — 워크플로 예시, 입력 표, 포크 PR은 Job Summary만, `v1` 태그를 손으로 옮기지 말 것, Marketplace 게시는 릴리스 화면에서 사람이 체크. release-notes에 `## 1.5.0`.

- [ ] **Step 1: 실패하는 테스트** — `tests/unit/test_action_manifest.py`(YAML 파서 없이 텍스트로 검사):
  - `test_action_inputs_are_exactly_three` (`inputs:` 아래 최상위 키가 `lang`, `columns`, `upload-report`)
  - `test_action_runs_scripts_without_isolated_flag` (`-B -E -s` 포함, ` -I ` 없음)
  - `test_inputs_go_through_env` (`run:` 블록 안에 `${{ inputs.` 없음)
  - `test_release_moves_v1_only_for_stable_tags` (release.yml에 `^v1\.[0-9]+\.[0-9]+$`와 `refs/tags/v1`)
  - `test_version_is_1_5_0`
- [ ] **Step 2: 실패 확인** — `python -m pytest tests/unit/test_action_manifest.py -q` → FAIL.
- [ ] **Step 3: 구현** — 위 파일들.
- [ ] **Step 4: 통과 확인** — `python -m pytest -q && python evals/score.py && python evals/score_columns.py` → 모두 통과.
- [ ] **Step 5: Commit** — `git commit -m "feat: Arche PR impact GitHub Action 1.5.0"`
- [ ] **Step 6: 실제 확인** — 브랜치를 push하고 PR을 열어 `arche-pr.yml`이 댓글을 다는지, 두 번째 push에서 같은 댓글이 고쳐지는지 본다. (이 단계는 사용자 승인 후. 결과와 댓글 링크를 보고한다.)
