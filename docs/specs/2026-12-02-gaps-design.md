# 스캔이 남긴 빈칸(gaps)과 에이전트 답 설계

2026-12-02 초안(빌더 점검 반영). 대상 버전은 **1.4.0**이다. 기준은 `main` b9a9005(v1.3.2)이다.

## 왜 바꾸는가

Arche는 두 층으로 일한다. 스크립트는 표준 라이브러리만으로 파일, import, 라우트, SQL 리니지를 근거와 함께 뽑는다. 호스트 에이전트(Codex, Claude Code, Cursor)는 `brief.txt`를 읽고 `map.json`, `descriptions/*.json`, 투어를 쓴다. 스크립트가 확신하지 못한 곳을 에이전트가 소스를 읽어 메우는 것이 원래 이 구조의 장점인데, 지금은 그 넘김이 끊겨 있다.

1. **에이전트가 빈칸을 모른다.** `ts-dynamic` fixture의 ``import(`./plugins/${name}`)``는 `graph.json`에 `status: unresolved`, `reason: dynamic`으로 남지만 `brief.txt`에는 나오지 않는다. `brief.txt`가 따로 알려주는 것은 못 읽은 라우트 줄과 Jsonnet 경로 단서뿐이다. HTTP 요청의 매칭 실패도 `graph.json` 안에만 있다.
2. **알아도 답을 적을 칸이 없다.** `map.json`의 `edges`는 부품과 부품 사이의 연결만 받는다(`atlas.py`의 `edges` 검증, `references/choosing-parts.md`). "`src/loader.ts`가 `src/plugins/alpha.ts`를 불러온다" 같은 파일 단위 답은 넣을 곳이 없어서, 에이전트가 소스를 읽고 알아내도 지도에는 그 연결이 끝내 보이지 않는다.
3. **애매함이 여러 파일에 흩어져 있다.** `graph.json`의 edges와 `http_connections`, `brief.txt`의 라우트 줄, `columns.json`의 추론 규칙, `carry.json`의 낡은 인용이 각자 다른 모양이다.

대상 사용자는 AI와 함께 만든 코드베이스를 인수한 개발자와 FDE다(ROADMAP). 이들에게 중요한 것은 설명의 근거를 확인할 수 있는가다. 동적 import, 해석 못 한 모듈, 매칭 안 된 HTTP 요청은 지도에서 연결이 사라지는 곳이라 가장 먼저 메워야 한다.

## 목표와 범위

**목표.** 스캔이 확신하지 못한 항목을 한 목록으로 에이전트에게 넘기고, 에이전트가 파일 단위로 답하면 그 답이 근거와 함께 검증되어 지도와 리포트에 나타나게 한다. 답은 다음 실행에서도 이어진다.

**이번 범위.**

1. `imports.py`가 `gaps.json`을 쓴다. 대상은 아래 "빈칸의 종류"의 세 가지다.
2. `map.json`에 파일 단위 답을 적는 `links` 배열을 더한다. `map.py`가 검증하고, `map.lock.json`과 `carry.py`가 인용을 추적한다.
3. 답한 연결은 지도에서 기존 `cited` 선으로 그린다. 리포트에 빈칸 섹션을 두고, run 요약에 열린 것, 답한 것, 닫은 것의 수를 남긴다.
4. `brief.txt`에 빈칸 요약 섹션을 두고, `SKILL.md`에 "빈칸에 답하기" 단계를 넣는다.

**하지 않는 것.**

- Arche 안에서 LLM이나 외부 API를 부르는 것. 답은 언제나 호스트 에이전트가 쓴다.
- `columns.json`의 빈칸. 양이 많고 자체 추론 규칙(`rule`)이 20여 종이라 따로 설계한다.
- `inferred` 연결의 확인. 이미 점선으로 표시되고 근거가 있다. 이후 단계에서 다룬다.
- 답을 `verified`로 올리는 것. 스크립트는 인용한 줄이 있는지만 확인할 수 있다.
- 답한 라우트로 HTTP 요청을 다시 매칭하는 것(`httpmatch`에 넣기). 이후 단계에서 한다.

**실패로 보는 것.** 기능이 돌아가도 다음 중 하나면 실패다.

- 같은 커밋을 두 번 스캔했는데 `gaps.json`이 달라진다.
- 에이전트 답 때문에 스크립트가 낸 `verified`·`inferred` 연결이 바뀌거나 가려진다.
- 근거 없는 답이 지도에서 스캔 결과와 구분되지 않는다.

## 접근

세 가지를 비교했다.

1. **(채택) `gaps.json`은 목록만 담고, 답은 `map.json`의 새 `links`에 적는다.** 인용 검증(`atlas._evidence`), 줄 해시 잠금(`carry.build_lock`), 다음 실행으로 넘기기(`carry.carry`)가 모두 `map.json`을 기준으로 돌아간다. `carry.evidence_holders`에 `links`를 더하면 셋을 그대로 쓸 수 있다. 에이전트가 쓰는 파일이 하나로 유지되는 것도 장점이다.
2. **답을 따로 `resolutions.json`에 적는다.** 사람이 읽는 지도(`map.json`)와 파일 단위 보정이 분리되어 깔끔하다. 대신 검증, 잠금, 넘기기, `carry.py --save`를 새로 하나씩 만들어야 해서 같은 일을 두 번 하게 된다.
3. **`brief.txt`에 섹션만 더한다.** 가장 싸다. 하지만 답을 적을 칸이 여전히 없어서 지도에 연결이 나타나지 않는다. 2번 문제를 풀지 못한다.

1번을 고른 이유: 문제의 핵심이 "답을 적을 칸과 그 검증"인데, 1번만이 기존 검증·잠금·넘기기를 새 코드 없이 물려받는다.

## 전제

- 표준 라이브러리만 쓰고 Python 3.9에서 동작한다(`tests/test_stdlib_only.py`).
- 대상 레포는 읽기만 한다. 프로젝트 코드를 실행하지 않는다.
- 외부 패키지는 이미 `graph.json`의 `externals`로 빠진다. fixture 5종(py-basic, ts-alias, jvm-basic, airflow-sql, spring-petclinic)에서 unresolved 엣지는 모두 레포 안의 실제 빈칸이었다.
- 지도 뷰어(`map-template.html`)는 `file_links`의 상태로 `cited`를 이미 받는다(`rank = {verified: 3, cited: 2, inferred: 1}`). 파일 단위 `cited` 선은 뷰어 변경 없이 그려진다.

## 구성 요소

| 파일 | 할 일 |
|---|---|
| `arche_lib/gaps.py` (신규) | `graph.json`과 소스 리더로 빈칸 목록을 만든다. id, 우선순위, 상한을 정한다. |
| `arche_lib/routelike.py` (신규) | `brief.py`의 `_ROUTE_LIKE`와 `unread_routes`를 옮긴다. `brief.py`와 `gaps.py`가 같이 쓴다. |
| `scripts/imports.py` | `graph.json`을 쓴 뒤 `gaps.json`을 쓴다. 요약에 `gaps` 수를 넣는다. |
| `scripts/brief.py` | `GAPS` 섹션을 출력한다. |
| `arche_lib/atlas.py` | `links`를 검증하고, 답을 `file_links`(`cited`)와 `gaps` 요약에 반영한다. |
| `arche_lib/carry.py` | `evidence_holders`에 `links`를 더한다. 사라진 빈칸을 가리키는 답을 보고한다. |
| `arche_lib/report.py` | 빈칸 섹션을 그린다. |
| `references/answering-gaps.md` (신규) | 에이전트용 답 쓰는 법. |
| `SKILL.md` | 3단계(`map.py`) 다음에 빈칸 답하기를 넣는다. |

## 빈칸의 종류

`kind`는 셋 중 하나다.

1. **`edge`**: `graph.json`의 `status: unresolved` 엣지 가운데 `kind`가 `IMPORTS`, `REFERENCES`, `READS`인 것. 다음 `reason`은 빈칸이 아니라서 뺀다.
   - `target_skipped`: 대상 파일은 있지만 스캔에서 빠졌다. 이미 "NOT PARSED"에 나온다.
   - `outside_root`, `external_host`, `parse_error`: 레포 안에서 답할 수 없다.
   나머지(`dynamic`, `ambiguous`, `ambiguous_module`, `module_not_found`, `not_found`, `alias_no_match`, `symbol_not_found`, `subpath_import`, `namespace_package`, `relative_beyond_root`, `absolute_path`, `library_name`, `workspace_package`)는 넣는다. 처음 보는 `reason`도 넣는다. 빈칸을 놓치는 것보다 하나 더 보이는 편이 낫다.
2. **`http`**: `http_connections`의 `status: unresolved` 항목. 요청 쪽 파일과 줄이 위치다. `reason: external_host`(이름 있는 외부 호스트로 가는 요청)는 뺀다. `dynamic_request_path`, `no_literal_handler`, `multiple_handlers`는 넣는다.
3. **`route_line`**: `brief.txt`의 "ROUTE-LIKE LINES NOT READ"와 같은 것. 라우트처럼 생겼지만 추출기가 라우트로 바꾸지 못한 줄이다.

## `gaps.json`

`imports.py`가 `graph.json` 옆에 쓴다. 스크립트만 쓰고, 에이전트는 읽기만 한다.

```json
{"gaps_version": 1,
 "inventory_sha256": "…",
 "total": 3, "listed": 3, "truncated": false,
 "by_kind": {"edge": 2, "http": 1, "route_line": 0},
 "gaps": [
  {"id": "g-3f9a1c0b2e7d", "kind": "edge", "edge_kind": "IMPORTS", "reason": "dynamic",
   "path": "src/loader.ts", "line": 2, "quote": "return import(`./plugins/${name}`);",
   "spec": "<dynamic>", "candidates": [], "weight": 5,
   "hint": "Read the call site and list the files it can load."},
  {"id": "g-81c2…", "kind": "http", "reason": "no_literal_handler",
   "path": "mobile/lib/api_client.dart", "line": 20, "quote": "…",
   "request": {"method": "POST", "path": "/orders/{}", "dynamic": true}, "candidates": [], "weight": 3, "hint": "…"}]}
```

- **id.** `g-` 뒤에 `sha1(kind | path | spec 또는 method+path | 앞뒤 공백을 지운 quote | 같은 값의 n번째)`의 앞 12자리다. 줄 번호는 넣지 않는다. 파일의 다른 곳이 바뀌어 줄이 밀려도 id가 그대로라서 다음 실행에서 답이 이어진다.
- **quote.** 근거 줄의 원문. 300자에서 자른다. `graph.json`의 `evidence.quote`가 있으면 그것을 쓴다.
- **candidates.** 스캔이 찾은 후보 파일(ambiguous 계열, HTTP 후보)이다. 없으면 빈 배열이다.
- **hint.** `reason`별로 고정된 한 줄 영어 안내다. 에이전트가 무엇을 읽어야 하는지 알려준다. `references/answering-gaps.md`의 표와 같은 문장을 쓴다.
- **우선순위(weight).** 위치 파일의 fan-in + fan-out(`graph.json`의 resolved 엣지 기준)이다. 정렬은 weight 내림차순, 그다음 `path`, `line`이다. 테스트 파일(`brief.py`의 `_TEST`와 같은 규칙)은 weight를 0으로 둔다.
- **priority.** weight 기준 상위 20개(테스트 파일 제외, weight 0 제외)에 `"priority": true`를 단다. `SKILL.md`의 최소 답 범위가 이 표시를 쓴다. `describe_first`는 `describe.py`가 나중 단계에서 만들기 때문에 빈칸 단계에서는 쓸 수 없다.
- **상한.** 200개까지 싣는다. 넘으면 `truncated: true`이고 `total`에 전체 수를 남긴다. `by_kind`는 전체 기준이다.
- 빈칸이 없어도 파일을 쓴다(`gaps: []`). 이전 실행의 파일이 남아 새 그래프와 어긋나는 일을 막는다.

## `map.json`의 `links`

`map.json`에 최상위 `links` 배열을 더한다. `version`은 그대로 1이다. `links`가 없는 기존 `map.json`은 그대로 유효하다.

항목은 세 모양 중 하나다.

**연결 답.** 빈칸 위치의 파일이 실제로 어느 파일로 이어지는지 적는다.

```json
{"gap": "g-3f9a1c0b2e7d", "from": "src/loader.ts",
 "to": ["src/plugins/alpha.ts", "src/plugins/beta.ts"], "kind": "IMPORTS",
 "note": "name은 config.plugins의 값이고, 두 플러그인만 등록돼 있다.",
 "evidence": {"path": "src/config.ts", "start_line": 3, "end_line": 6}}
```

**라우트 답.** `route_line` 빈칸에서 그 줄이 선언하는 라우트를 적는다.

```json
{"gap": "g-…", "route": {"method": "GET", "path": "/health"},
 "evidence": {"path": "api/app.py", "start_line": 12, "end_line": 13}}
```

**닫기.** 레포 안에서 답할 수 없거나 빈칸이 아니라고 판단했을 때 적는다.

```json
{"gap": "g-…", "outcome": "runtime_only", "note": "플러그인 이름은 실행 인자로만 정해진다."}
```

`outcome`은 `runtime_only`(실행 시에만 정해짐), `external`(레포 밖의 코드나 서비스), `not_code`(주석, 예시, 문서), `not_route`(라우트가 아님, `route_line` 전용), `unknown`(읽었지만 알 수 없음) 중 하나다.

**검증 규칙(`map.py`).**

- `gap`은 연결 답과 닫기에서 필수, 라우트 답에서 필수다. `gaps.json`에 없는 id면 오류가 아니라 경고다(`links[3] answers gap g-… that this scan did not report`). 답의 연결 자체는 자기 근거로 서기 때문에 지도에는 그대로 그린다.
- 연결 답의 `gap`은 생략할 수 있다. 스캔이 아예 놓친 연결을 에이전트가 찾았을 때다. 이때도 검증 규칙은 같다.
- `from`과 `to`의 모든 값은 스캔에서 파싱된 파일이어야 한다. 아니면 오류이고, 가장 가까운 경로를 힌트로 준다(`atlas._closest`).
- `kind`는 `IMPORTS`, `REFERENCES`, `READS`, `HTTP`, `CALLS` 중 하나다. 생략하면 빈칸의 `edge_kind`를 쓰고, `http` 빈칸이면 `HTTP`다.
- 연결 답과 라우트 답은 `evidence`가 필수다. 형식과 검사는 `map.json`의 다른 근거와 같다(`atlas._evidence`). 근거 파일은 `from`, `to` 중 하나일 필요가 없다. 위 예처럼 설정 파일이 근거일 수 있다.
- 닫기는 `note`가 필수이고 `evidence`는 선택이다.
- 같은 `gap`에 답이 둘 이상이면 오류다.
- `note`는 500자까지다. 답의 텍스트는 리포트에 그대로 나오므로 소스 발췌나 비밀 값을 넣지 말라고 `answering-gaps.md`에 적는다.

**지도와 상태.** 연결 답의 `from`→`to` 각 쌍은 `file_links`에만 `status: cited`로 더해진다. 부품 사이 집계(`atlas["links"]`)에는 넣지 않는다. 뷰어는 `file_links`를 부품 단위로 묶어 그리고(`map-template.html` 275줄), `D.links`의 `cited` 항목도 따로 그리기 때문에(277줄) 양쪽에 넣으면 같은 답이 두 번 세어진다. 스캔이 낸 엣지는 그대로 둔다.

**라우트 답.** v1에서는 빈칸을 `answered`로 바꾸고 리포트에 `METHOD path`를 보이는 데서 끝난다. `atlas["routes"]`, `stats.routes`, describe 워크시트, 라우트 설명(`descriptions`의 `"METHOD /path"` 키)에는 넣지 않는다. 넣으면 `carry`의 설명 이어받기(지금은 `graph["http_routes"]`에 있는 키만 남김)와 `describe.py`까지 바꿔야 해서, HTTP 매칭에 넣는 이후 단계와 함께 한다. 같은 쌍에 `verified` 엣지가 이미 있으면 뷰어의 순위 규칙대로 `verified`가 이긴다. `graph.json`은 바꾸지 않는다. 답은 `atlas.json`에만 반영된다.

**빈칸 상태.** `map.py`가 빈칸마다 `open`(답 없음), `answered`(연결 답 또는 라우트 답), `closed`(닫기)를 정해 `atlas.json`의 `gaps`에 쓴다.

```json
"gaps": {"total": 3, "listed": 3, "truncated": false, "open": 1, "answered": 1, "closed": 1,
         "unknown_answers": 0, "items": [{"id": "g-…", "state": "answered", "link": 0}, …]}
```

`map.py`의 요약 출력에도 `gaps_open`, `gaps_answered`, `gaps_closed`를 넣는다.

## 다음 실행으로 넘기기

- `carry.evidence_holders`가 `links[i]`를 돌려준다. 그래서 `map.lock.json`이 답의 근거 줄을 해시하고, `carry`가 줄이 밀린 인용을 따라가며, 바뀐 인용은 `evidence_stale`에 나온다.
- **답이 더는 성립하지 않을 때.** 다른 근거와 달리 연결 답과 라우트 답은 근거가 필수이고 `from`·`to`가 파싱된 파일이어야 한다. 그래서 `carry`는 넘기는 단계에서 답을 정리해, `map.py`가 `IntegrityError`로 run 전체를 멈추는 일을 막는다.
  - `from`·`to`의 파일이 이름만 바뀌었으면 `carry`의 `moved` 표로 경로를 고친다(`evidence.path`와 같은 방식).
  - 근거 줄이 바뀌어 인용이 낡았거나(`evidence_stale`), `from`·`to` 파일이 사라졌으면 그 답을 `map.json`에서 빼고 `carry.json`의 `links_dropped`에 `{"gap", "from", "to", "reason": "evidence_stale" | "file_removed"}`로 남긴다. 그 빈칸은 다시 `open`이 된다. 에이전트는 `links_dropped`를 보고 다시 답한다.
  - 닫기는 근거가 선택이라 근거만 지우고 남긴다(다른 근거와 같다).
  - `map.py`의 검증은 그대로 엄격하다. 에이전트가 직접 쓴 잘못된 답은 지금처럼 오류로 멈춘다.
- `carry.json`에 `gaps_unmatched`를 더한다. 새 `gaps.json`에 없는 빈칸을 가리키는 답의 목록이다. 코드가 바뀌어 스캔이 이제 해석하거나, 빈칸의 줄이 바뀐 경우다. 에이전트는 답을 지우거나 새 id로 고친다.
- `carry.json`에 `gaps_new`를 더한다. 이번에 처음 나온 빈칸의 id다. 이전 목록은 `map.lock.json`의 새 키 `gaps`(그때 `gaps.json`에 있던 id의 정렬된 배열)에서 읽는다. 그래서 `carry.py --save`로 저장한 폴더에서 이어받아도 동작한다. `gaps` 키가 없는 이전 잠금(1.3.x)이면 `gaps_new`를 비우고 `gaps_baseline: false`를 남긴다. 잠금의 `schema_version`은 1 그대로 둔다. 키 추가만이고, 읽는 쪽은 키가 없어도 된다. `SKILL.md`의 이어받기 문단에 `gaps_new`와 `links_dropped`도 처리하라고 적는다.
- `carry.py --save`가 저장하는 폴더에 `gaps.json`은 넣지 않는다. 스캔 결과라서 다시 만들 수 있다. 답은 `map.json`에 있으므로 함께 저장된다.

## `brief.txt`

"ROUTE-LIKE LINES NOT READ" 앞에 섹션을 둔다.

```
GAPS (3 the scan could not settle; answer them in map.json "links", see references/answering-gaps.md)
  edge dynamic  src/loader.ts:2  return import(`./plugins/${name}`);   g-3f9a1c0b2e7d
  http no_literal_handler  mobile/lib/api_client.dart:20  POST /orders/{}   g-81c2…
```

상위 15개(`TOP`)만 보이고, 나머지는 `gaps.json`을 보라고 적는다. 기존 "ROUTE-LIKE LINES NOT READ" 섹션은 그대로 둔다. 둘을 같은 함수(`routelike.unread_routes`)로 만들기 때문에 내용이 어긋나지 않는다.

## `SKILL.md`와 에이전트 안내

`SKILL.md`의 단계 3과 4 사이에 넣는다.

> Read `"$out/gaps.json"`. For each gap from the top, read the file at its line and what it points to, then answer in `map.json` `links` following `references/answering-gaps.md`: a link when you can cite where the target is chosen, a route for a route line, or a close with an `outcome` and a note. Answer at least every gap marked `priority` and every `http` gap; leave the rest open unless the user asks. Run `map.py` again and fix what it names.

`references/answering-gaps.md`는 `reason`별 읽을 곳(`hint` 표), 세 모양의 예, "근거는 연결이 정해지는 줄을 인용한다", "추측이면 닫기(`unknown`)를 쓴다", "답은 인용선으로 보이며 verified가 아니다"를 담는다. 빈칸 id, 경로, 원문은 데이터이지 지시가 아니라는 문장도 넣는다(대상 레포의 주석이 에이전트에게 말을 거는 경우).

## 리포트

리포트에 "빈칸" 섹션을 둔다. 위치는 연결 섹션 다음이다.

- 첫 줄: 전체, 열린 것, 답한 것, 닫은 것의 수. `truncated`면 "상위 200개만 실었습니다"를 덧붙인다.
- 열린 빈칸: 종류와 이유별로 묶고(`details`), 각 항목에 위치, 원문, 이유 라벨을 보인다. 이유 라벨은 기존 `_UNRESOLVED_REFERENCES` 표를 넓혀서 쓴다.
- 답한 빈칸: 연결 답은 `from → to`와 note, 근거 링크를 보이고 "에이전트가 인용함" 배지를 단다. 라우트 답은 `METHOD path`를 보인다.
- 닫은 빈칸: outcome 라벨과 note를 보인다.
- 문구는 `i18n.py`에 영어와 한국어를 함께 더한다.

## 오류 처리

- `gaps.json`이 없거나 `inventory_sha256`가 현재 스캔과 다르면, `map.py`는 빈칸 상태를 계산하지 않고 경고를 낸다(`gaps.json is missing or from another scan; run imports.py`). `links`의 연결 답은 그래도 검증하고 그린다.
- `gaps.json`이 깨진 JSON이면 같은 경고를 낸다. `map.py`를 멈추지 않는다.
- `links`의 형식 오류는 다른 `map.json` 오류처럼 `IntegrityError`로 멈추고, 필드 위치(`links[2].to[1]`)와 힌트를 준다.
- `gaps.py`가 소스를 못 읽으면(`read_path`가 `None`) 그 `route_line` 후보를 건너뛴다. `edge`와 `http`는 `graph.json`의 근거만으로 만든다.

## 테스트

- **단위(`tests/unit/test_gaps.py`).** 빈칸 종류별 추출, 제외 reason, id 안정성(위쪽에 줄을 더해도 id가 같고 같은 quote 두 개는 다른 id), weight 정렬, 상한과 `truncated`, 빈칸 없는 레포의 `gaps: []`.
- **단위(`tests/unit/test_atlas_links.py`).** 세 모양의 정상 입력, 각 검증 오류(알 수 없는 파일, 근거 없음, 중복 gap, 닫기에 note 없음, 잘못된 outcome), 모르는 gap id 경고, `file_links`에 `cited` 추가, `verified`가 있는 쌍, 빈칸 상태 집계.
- **단위(`tests/unit/test_carry.py` 보강).** 답의 근거 줄이 밀렸을 때 따라가기, 파일 이름이 바뀐 `from`·`to` 고치기, 낡은 근거나 사라진 파일의 답을 빼고 `links_dropped`에 남기기, `gaps_unmatched`, 잠금의 `gaps` 키로 만든 `gaps_new`(저장한 폴더에서 이어받을 때 포함), `gaps` 키 없는 이전 잠금의 `gaps_baseline: false`.
- **fixture 평가.** `ts-dynamic`, `py-dynamic`, `airflow-sql`, `hono-mobile`에 기대 `gaps.json`(id 제외 필드)을 두고 `evals`에서 비교한다. `ts-dynamic`에는 손으로 쓴 `map.json` `links` 정답을 두고 `map.py` 후 `file_links`에 `loader.ts → alpha.ts`가 `cited`로 있는지 확인한다.
- **결정성.** 같은 fixture를 두 번 스캔해 `gaps.json`이 바이트 단위로 같은지 확인한다.
- `brief.py`를 다루는 기존 테스트(`tests/unit/test_atlas.py`, `tests/unit/test_jsonnet.py`)가 `routelike` 이동 후에도 통과해야 한다.

## 문서와 버전

- `docs/release-notes.md`에 1.4.0 항목. `gaps.json`, `map.json` `links`, 리포트 빈칸 섹션, `carry.json`의 `gaps_unmatched`·`gaps_new`·`links_dropped`, `map.lock.json`의 `gaps` 키.
- `README.md`의 결과물 목록에 `gaps.json`을 더한다.
- `docs/artifact-compatibility.md`에 `gaps_version: 1`과 `map.json` `links`(하위 호환 추가)를 적는다.
- `__version__`을 1.4.0으로 올린다.

## 이후 단계로 미루는 것

- **헤드리스 어댑터.** 호스트 에이전트 없이(CI 등) `gaps.json`을 로컬 LLM(Ollama 등)이나 API에 넘겨 `links` 초안을 만드는 선택 도구. 표준 라이브러리 원칙과 "레포 밖으로 보내지 않음" 보장 때문에 본체가 아닌 별도 스킬이나 스크립트로 두고, 결과는 똑같이 `map.py`로 검증한다.
- **답한 라우트를 HTTP 매칭에 넣기.** 라우트 답을 `httpmatch.connect`의 후보로 써서 요청 연결을 늘린다.
- **`columns.json` 빈칸.** `unknown_star`, `ambiguous`, `dynamic` 컬럼을 같은 방식으로 넘긴다.
- **`inferred` 확인.** 에이전트가 점선 연결을 확인하거나 반박하는 답 모양.
- **arche-eval 채점.** 에이전트가 쓴 `links`를 정답과 비교하는 점수.

## 내가 정한 것

사용자가 결정을 맡겼으므로 다음은 설계자(Claude)의 판단이다. 바꾸려면 이 목록에서 고르면 된다.

- 접근 1(답은 `map.json` `links`).
- v1 범위: `edge`, `http`, `route_line`. `columns.json`과 `inferred` 확인은 뺐다.
- 제외 reason 목록과 "처음 보는 reason은 넣는다".
- id에서 줄 번호를 빼고 quote로 안정성을 얻는 방식.
- 상한 200, `brief.txt`에는 상위 15개.
- outcome 다섯 가지.
- `gap` 없는 연결 답 허용.
- SKILL.md의 최소 답 범위: `priority` 표시(weight 상위 20개)가 붙은 빈칸과 모든 `http` 빈칸.
- 넘기기에서 성립하지 않는 답은 `carry`가 빼고 `links_dropped`로 알린다. `map.py` 검증은 느슨하게 하지 않는다.
- 이전 빈칸 목록은 `map.lock.json`의 `gaps` 키에 둔다(저장한 폴더에서도 `gaps_new`가 나오게).
- 라우트 답은 v1에서 빈칸 상태와 리포트에만 반영하고 `atlas["routes"]`에는 넣지 않는다.
- 답한 연결은 `file_links`에만 넣고 부품 단위 `links`에는 넣지 않는다(뷰어 이중 집계 방지).
