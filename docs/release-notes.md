# Arche 릴리스 노트

## 1.10.1

- 핫스팟: 복잡도와 결합도, 또는 잦은 변경이 겹치는 코드 파일을 10곳까지 골라 리포트의 "핫스팟" 섹션, 지도의 "핫스팟" 탭과 카드 표시, PR 댓글에 보여 줍니다. 복잡도는 분기 수(Python은 구문 트리의 if·for·while·except·and/or·조건식·컴프리헨션 조건·match, TypeScript·JavaScript·Dart·Go·Java·Kotlin은 주석과 문자열을 가린 코드의 if·for·while·case·catch·when·&&·||), 결합도는 이 파일을 import하는 파일과 이 파일이 import하는 파일 수, 변경은 최근 커밋 500개 중 이 파일을 바꾼 수입니다. 점수는 복잡도 순위에 나머지 순위의 평균을 곱해, 단순한 파일은 자주 바뀌어도 위로 오지 않습니다. 테스트·픽스처·생성된 경로는 빼고 분기 10개 미만은 순위에 넣지 않으며, 내용이 같은 복사본은 한 항목으로 묶습니다. 항목마다 가장 복잡한 함수, 확인된 import 순환, 이 파일을 import하는 곳이 붙고, 에이전트에 붙여 넣을 "수정 작업"(동작은 그대로, 무엇을 지킬지, 어떻게 확인할지)을 복사할 수 있습니다. PR 댓글은 이 변경이 고친 핫스팟과, base에서도 핫스팟이던 파일의 분기 수 변화를 보입니다. `audit.json`에 `hotspots`가 더해집니다.
- 공유 카드: 지도의 "내보내기"에 "공유 카드 (1200×630)"가 생겼습니다. 지금 화면(테마, 들어간 부품, 경로 포함)을 링크 미리보기·LinkedIn·README에 맞는 1200×630 PNG로 저장하고, 옆에 프로젝트 이름, 요약, 스캔이 센 수(부품, 읽은 파일, 추적한 컬럼이나 엔드포인트, 스캔이 확인한 연결), 커밋과 arche 버전, 선 범례를 붙입니다. 가로로 긴 지도는 제목 아래 전체 폭에, 세로로 긴 지도는 제목 옆에 놓입니다. SVG·PNG 내보내기처럼 배치에서 다시 그리며 편집기 링크의 절대 경로는 읽지 않습니다.
- 지도 갤러리: 실제 공개 저장소 네 곳(fivetran/dbt_stripe, dbt-labs/jaffle_shop_duckdb, fastapi/full-stack-fastapi-template, pallets/click)을 arche 스킬로 그린 지도·리포트·공유 카드를 `docs/examples/gallery`에 두고 Pages의 `/arche/gallery/`로 냅니다. 커밋을 고정하고 각 저장소의 라이선스 파일을 함께 둡니다. 에이전트가 쓴 `map.json`과 설명을 옆에 남겨 `tools/gallery.py`가 에이전트 없이 다시 만들고, `--cards`는 Node와 Playwright로 지도의 공유 카드를 그대로 저장합니다.
- 감사에서 찾은 문제를 고쳤습니다.
  - 지도 주소: 잘리거나 손으로 고친 주소(`#map/%E0%A4`, `#flows/-1/0`)로 열면 빈 화면이 되던 문제. 이제 풀 수 없는 부분은 적힌 그대로 읽고, 범위를 벗어난 흐름·단계 번호는 첫 번째로 엽니다.
  - 지도 단축키: `+`, `-`, `0`이 Ctrl·Cmd와 함께 눌려도 지도가 가로채 브라우저 확대·축소가 막히던 문제.
  - 휴대폰 지도: 한 줄에 카드가 많아 화면보다 넓으면 왼쪽 끝이 아니라 가운데에서 열립니다. 화면을 돌려 배치가 바뀌면 다시 맞춥니다.
  - 지도의 "변경" 탭: 한국어 화면에서도 `modified`·`deleted`로 나오던 상태를 수정·삭제·추가·이름 변경으로 보입니다. 부품 패널의 핫스팟 목록은 순위를 경로 앞에 둡니다.
  - PR 댓글 변경 지도: 파일을 지우기만 한 변경에서 Mermaid 문법 오류(`class  changed`)가 나 그림 대신 오류가 보이던 문제. 폴더로 만든 부품 `.`과 `other folders`는 지도와 같이 "루트 파일"·"기타 폴더"로 나옵니다.
  - 핫스팟 변경 횟수: 한글처럼 ASCII가 아닌 글자가 든 경로는 Git이 따옴표로 감싸 내보내 변경 횟수가 0으로 세어졌습니다. 이제 이름을 NUL로 구분해 읽습니다. 얕은 클론(`--depth N`)에서는 이력이 끊긴 커밋을 세지 않고(Git이 모든 파일을 추가한 것으로 보여 줍니다), `--depth 1`이면 변경 횟수를 쓰지 않습니다.
  - 핫스팟 분기 세기: `{`·`;`·`=` 없이 함수 호출이 길게 이어지는 파일(데이터 표)에서 함수 머리 찾기가 길이의 제곱으로 느려지던 문제(160KB에 7초, 1MB면 수 분). 이제 1MB에 0.5초입니다.
  - 핫스팟 제외 경로: 생성된 파일(`*.gen.ts`, `*_pb2.py`, `*.pb.go`, `*.g.dart`, `*.freezed.dart`, `*.min.js`, `*_generated.*`, `__generated__/`)은 순위에 넣지 않습니다. 생성기가 쓰는 파일에 "복잡도를 줄이라"는 작업은 맞지 않습니다.
- 갤러리 지도와 공유 카드를 이 버전으로 다시 만들어 핫스팟 탭이 들어갑니다.

## 1.10.0

- 에이전트 없이 여는 첫 지도: `map.json` 없이 폴더로 그린 지도의 묶음 카드에 "이름 미확정" 대신 스캔이 센 내용(언어별 파일 수, 테스트, 엔드포인트, 쓰는 테이블, 밖에서 읽는 테이블)이 붙고, 그 수로 종류(데이터·서비스·테스트·설정·스크립트·라이브러리)를 정합니다. 모든 선에 `import 3`, `읽음 stage.orders`처럼 무엇이 몇 개인지 라벨이 붙고, 범례가 화살표 방향을 밝힙니다. 선이 많은 지도에서는 고른 카드의 선만 라벨을 보입니다.
- 지도 위 컬럼 경로: 검색에서 컬럼을 고르거나 리포트 컬럼 lineage의 "지도에서 경로 보기"를 누르면(`map.html#col/<컬럼>/down|up`), 그 값이 흐르는 묶음과 파일만 밝아지고 확인된 단계는 실선, 추론된 단계는 점선으로 그립니다. 옆 패널에 단계마다 SQL 식과 `파일:줄`, 키로 쓰는 테이블, 스캔 밖 테이블이 나옵니다. 하류("어디로 가나")와 상류("어디서 오나")를 오갈 수 있고, PR 비교 결과가 있으면 지도가 바뀐 컬럼의 경로로 열립니다. 경로 계산은 PR 댓글의 `column_impact`와 같으며 Node로 두 구현을 맞춰 보는 테스트가 CI에서 돕니다. 컬럼 그래프는 `map.html`에 들어가고(연결선 20,000개까지), 넘으면 지도가 그렇다고 알립니다.
- 내보내기: 지도 오른쪽 아래 "내보내기"에서 지금 화면(테마, 선택, 컬럼 경로 포함)을 SVG나 PNG(최대 2배)로 저장하거나 PNG로 복사합니다. 화면을 찍는 대신 배치에서 다시 그려 PR과 README에서도 선명하고, 아래에 프로젝트·커밋·arche 버전과 범례가 붙습니다. 편집기 링크의 절대 경로는 들어가지 않습니다. PNG를 위해 지도(`map.html`)의 CSP에만 `img-src blob:`이 더해졌고 리포트는 그대로입니다.
- PR 댓글 경로 그림: 컬럼 영향 아래에 Mermaid 그림(접힌 `<details>`)이 붙습니다. 테이블마다 상자, 확인된 단계는 실선, 추론된 단계는 점선, 키로 쓰는 곳은 라벨과 함께 그 테이블로 이어지며, 이름은 15개까지입니다. 이름은 글자·숫자와 몇 가지 기호 말고는 모두 숫자 엔티티로 바뀌어, 컬럼 이름으로 라벨을 끝내거나 지시문을 넣거나 코드 블록을 닫을 수 없습니다. Action 입력 `diagram`(기본 `true`)과 `pr_comment.py --no-diagram`으로 끕니다.
- 지도 디자인: 카드마다 종류(데이터·서비스·테스트·설정·스크립트·라이브러리)별 아이콘과 색이 붙습니다. 선 라벨은 카드를 피해 자리를 찾고 바탕을 깔아 선과 겹쳐도 읽히며, 여러 칸을 건너는 선은 카드 뒤로 지나지 않고 돌아갑니다. 처음 열 때와 "맞춤"은 지도를 화면 가운데에 놓고, 폭 600px 아래(휴대폰)에서는 위에서 아래로 배치합니다. 어느 묶음에도 들지 않은 파일은 맨 위에 흩어지지 않고 "부품에 속하지 않은 파일" 카드 하나에 모이고, 저장소 맨 위 파일과 나머지 폴더 묶음은 "루트 파일"·"기타 폴더"로 이름이 붙습니다. 맨 위 폴더가 많아도 루트 파일이 지도에서 빠지지 않습니다. 옆 패널 첫머리에 스캔이 읽은 파일 수가 나옵니다. 내보내기도 아이콘과 라벨 바탕을 그립니다.
- 부품·파일 경로: 카드(부품, 폴더, 파일)를 고르고 "영향 받는 곳"이나 "기대는 곳"을 누르면 스캔의 파일 연결(import, 파일 참조, 테이블 읽기)을 따라 닿는 파일과 그 사이 선만 밝아집니다(`map.html#reach/<카드>/impact|deps`). 옆 패널에 가까운 순서로 파일, 단계 수, 검증됨·추론됨, 거쳐 온 파일과 부품별 수가 나옵니다. 따라가는 규칙은 PR 댓글의 의존 후보(`changes._dependents`)와 같고, Node로 두 구현을 맞춰 보는 테스트가 CI에서 돕니다.
- PR 변경 지도: PR 비교 결과가 있으면 바뀐 파일을 담은 카드에 "변경됨" 표시가 붙고, 위 패널의 "이 변경이 영향 주는 곳" 버튼이 바뀐 파일 모두에서 시작하는 경로를 엽니다. 바뀐 컬럼이 없으면 지도가 이 경로로 열립니다. PR 댓글에는 접힌 "변경 지도" Mermaid 그림이 붙어, 바뀐 파일이나 의존 후보를 담은 맨 위 부품(12개까지)과 그 사이 연결(확인된 것은 실선, 추론된 것은 점선)을 보여 줍니다. 부품이 둘 이상일 때만 그리며 `diagram: false`와 `--no-diagram`으로 끕니다.
- Claude 디렉터리 플러그인(`directory/arche`)은 1.9.1로 게시되어 그대로입니다. 디렉터리 버전을 올리면 새 버전 제출이 되어 심사를 다시 받으므로, `tools/sync-plugin.py`가 더는 그 버전을 스킬 버전에 맞추지 않습니다. 올릴 때는 `plugin.json`을 직접 고치고 잠금 해시를 다시 만듭니다. 디렉터리 스킬은 설치된 `arche` 명령을 부르므로 `meerkatia-arche` 1.10.0의 새 기능을 그대로 씁니다.

## 1.9.1

- 명령줄 패키지: PyPI의 `meerkatia-arche`가 `arche` 명령을 설치합니다. `arche run REPO --out OUT --lang ko`가 스킬의 `arche.py`이고, 나머지 스크립트도 같은 이름의 하위 명령입니다(`data_profile.py`는 `arche data-profile`). 스킬과 같은 스크립트를 그대로 담아 결과가 같습니다.
- Claude 플러그인 디렉터리용 플러그인 `directory/arche`: Verified가 아닌 조직의 플러그인은 Markdown만 받으므로, 스크립트 대신 `arche` 명령을 쓰는 스킬을 `tools/sync-plugin.py`가 `skills/arche`에서 만듭니다. 마켓플레이스로 설치하는 `plugins/arche`는 지금처럼 스크립트를 담습니다.

## 1.9.0

- fons 맥락을 더 짧게: 머리말을 줄이고, 테이블 이름과 SQL을 되풀이할 뿐인 주석(`-- orders daily for the stg layer.`)은 `note:`에서 뺍니다. 작은 저장소에서 맥락이 직접 읽기보다 길어지던 문제(회사 테스트 6개 모델 +26%)를 줄입니다.
- 모델이 많은 저장소: 맥락에서 테이블 이름 목록을 빼고 한 줄("정의는 definitions로 찾으라")만 남깁니다. 맥락은 세션의 모든 요청에 실려 가므로, 200개 모델에서 약 3,900자가 170자가 됩니다. `fons_context.py --max-chars N`으로 기준(기본 4,000자)을 바꿀 수 있고, 0이면 늘 한 줄입니다.

## 1.8.0

- 모델이 많은 저장소의 fons 맥락: 정의를 앞에서부터 4,000자까지 넣고 나머지를 "134 more tables left out"으로 버리던 방식을 바꿨습니다. 다 들어가면 그대로 넣고, 넘치면 맥락에는 테이블 이름 목록과 "definitions 도구로 찾아 쓰라"는 안내만 넣습니다. 테이블마다의 정의는 `fons-context.json`의 `blocks`에 따로 남고, fons(0.4 이상)가 질문의 단어나 테이블 이름으로 필요한 것만 꺼내 줍니다. 모델 200개 저장소(회사 정의가 필요한 질문 7개 × 2회)에서 이전 맥락은 7/14, 새 방식은 14/14였습니다.
- `HAVING`·`QUALIFY` 조건과 CTE 안의 조건: 원천 컬럼을 읽지 않는 조건(`HAVING count(*) >= 3`, `WHERE mature = 1`)도 keeps에 넣습니다. 전에는 lineage 간선이 없어 빠졌고, "재구매 고객"을 1회 이상 구매로 세는 오답이 났습니다.
- SQL 주석: 문장 앞과 안의 `--`, `/* */` 주석을 `note:` 줄로 붙입니다. "Repeat buyer: 배송 완료 주문 3건 이상"처럼 정의를 주석으로만 적어 둔 경우가 많습니다.
- Python 안의 SQL: 모듈 수준 문자열 상수로 쓴 쿼리(`FUNNEL_SQL = f"WITH a AS ({ACTIVITY}) ..."`)를 코드를 실행하지 않고 Python이 import 때 만드는 그대로 접어서 읽습니다. 다른 문자열 상수만 쓰는 f-string과 `+`를 접고, 함수 호출·형식 지정이 들어간 상수는 건너뜁니다. 각 쿼리는 `파일#상수` 가상 SQL(`create view 상수 as ...`)로 컬럼 lineage와 fons 맥락에 들어가고, 읽는 테이블은 그 Python 파일의 외부 테이블(`sql_constant`)로 graph.json에 남습니다. 노드는 Python 파일 그대로입니다.
- fons 맥락의 CTE 정의: 최종 SELECT가 CTE 컬럼을 쓰면(`sum(mature) AS m_signed_up`) 그 정의(`u.c <= date('now', '-7 days') AS mature`)와, 정의가 다시 쓰는 CTE 컬럼까지 `where` 줄에 붙입니다. 원천 컬럼과 이어지지 않는 최종 컬럼(`count(*) AS signed_up`)도 columns에 넣습니다.
- fons 맥락 파일의 긴 규칙: 필터·조인 조건 원문(`expression`)을 200자에서 자르지 않고 1,500자까지 남깁니다. 테스트 계정 제외처럼 긴 회사 규칙이 잘려서 에이전트가 반쪽 규칙으로 쿼리를 쓰던 문제입니다. 여러 테이블이 같은 긴 조건을 쓰면 맨 위 "Rules several tables keep"에 `R1: …`로 한 번만 쓰고 블록에서는 `rule R1`로 부릅니다. 같은 테이블 안에서 더 긴 조건에 들어 있는 조건(서브쿼리의 `WHERE`)은 뺍니다. picca 실데이터 벤치마크에서 맥락이 2,343자로 줄고 잘려 나가던 `funnel` 블록이 들어가, fons+arche 정답률이 0/24에서 21/24가 됐습니다.

## 1.7.0

- fons 맥락 파일: `arche.py REPO --fons`(또는 `--fons-catalog FILE`) 실행이 `fons-context.json`도 만듭니다(`fons_context.py --out OUT`로 따로 만들 수도 있습니다). 코드가 fons 소스의 테이블로 만드는 테이블마다 읽는 테이블, 조인 조건, 남기는 행(`WHERE`), 컬럼 계산식을 파일과 줄 번호와 함께 4,000자 안으로 정리합니다. `fons mcp --context fons-context.json`(fons 0.3 이상)으로 넘기면 fons로 질문하는 에이전트가 처음부터 회사의 정의대로 쿼리를 씁니다. 테이블 이름과 SQL만 담고 데이터 행은 담지 않습니다.
- 컬럼 lineage: `columns.json`의 filter·join_key 연결선에 조건 원문(`expression`)이 붙습니다. [Libra](https://github.com/Meerkatia/de-arsenal/tree/main/packages/libra)(de-arsenal 1.4 이상)는 두 커밋의 이 값을 비교해, 같은 컬럼을 읽지만 내용이 바뀐 조건을 변경 원인 후보로 짚습니다.

## 1.6.0

- fons 소스 연결: [fons](https://github.com/Meerkatia/fons)에 등록한 데이터 소스와 코드의 SQL 테이블을 맞춥니다. `arche.py REPO --fons`(또는 `fons_link.py --out OUT`)가 `fons catalog --json`을 실행해 소스마다 가진 테이블 이름을 읽고, 저장해 둔 결과는 `--fons-catalog FILE`(`--catalog FILE`)로 줍니다. `fons.json`에 테이블마다 소스, 검증됨·추론됨, 바로 볼 수 있는 `fons peek` 명령이 남고, 리포트의 Tables 섹션에 "fons 소스" 블록이 생깁니다. 데이터 행은 읽지 않으며 fons 0.2 이상이 필요합니다.
- 릴리스: GitHub 웹에서 만든 릴리스(태그와 릴리스가 함께 생김)에도 `release.yml`이 압축본을 올립니다. 압축본이 이미 있는 릴리스는 그대로 거절합니다.
- 리포트 띄어쓰기: 핵심 파일 카드 제목(진입점 후보, 가장 많이 의존되는 파일, 가장 큰 파일)의 단어가 붙어 보이던 문제를 고쳤습니다. 고정폭 제목에 쓰는 좁은 단어 간격(`word-spacing: -.22em`)이 일반 글꼴인 카드 제목에도 걸려 공백이 사라졌습니다. 공개 예제 리포트와 README의 CLI 스크린샷도 다시 만들었습니다.
- 리포트 표기: `report.html`도 PR 댓글처럼 실행 때 정해지는 이름 부분(`{}`)을 `{{…}}`로 보이고(`{{…}}.ledger`, dbt 모델 `{{…}}_marts.orders`), 그런 이름이 있는 컬럼 lineage·컬럼 영향 영역에 뜻을 한 줄로 밝힙니다. `graph.json`·`columns.json`·`changes.json`의 id는 그대로 `{}`입니다. 파일 경로는 바꾸지 않습니다.

## 1.5.0

- PR 댓글 GitHub Action(`Meerkatia/arche@v1`): `pull_request`에서 base와 head 두 커밋을 비교해 PR 댓글 하나를 달고 push마다 고칩니다. 댓글은 SQL 컬럼 영향(바뀐 컬럼, 하류 컬럼·테이블·파일)을 먼저, 바뀐 파일과 의존 후보를 그다음에 보여 주고, 하류 컬럼마다 검증됨·추론됨·해석 못 함을 밝힙니다. 이름은 모두 인라인 코드로 감싸고 댓글은 60,000자를 넘지 않습니다. 실행 때 정해지는 이름 부분(산출물의 `{}`)은 `{{…}}`로 보이고 뜻을 한 줄로 밝힙니다. 키로 쓰는 테이블(`used_by`)에는 필터·조인·그룹·정렬 중 어떤 키인지 붙습니다. 같은 내용이 Job Summary에도 남고, 전체 리포트와 지도는 `arche-report` artifact로 올라갑니다.
- 입력은 `lang`(`en`|`ko`), `columns`(`false`면 컬럼 lineage 끔), `upload-report` 셋입니다. `actions/checkout`에 `fetch-depth: 0`이 필요합니다.
- 분석이 실패해도 PR을 막지 않고 경고와 Job Summary 한 줄만 남기며, PR 댓글은 "이번 커밋은 분석하지 못했습니다" 안내로 바뀝니다. 포크 PR은 토큰이 읽기 전용이라 Job Summary에만 결과가 남습니다.
- `release.yml`이 정식 릴리스(`v1.X.Y`)에서 `v1` 이동 태그를 옮깁니다. 이 레포의 PR에도 같은 Action을 돌립니다(`.github/workflows/arche-pr.yml`).
- `python:yaml_name` 근거: 폴더 없이 쓴 YAML 파일 이름이 다른 폴더의 같은 이름 파일로 이어지려면 그 이름이 경로로 읽혀야 합니다. 폴더에 붙거나(`REPO_ROOT / "action.yml"`, `os.path.join(d, "x.yaml")`), `open`·`Path`·YAML 로더의 첫 인자로 들어가거나, 그렇게 쓰이는 변수에 담긴 경우(`CONF = "x.yaml"` … `d / CONF`)입니다. 튜플·딕셔너리 키·비교·다른 호출 인자에만 나오는 이름(`_ACTION_FILES = ("action.yml",)`, 테스트의 `{"dbt_project.yml": ...}`)은 파일을 알아보는 표식이라 자기 폴더의 파일과만 잇습니다(`local_only`). Arche 자체 스캔에서 `python:yaml_name` 연결선이 16개에서 3개로 줄었습니다.
- 변경 영향: `changes.json`의 `files[].impact`는 import를 끝까지 따라가되(추정 import 포함), 추정된 `REFERENCES`·`READS` 연결선(파일·테이블 이름이 글에서 맞은 것)으로 닿은 파일은 목록에만 넣고 그 너머로는 가지 않습니다. 약한 연결선 하나가 닿은 파일의 import 전체를 끌어들이던 문제로, PR #39에서 `action.yml`의 의존 후보가 51개로 나왔습니다(이제 2개). 모양과 `schema_version`은 그대로입니다.

## 1.4.2

- 렌더 메모리: `render.py`가 `graph.json`과 `atlas.json`을 읽을 때 되풀이되는 짧은 문자열(`"symbol"`, `"verified"`, 파일 id 등)을 한 객체로 나눠 씁니다. `map.html`을 먼저 그리고 `atlas`는 빈칸 상태만 남긴 채 놓으며, `report.html`은 문자열 하나로 잇지 않고 조각째 파일에 씁니다. `report.html`·`map.html`·`audit.json`은 바이트까지 같습니다(합성 3,000·20,000 파일, `--lang ko`/`en`, `--full-details`).
- 측정(합성 레포 `evals/synthetic_repo.py OUT --files N --seed 7`, 같은 기기, `main`과 번갈아 3회): 20,000 파일(`graph.json` 80MB)에서 최대 RSS 522MB → 421MB, 파이썬 힙 최대 389MB → 268MB, 시간은 5.40초 → 5.41~5.50초입니다. 3,000 파일은 105MB → 93MB입니다. 이제 가장 큰 몫은 `graph.json`을 읽는 순간(원문과 파싱 결과가 함께 있는 때)입니다.

## 1.4.1

- 빈칸 이유 라벨: `library_name`, `absolute_path`, `subpath_import`, `workspace_package`, `namespace_package`, `relative_beyond_root`도 리포트에 한국어·영어 설명으로 보이고, `references/answering-gaps.md`와 `gaps.json`의 `hint`에 답하는 법이 들어갑니다.
- 차트 접근성: 키보드로 고를 수 있는 점·막대에 스크린리더용 이름(`aria-label`)을 붙이고, 포커스된 표시는 브라우저와 관계없이 보이도록 테두리 선을 그립니다. 트리맵 칸 이름 위에서도 툴팁이 뜹니다. 막대 툴팁에 단위(%, 줄 등)가 붙습니다.
- 결론 문장에서 컬럼·파일 이름을 감싸던 백틱을 뺐습니다.
- 강조할 파일이 없는 산점도의 표는 세로축 값이 큰 5개만 나열한다고 밝힙니다. 경로 줄임이 `…//이름`처럼 빈 구간을 남기지 않습니다.
- 크기: 3,000 파일 합성 표본의 차트 합계가 약 95KB로 `aria-label`만큼(약 5KB) 늘었습니다.

## 1.4.0

- 빈칸 목록 `gaps.json`: 스캔이 확신하지 못한 import·참조(`edge`), 매칭하지 못한 HTTP 요청(`http`), 읽지 못한 라우트 줄(`route_line`)을 `imports.py`가 `graph.json` 옆에 씁니다(`gaps_version: 1`). 빈칸마다 안정적인 id(줄 번호를 넣지 않아 줄이 밀려도 같습니다), 위치, 원문, 후보, 이유별 안내(`hint`)를 담고, 연결 수가 많은 파일의 빈칸이 먼저 나오며 상위 20개에 `priority`를 답니다. 200개까지 싣고 넘으면 `truncated: true`입니다. 빈칸이 없어도 파일을 씁니다. 같은 커밋을 두 번 스캔하면 바이트까지 같습니다.
- `map.json`의 `links`: 에이전트가 빈칸에 파일 단위로 답합니다. 연결 답(`from`, `to`, 근거), 라우트 답(`route`, 근거), 닫기(`outcome`: `runtime_only`, `external`, `not_code`, `not_route`, `unknown`과 `note`) 세 모양이고, `map.py`가 근거 줄과 파일을 검증합니다. 답은 지도에서 `cited` 선(파일 단위 `file_links`)으로만 그려지고 `verified`로 올라가지 않으며 스캔이 낸 연결은 바뀌지 않습니다. `links`가 없는 기존 `map.json`은 그대로 유효합니다.
- 리포트의 **빈칸** 구역: 열린 것, 답한 것, 닫은 것의 수와 항목을 보여 줍니다. `map.py`와 `arche.py` 요약에도 `gaps_open`, `gaps_answered`, `gaps_closed`와 `gaps` 수가 나옵니다.
- `brief.txt`의 `GAPS` 구역과 `references/answering-gaps.md`: 상위 15개 빈칸을 에이전트에게 알리고, 답 쓰는 법과 이유별 안내를 적었습니다. `SKILL.md`에 빈칸 답하기 단계를 넣었습니다.
- 이어받기: 답의 근거 줄은 `map.lock.json`이 해시하고 `carry.py`가 줄이 밀려도 따라갑니다. 이름이 바뀐 파일은 경로를 고치고, 근거가 낡았거나 파일이 사라진 답은 `map.json`에서 빼서 `carry.json`의 `links_dropped`에 남깁니다. `carry.json`에는 `gaps_unmatched`(새 스캔에 없는 빈칸을 가리키는 답), `gaps_new`(이번에 처음 나온 빈칸), `gaps_baseline`(이전 빈칸 목록이 있었는지)이 더해졌고, `map.lock.json`에는 `gaps`(그때의 빈칸 id 정렬 배열)가 더해졌습니다. `schema_version`은 그대로 1이고 `gaps` 키가 없는 이전 잠금도 읽습니다.
- 리포트 차트 여섯 종: 의존 근거 상태(누적 막대), 모듈별 코드 줄 수(treemap), 파일 크기와 가져오는 파일 수(산점도, 위험 후보 구역 표시), 스캔한 커밋까지 26주의 주별 커밋(막대), 데이터셋별 컬럼 null 비율(막대, 최대 8개), 바뀐 파일의 정적 영향(막대). 모두 서버에서 그린 인라인 SVG이고 외부 라이브러리, 스타일 속성, 이벤트 속성이 없습니다. 차트마다 접을 수 있는 데이터 표와 `<desc>`가 있고, 동작 줄이기와 JS 없음에서도 최종 모양으로 보입니다.
- 결론 문장: 차트 위의 한 줄은 규칙으로 만든 요약입니다(예: 상위 N개 모듈이 코드의 몇 %를 차지). 추정 값은 "후보"로 쓰고, 영향 개수는 정적 후보라고 밝힙니다. 모델이 쓴 글이 아닙니다.
- `chart_warnings`: 차트 하나가 실패해도 리포트는 만들고, `render.py`와 `arche.py` 요약의 `chart_warnings`에 `chart_failed:<이름>`으로 남깁니다. 차트가 없으면 이 목록을 먼저 봅니다.
- 빈 경우: 위험 후보에 드는 파일이 없으면 산점도에 구역을 칠하지 않고, 표에는 가져오는 파일이 많은 순으로 5개를 보여 줍니다. 샘플링한 컬럼이 모두 0%인 데이터셋은 차트 대신 "샘플링한 컬럼에 빈 값이 없습니다" 한 줄을 두고, 0.05% 미만은 0이 아니라 "<0.1%"로 씁니다. 파일 경로 라벨은 앞쪽을 줄여(`…/arche_lib/report.py`) 같은 폴더의 파일도 구별됩니다.
- 상한: 산점도 점 600개(큰 파일과 가져오는 파일이 많은 파일, 곧 강조한 점은 항상 남기고 나머지를 고르게 솎음). 강조한 점만 링크, 포커스, 툴팁, 데이터 표 행을 갖고 나머지는 `aria-hidden` 묶음 안의 작은 점입니다(표에 "강조한 파일만 나열" 안내). treemap 칸 13개(12개와 "기타"), null 차트 8개(같은 데이터셋은 처음 나오는 테이블 블록에만, 차트마다 막대 최대 8개).
- 측정(합성 레포 `evals/synthetic_repo.py OUT --files 3000 --seed 7`, 같은 기기, `main`과 번갈아 9회 중앙값, `render.py --lang ko`): 합성 레포 0.781초 → 0.807초(1.03배, +26ms)로 목표 안입니다. 이 저장소는 0.521초 → 0.564초(1.08배, +43ms)로 1.05배와 +40ms를 조금 넘습니다. 주별 커밋은 git 호출 한 번으로 줄였습니다. 이 숫자는 1.3.2 노트의 숫자와 같은 기준이 아니므로 직접 비교하지 않습니다.
- 측정(크기): 합성 3,000 파일 레포에서 `report.html`이 2.98MB → 3.03MB(+52KB)입니다. 차트 합계는 합성 레포 47KB(산점도 42KB), 이 저장소 17KB입니다. 같은 합성 3,000 파일·데이터셋 25개 샘플은 90KB, 300 파일·3개는 46KB여서 차트 합계 30KB 목표는 점 하나가 약 70바이트라 후자에서도 넘습니다.
- 이후로 미룬 것: 헤드리스 어댑터, 답한 라우트의 HTTP 매칭, `columns.json` 빈칸, `inferred` 확인, arche-eval 채점.


## 1.3.2

- 컬럼 lineage 끄기: `arche.py REPO --no-columns`(또는 `imports.py --no-columns`)는 컬럼 lineage를 건너뜁니다. 테이블 lineage와 `graph.json`은 그대로이고, `columns.json`에는 빈 목록과 `disabled: true`만 남습니다. 리포트의 **테이블** 구역은 컬럼 lineage를 껐다고 표시하고, `changes.py`는 `column_impact`를 `available: false`, `reason: columns_disabled`로 둡니다. 합성 3,000 파일 레포에서 전체 실행이 1.8초·45MB로 끝납니다(켜면 약 19~23초·560~595MB). 컬럼 lineage가 없던 버전과 같은 단계만 실행합니다.
- 컬럼 edge 상한 조정: `--max-column-edges N`으로 기본 50만 개 상한을 바꿉니다. 기본값이 아니면 `columns.json`에 `max_edges`가 남고, `imports.py`·`arche.py` 요약의 `columns.truncated`로 잘렸는지 바로 볼 수 있습니다. 메모리는 edge 수에 비례해 늘어납니다. 잘린 리포트는 이 옵션과 하위 폴더 실행을 안내합니다.
- 더 작은 `columns.json`: 들여쓰기 없이 목록 항목 하나를 한 줄에 쓰고, 아래 형식 2로 줄 원문을 한 번만 씁니다. 바이트는 여전히 결정적이고, 항목마다 C 인코더를 써서 쓰기도 빨라졌습니다. 합성 3,000 파일 레포에서 106MB가 65MB로 줄었습니다(같은 비율이면 1.1GB는 약 0.7GB, 줄이 긴 SQL일수록 더 줄어듭니다). `graph.json`과 그 밖의 JSON은 바뀌지 않습니다.
- `columns.json` 형식 2(`columns_version: 2`): 근거(`evidence`, `defined`)는 `path`와 `line`만 갖고, 인용한 줄의 원문은 최상위 `lines`에 줄마다 한 번(`path`, `line`, `quote`) 씁니다. 1.3.1까지는 edge마다 같은 줄 원문을 되풀이했습니다. `render.py`와 `changes.py`는 형식 1과 2를 모두 읽으므로 `--base-out`에 1.3.1 실행을 그대로 줄 수 있습니다. `columns.json`을 직접 읽는 도구는 `evidence.quote` 대신 `lines`를 찾아야 합니다.
- 메모리: `imports.py`는 파일마다 edge를 만든 뒤 그 파일의 구문 트리와 원문을 바로 놓습니다. `render.py`는 테이블 구역을 그리는 동안만 `columns.json`을 들고 있고, 큰 HTML을 이어 붙이기 전에 놓습니다. 합성 레포에서 최대 메모리가 `imports.py` 476MB → 355MB, `render.py` 667~705MB → 592MB, 전체 `arche.py` 701~734MB → 560~595MB로 줄었습니다.
- 리포트 렌더 속도: 컬럼 패널이 보여 줄 근거·식·파일만 HTML로 만들고, "이 컬럼을 지우면" 탐색이 edge를 미리 정리한 표를 씁니다. 합성 레포에서 `render.py`가 9.6~11.4초에서 6.9~8.3초로 줄었고 `report.html`은 바이트까지 같습니다. 전체 `arche.py` 실행은 25.3~27.6초에서 19.4~22.6초로 줄었습니다(같은 기기에서 1.3.1과 번갈아 두 번씩 잰 값).

## 1.3.1

- 컬럼 lineage 성능: `columns.json`을 문자열 하나로 만들지 않고 파일에 흘려 씁니다. 두 번째 회차부터는 열 목록이 바뀐 테이블을 조회한 파일만 다시 유도합니다. 합성 3,000 파일 레포에서 `imports.py`의 최대 메모리가 1.1GB에서 455MB로, 시간이 11.2초에서 10.0초로 줄었습니다. 그 레포와 jaffle-shop, dbt-project-evaluator에서 `columns.json`과 `graph.json`은 바이트까지 같습니다.

## 1.3.0

- 컬럼 lineage: SQL·HQL 파일의 SELECT를 작은 파서로 읽어, 테이블에 쓰는 컬럼마다 어느 상류 `table.column`에서 어떤 식(`direct`, `rename`, `transform`, `aggregate`, `window`, `constant`)을 거쳐 오는지 `columns.json`에 남깁니다. `imports.py`가 `graph.json` 다음에 쓰고, SQL 파일이 없으면 쓰지 않습니다. `graph.json`은 바뀌지 않습니다.
- 읽는 문법: CTE(`RECURSIVE` 포함), 파생 테이블과 서브쿼리, 집합 연산, 모든 JOIN과 `USING`, `LATERAL VIEW`·`UNNEST`, 윈도 함수, `CASE`·`CAST`·`::`·`EXTRACT`·`INTERVAL`·람다, `* EXCEPT/EXCLUDE/REPLACE/RENAME`, `QUALIFY`, 그리고 `INSERT … SELECT`(열 목록, Hive `PARTITION`, 열 목록 없는 위치 맞추기), `CREATE … AS`, `CREATE TABLE (…)`, `MERGE`, Hive `FROM … INSERT … INSERT …`입니다. dbt의 `{{ ref() }}`·`{{ source() }}`는 1.2.0이 정한 테이블로 잇습니다. `PIVOT`, 저장 프로시저, `SELECT INTO`는 그 문장만 `unsupported`로 남기고 다음 문장을 읽습니다.
- 상태: 한정자나 레포 SQL의 컬럼 목록으로 소스 하나가 정해지면 `verified`, 한정자 없이 소스가 하나뿐이거나 목록이 dbt 문서에서 왔거나 `SELECT *`를 펼쳤거나 위치로 맞췄으면 `inferred`입니다. 열 목록이 있는 `INSERT`는 그 테이블의 열 목록을 열린 목록(다른 컬럼이 있을 수 있음)으로 보고 DDL보다 낮게 칩니다. 임시 테이블의 필터, JOIN 키, 따라가지 못한 참조는 그 임시 테이블을 읽는 문장이 쓰는 테이블로 넘깁니다. 따라가지 못한 참조는 `ambiguous`, `unknown_star`, `dynamic`, `table_dynamic` 같은 사유와 함께 `unresolved`에 남깁니다. 컬럼을 모르는 테이블의 `SELECT *`는 펼치지 않고, 하류가 실제로 읽는 컬럼만 같은 이름으로 잇습니다(`star_passthrough`).
- 사용처: WHERE·HAVING·QUALIFY(`filter`), JOIN 키(`join_key`), GROUP BY(`group_key`), ORDER BY와 윈도 키(`order_key`)에 쓰인 컬럼도 그 문장이 쓰는 테이블로 가는 edge로 남깁니다. CASE 조건에 쓰인 컬럼은 `role: condition`입니다.
- 변경 영향: `changes.py`가 `columns.json`이 있으면 `changes.json`에 `column_impact`를 더합니다. `--base-out`으로 두 스냅샷을 주면 사라진 컬럼, 새 컬럼, 정의가 바뀐 컬럼에서 하류 컬럼·파일·테이블을 따라가고, 스냅샷이 하나면 바뀐 SQL 파일이 쓰는 컬럼 전부에서 시작합니다(거친 추정). 기준 스냅샷에 SQL 파일은 있는데 `columns.json`이 없으면 `column_impact`를 `available: false`, `reason: base_without_columns`로 표시합니다.
- 리포트의 **테이블** 구역: 테이블마다 컬럼 lineage 패널(출처, 식 종류, 식, 상태, 근거)과 "이 컬럼을 지우면" 하류 목록, 따라가지 못한 컬럼, 문장 해석 통계를 보여 줍니다. **변경** 구역에 영향받는 컬럼이 나옵니다. 각 컬럼의 근거는 그 파일 카드로 연결됩니다.
- 신뢰할 수 없는 SQL에도 일은 선형입니다. 문장 하나 20만 토큰, 중첩 깊이 128, SELECT 항목 2,000개, 파일당 edge 2만 개, 전체 edge 50만 개에서 멈추고 그 문장만 낮춰 기록합니다. jaffle-shop(SQL 15개)은 0.2초, dbt-project-evaluator(123개)는 0.3초, 합성 3,000 파일 레포는 11초에 끝났습니다.
- 읽지 않는 것: 뷰 안, Python 문자열 안의 SQL, `ALTER`로 바뀐 이름, `UPDATE`, 매크로가 만드는 컬럼(`{% for %}`, `dbt_utils.star()`), 구조체 필드 단위 lineage, `map.html`의 컬럼 표시입니다.

## 1.2.0

- dbt 모델 테이블: 모델과 스냅숏 파일마다 만드는 테이블 이름을 정해 `written_tables`에 `via: dbt:model`로 더합니다. 이름은 `{{ config(alias=...) }}`, `dbt_project.yml` 폴더 설정의 `+alias`, 파일 이름 순으로 정하고, 스키마는 `{{ config(schema=...) }}`, 폴더 설정의 `+schema` 순으로 정합니다. 스키마 앞부분은 실행 환경이 정하므로 `{}`(`+schema: marts`가 있으면 `{}_marts`)로 둡니다. dbt 밖의 SQL이 `analytics_marts.orders`를 읽으면 그 모델 파일로 추정 연결되고, 데이터 프로파일의 `orders` 데이터셋도 그 테이블과 추정으로 맞춥니다. alias가 리터럴이 아니거나 config가 `{% if %}`·`{% for %}` 안에 있으면 `dynamic`으로 두고 테이블을 만들지 않습니다. SQL·Jinja 스캔(주석, `{{ }}`, `{% %}`, `ref` 찾기)은 이제 한 번의 선형 패스입니다. 닫히지 않은 `{{`·`{%`·`{#`가 수만 개 있는 SQL에서 스캔이 몇 초씩 걸리던 예전 문제도 함께 고쳤습니다.
- source 이름: `sources.yml`의 `schema`, `identifier`, `database`로 `{{ source('raw', 'events') }}`가 읽는 실제 테이블 이름(`lake.raw_data.ev_v2`)을 정합니다. SQL 파일이 속한 프로젝트, 로컬 패키지 순으로 찾고, 같은 단계에 정의가 둘이면 기본 이름을 쓰고 `ambiguous`로 남깁니다. source 읽기는 dbt 모델 테이블과 맞추지 않습니다.
- 같은 파일이 `raw.events`를 직접 읽고 `{{ source('raw', 'events') }}`로도 읽으면 이제 기록이 둘로 남습니다. 먼저 나온 쪽이 다른 쪽을 지우던 문제를 고쳤고, `sources.yml` 이름 바꾸기와 `dbt_sources` 항목은 source 호출에만 적용됩니다.
- 속성 문서: `schema.yml`의 모델·컬럼 설명(여러 줄 `>`·`|` 포함, 2,000자까지), `data_type`, `tests`·`data_tests`(`accepted_values`의 값 10개, `relationships`의 `to`·`field`, dbt 1.10의 `arguments:`)를 `graph.json`의 `dbt_models`, `dbt_sources`, `dbt_docs_unlinked`로 남깁니다. 이름·테스트 대상·값·타입은 200자에서 자릅니다.
- 리포트의 **테이블** 구역: dbt 모델 테이블마다 블록을 그려 모델 설명, 모델 파일과 속성 파일 링크, 문서 컬럼과 데이터 컬럼의 비교(문서에 없음, 데이터에 없음, 타입 다름)를 보여 줍니다. `not_null`·`unique` 테스트에는 표본에서 본 null 비율과 중복 여부를 단서로 붙이며, 이 단서는 판정이 아니고 값은 보이지 않습니다.
- YAML 리더에 여러 줄 텍스트를 읽는 선택 옵션(`block_scalars`)을 두었습니다. dbt 속성 파일을 읽을 때만 켜므로 Compose, GitHub Actions, Helm, 경로 값 연결 결과는 그대로입니다.

## 1.1.0

- 로컬 데이터 프로파일: `data_profile.py --out RUN --data DIR`(또는 `arche.py REPO --data DIR`)이 레포 밖 폴더의 CSV·TSV·JSON·JSONL·Parquet을 읽어 `profile.json`을 쓰고, 리포트의 **테이블** 구역에 테이블별 데이터(쓰는 파일, 읽는 파일, 컬럼, 타입, null 비율, 고윳값 수, 범위, 키 후보)를 보여 줍니다. `key=value` 파티션 폴더, `part-*` 조각 파일, 같은 길이의 16진수 해시 이름 파일, `_SUCCESS`가 있는 폴더는 데이터셋 하나로 묶습니다. 데이터셋마다 10만 행(`--max-rows`)까지 읽습니다.
- 테이블 맞추기: `data-map.json`에 적은 것은 확정, 폴더·파일 이름이 `schema.table`과 맞으면 추정(`rule: path`), 테이블 이름만 하나와 맞으면 추정(`rule: table_name`), 여럿과 맞으면 모호로 남깁니다. 데이터가 없는 테이블과 코드가 모르는 데이터셋도 따로 보여 줍니다.
- 값 보호: 기본 출력에는 문자열 값이 들어가지 않고 모양(`Aa9`)과 길이만 들어갑니다. `--show-values`를 주면 자주 나오는 값 5개를 보여 주지만, 이름(email, phone, user_id, accessed_at, 주민, 계좌 등)이나 값 모양(이메일·전화번호)으로 민감해 보이는 컬럼은 그때도 값과 범위를 숨깁니다.
- Parquet: 스키마와 행 수는 표준 라이브러리로 푸터를 읽어 항상 보여 줍니다. 행 단위 프로파일은 pyarrow나 duckdb가 이미 설치돼 있을 때만 하고, 없으면 `schema_only`로 표시합니다.
- `graph.json`에 `written_tables`(쓰는 파일이 있는 테이블, 첫 줄)를 추가했습니다. 아무도 읽지 않는 최종 테이블도 이제 보입니다.
- 데이터 프로파일 정확도: 짧은 민감 이름(`pan`, `tel`, `dob`, `card` 등)은 토큰 단위로만 맞춰 `company`·`hotel`·`adobe`가 더 이상 가려지지 않습니다. `id,2024,2025` 같은 숫자 헤더는 다음 행의 숫자와 맞으면 진짜 헤더로 읽습니다. 헤더 의심과 컬럼 상한(`columns_truncated`)이 리포트에 경고로 나옵니다.

## 1.0 출시 후보

- 공통 로더의 YAML 관례: 실행 시점에 정해지는 폴더에 붙는 YAML 파일 이름(`dag_dir / 'dag_config.yaml'`, `os.path.join(d, 'x.yaml')`, `f'{d}/x.yaml'`, `CONF = 'x.yaml'`)은 로더 옆에 그 파일이 없으면 같은 이름의 레포 파일을 가리킵니다(`python:yaml_name`, 추정). 여러 파일이면 로더에서 첫 파일로 연결 하나(`glob: **/이름`, `matched`)만 긋고, 각 파일은 자기 폴더의 Python 파일과 연결합니다(`rule: same_folder_name`, 증거는 로더의 줄). 변경 분석은 그 이름의 모든 파일을 로더의 의존으로 셉니다. apache/airflow에서 `provider.yaml`처럼 이름 하나가 111개 파일과 맞는 경우도 연결선 수가 파일 수 이상으로 늘지 않습니다.
- `diagnose_yaml.py`가 arche의 실제 추출·해석 코드를 그대로 돌립니다. "arche가 Python에서 연결"하는 수가 그래프와 정확히 같고(apache/airflow 220 = 220), 규칙별 개수, 로더 패턴으로만 덮이는 파일, Python이 이름을 적었지만 해석하지 못한 파일과 그 Python의 폴더, 증거가 없는 파일을 나눠 보여 줍니다. 분석 대상 파일만 읽어 vendored·생성 파일을 건너뜁니다.
- `.tftpl`(Terraform 템플릿)을 노드로 만들어 `templatefile()` 참조가 연결됩니다. 실행 요약의 `edges`는 분석하지 않는 파일을 가리키는 참조를 `unresolved`가 아니라 `target_not_parsed`로 셉니다.
- Python이 읽는 YAML: Python 파일에 적힌 YAML 파일 이름(`DAG_DIR / 'dag.yaml'`)은 그 Python 파일의 폴더, 레포 루트, 경로 뒤쪽이 맞는 파일 하나 순으로 찾아 추정 연결합니다(`python:yaml_path`). `'configs/*.yaml'` 같은 패턴은 맞는 파일 전체를 대표하는 연결이 됩니다(`python:yaml_glob`). YAML을 읽는 호출(`yaml.safe_load`, `load_yaml_file` 등)이 있지만 파일 이름이 없으면 같은 폴더의 YAML로 추정 연결합니다(`python:same_folder_yaml`). f-string으로 만드는 경로는 따라가지 않고 동적 경로로 셉니다.
- `diagnose_yaml.py`: 연결되지 않은 YAML을 최상위 키 구조별로 묶고, 군집마다 파일 수·폴더 분포·키별 값 모양과 세 신호(값이 레포 파일을 가리킴, Python이 파일 이름을 적음, 같은 폴더 Python이 YAML을 읽음), 어떤 규칙으로도 설명되지 않는 파일 수를 보여 줍니다. 값은 출력하지 않습니다. `--out`으로 arche 실행 폴더를 주면 이미 연결된 파일 수도 셉니다.
- Terraform 파일 읽기: `file()`·`templatefile()`·`file*` 해시 함수·`fileset()`으로 읽는 파일을 `REFERENCES` edge(`via: terraform:함수`)로 연결합니다. `${path.module}` 기준 경로는 확정, 상대 경로와 `${path.root}`·`${path.cwd}`는 Terraform이 실행되는 폴더를 그 파일의 폴더로 보고 추정합니다. `fileset`은 패턴과 맞는 첫 분석 파일로 연결하고 `glob`과 `matched`(맞는 파일 수)를 남기며, 변경 분석은 패턴과 맞는 모든 파일을 의존으로 셉니다. 함수 밖의 `"${path.module}/workspaces"` 같은 문자열(모듈 인자 등)도 경로로 보고(`terraform:path`), 폴더면 그 아래 모든 파일(`폴더/**`)을 대표합니다. 변수로 넘긴 경로(`fileset(var.dir, …)`)는 따라가지 않습니다.
- dbt: SQL의 `{{ ref('모델') }}`을 그 모델 파일로 가는 `READS` edge(`rule: dbt_ref`, `via: dbt:ref`)로 연결합니다. Jinja가 SQL보다 먼저 실행되므로 `{{ }}`·`{% %}` 안의 `ref()`는 SQL 주석 안에 있어도 의존으로 셉니다(`{# #}` 안은 제외). SQL 파일이 속한 프로젝트(`dbt_project.yml`의 `model-paths`·`snapshot-paths`)에서 먼저 찾고, `packages.yml`의 `local` 패키지에서 그다음 찾습니다. 레포에 없는 패키지의 모델은 외부 패키지로, 시드는 `target_skipped`로 남깁니다. 버전 모델(`orders_v2.sql`)은 `v=`가 있으면 그 버전으로 확정, 없으면 가장 높은 버전으로 추정합니다. `{{ source('원천', '테이블') }}`은 `원천.테이블` 읽기가 되어, 쓰는 파일이 없으면 외부 테이블에 나옵니다. 속성 YAML의 `models: - name:`은 같은 이름의 모델 파일로 연결합니다. jaffle-shop에서 ref 11개, dbt-project-evaluator에서 76개가 모두 연결됩니다.
- 스키마 없는 YAML: Compose·Actions·Helm·dbt가 아닌 YAML(팀별 Airflow DAG 설정 등)에서 값이 레포에 실제로 있는 소스 파일을 가리키면 `path_value` 참조(추정)로 연결합니다. 그 YAML의 폴더, 레포 루트, 경로 뒤쪽이 맞는 파일 하나 순으로 찾고, 맞는 파일이 없으면 아무것도 남기지 않습니다. `via`에 키 경로가 남습니다.
- YAML: `.yaml`·`.yml` 파일을 읽습니다. 외부 파서 없이 블록 매핑·시퀀스, 한 줄 흐름 표기, 여러 문서를 읽고, 블록 스칼라·별칭·여러 줄 흐름 표기는 건너뜁니다. Docker Compose(`build`, `dockerfile`, `env_file`, `extends.file`, `./` 볼륨, `include`; 이름이 달라도 `services`의 `image`·`build`로 알아봅니다), GitHub Actions(`uses: ./…`는 레포 루트 기준, 그 밖의 `uses`는 외부), Helm(`Chart.yaml`의 `file://` 의존과 원격 차트)에 적힌 경로를 `REFERENCES` edge로 연결하고 `via`에 스키마와 키를 남깁니다. 폴더는 `action.yml`·`Chart.yaml`, 없으면 그 폴더의 첫 분석 파일로 연결합니다. 모든 YAML 값 중 SQL 파일 경로는 Python과 같은 SQL 파일 참조가 됩니다. Helm `templates/`는 읽지 않습니다. 리포트에 **설정 파일 참조** 섹션을 더했습니다. apache/airflow에서 Actions 참조 301개 중 292개가 연결되고, 남은 9개는 실행 중 체크아웃되는 경로입니다.
- Terraform: `.tf` 파일의 최상위 `resource`·`data`·`module`·`variable`·`output` 블록을 심볼로 남기고, `module` 블록의 `source`를 연결합니다. 로컬 경로(`./`, `../`)는 그 폴더의 대표 파일(`main.tf`, 없으면 이름순 첫 `.tf`)로 확정 연결하고, edge에 `module_dir`를 남깁니다. 변경 분석은 그 폴더의 다른 `.tf` 파일이 바뀌어도 모듈을 부르는 파일을 영향 후보로 보여 줍니다. 레지스트리·Git·HTTP·S3·GCS 출처는 외부 패키지로 기록합니다. `*.tfvars`·`*.tfstate*`는 비밀 파일로 열지 않고, `.terraform/`은 vendored로 건너뜁니다. terraform-aws-modules의 eks·vpc 레포에서 로컬 모듈 출처 61개·43개가 모두 연결됩니다.
- Jsonnet: `.jsonnet`·`.libsonnet` 파일의 `import`·`importstr`·`importbin`을 읽어 연결합니다. 가져오는 파일 기준 상대 경로를 먼저 찾고, 그다음 `--jpath DIR`로 받은 라이브러리 폴더를 `jsonnet -J`처럼 나중에 준 것부터 찾습니다. 두 경우 모두 확정입니다. `--jpath`가 없으면 레포의 `lib/` 폴더를 추정으로 찾고, jsonnet-bundler 패키지는 외부로 기록합니다. `brief.txt`는 `-J`·`--jpath`·`JSONNET_PATH`가 적힌 줄을 보여 줍니다. 최상위 `local`은 심볼로 남깁니다.
- 속도: import 단계가 파일마다 Python 구문 트리를 한 번만 만들고, FastAPI·Flask 이름이나 SQL 확장자가 없는 파일은 해당 탐색을 건너뜁니다. 절대 import는 그 이름을 가진 소스 루트만 찾습니다. apache/airflow(1만 5,600 파일)에서 132초가 39초로, 그 5배 크기에서 1,559초가 236초로 줄었고 결과는 같습니다.
- 메모리: 감사(audit)가 파일마다 구문 트리를 요약한 뒤 버립니다. apache/airflow에서 render 최대 메모리가 2.4GB에서 237MB로 줄었고 결과는 같습니다.
- Python: `__init__.py` 없는 로컬 `airflow/` 같은 폴더가, 그 안에 없는 모듈의 import를 가리지 않습니다. 이런 import는 외부 패키지로 분류됩니다.

- Spring 라우트: Java·Kotlin에서 클래스의 `@RequestMapping` 접두사와 메서드의 `@GetMapping`·`@PostMapping`·`@PutMapping`·`@DeleteMapping`·`@PatchMapping`·`@RequestMapping(method = ...)`을 읽어 라우트로 기록합니다. `value =`·`path =`와 배열(`{...}`, `[...]`, `arrayOf(...)`) 형태를 읽고, 각 라우트는 매핑 어노테이션이 있는 줄을 가리킵니다. 경로가 상수나 식이면 읽지 않고, 클래스 접두사가 상수면 `prefix_unknown`으로 표시합니다. `@FeignClient`의 매핑은 라우트로 세지 않으며, Feign·gRPC 호출 연결은 아직 읽지 않습니다.
- 테이블 lineage: SQL·HQL 파일에서 `FROM`·`JOIN`으로 읽는 테이블과 `INSERT`·`CREATE`·`MERGE`·`DELETE`로 쓰는 테이블을 읽어, 읽는 파일에서 쓰는 파일로 가는 `READS` 연결을 기록합니다. 스키마가 변수인 이름은 테이블 이름으로 맞춰 "추론됨"으로 표시하고, 이름 자체가 실행 시점에 정해지면 따라가지 않습니다. 리포트의 **테이블**에서 외부 테이블을 스키마별로 볼 수 있고, SQL 파일을 바꾸면 그 테이블을 읽는 SQL과 이를 가리키는 DAG 파일이 영향 범위에 듭니다. 컬럼 단위 lineage, Python 안의 SQL, `USE`로 정하는 기본 스키마는 읽지 않습니다. 같은 파일이 먼저 만든 테이블을 읽는 경우는 연결하지 않고, 한쪽에만 카탈로그가 붙은 이름은 "추론됨"으로 연결합니다.
- SQL 참조: `.sql`·`.hql` 파일을 노드로 스캔하고, Python 파일에 문자열로 적힌 SQL 경로를 `REFERENCES` 연결로 기록합니다. `os.path.join`과 `Path /`로 이은 경로도 읽습니다. 리포트의 **SQL 파일 참조**에서 정적 참조가 없는 SQL 파일과 따라가지 못한 경로를 볼 수 있습니다. SQL 내용, `task >> task`, `template_searchpath`는 읽지 않습니다.
- SQL·HQL 파일이 분석 대상에 들어가면서 SQL이 있는 레포는 분석한 파일 수와 줄 수가 늘고 `inventory_sha256`이 달라집니다. 기존 `map.json`이 SQL 폴더를 부품에 넣지 않았다면 "부품에 속하지 않은 파일" 경고가 나올 수 있습니다.
- HTTP 인식: Python에서 다른 파일이 `include_router(..., prefix=...)`로 붙인 접두사를 라우트에 적용합니다. chi의 중첩 `Route`, `this.api.get(...)` 형태의 axios 호출, 같은 파일의 상수 문자열을 넘기는 `fetch(URL)`도 읽습니다.
- 감사: TypeScript·JavaScript·Dart·Go에서 export되지 않았고 이름이 파일·라이브러리·패키지 안에서 한 번만 나오는 선언을 후보로 냅니다.
- 지도: 연결이 많은 화면은 선을 흐리게 그리고, 카드에 마우스를 올리거나 선택하면 그 카드의 연결만 보여 줍니다.
- 평가 리포트(`arche-eval`)에 전체 요약(구성 수, 시도 수, 통과율)과 결과 배지를 추가했습니다.
- 실제 앱 레포(Flutter 앱 + Worker API, 파싱 1,041개 파일)에서 지도 절차를 끝까지 돌려 찾은 문제를 고쳤습니다.
  - 상위 부품이 직접 가진 파일과 연결된 하위 부품을 열면 지도가 그려지지 않던 오류를 고쳤습니다.
  - 테스트 파일에 선언된 라우트가 실제 라우트와 경쟁해 요청이 "후보 여럿"으로 남던 문제를 고쳤습니다.
  - 파일이 많은 부품은 폴더별 카드로 나눠 보여 줍니다. 부품을 크기 때문에 쪼개라는 경고는 없앴습니다.
  - 부품 안에서는 그 부품과 닿는 연결과 이웃만 보여 줍니다.
  - `describe.py`가 먼저 설명할 파일(`describe_first`)을 알려 주고, `brief.txt`는 표준 라이브러리를 빼고 폴더 간 import를 폴더 단위로 셉니다.
- 이어 쓰기가 이름과 내용이 함께 바뀐 파일도 따라갑니다. 줄의 60% 이상이 남아 있고 다른 후보보다 뚜렷이 가까운 새 파일로 설명과 근거를 옮기고 다시 확인할 목록에 넣습니다.
- HTTP 인식에 Go 라우터(gin, echo, chi, fiber, gorilla, net/http와 같은 파일의 `Group` 접두사)와 다른 파일에서 import한 axios 인스턴스 호출을 추가했습니다.
- Kotlin 와일드카드 import를 호출한 최상위 함수 이름으로도 좁힙니다.
- `render.py --full-details`는 큰 레포에서도 파일 상세를 전부 HTML에 씁니다. 지도는 두 손가락으로 확대됩니다.
- `evals/audit_recall.py`가 실제 소스에 쓰이지 않는 선언을 심어 Java·Kotlin 감사의 인식률을 잽니다.
- 증분 갱신: `arche.py --from 이전_실행`이 이전 `map.json`과 설명을 새 스캔으로 옮깁니다. 줄이 밀린 근거는 따라가고, 이름이 바뀐 파일의 설명은 옮기며, `carry.json`에 새 파일·바뀐 파일·다시 인용할 근거를 적습니다. `carry.py --save`로 지도를 공유용 폴더에 저장합니다.
- 자동 지도가 폴더를 나누다 끝나지 않던 문제를 고쳤습니다. 최상위 폴더가 3개 미만이고 폴더에 파일만 있을 때 실행이 멈췄습니다.
- 지도를 끌어서 옮기고 휠로 확대합니다(`+`, `-`, `0` 키와 버튼도 됩니다). 변경과 감사 후보를 부품별로 보는 보기, `map.json`의 `screens`를 보여 주는 화면 보기를 추가했습니다.
- `render.py --editor vscode|cursor|zed|idea`를 주면 지도의 근거 줄에 편집기 링크가 붙습니다. 이때만 레포의 절대 경로가 `map.html`에 들어갑니다.
- `brief.txt`가 라우트처럼 보이지만 읽지 못한 줄의 수와 위치를 적습니다.
- 감사에 Java·Kotlin 후보 두 가지를 추가했습니다. 파일 안 다른 곳에서 언급되지 않는 private 멤버와, 어디서도 이름이 나오지 않는 비공개 최상위 타입입니다. 어노테이션이 붙은 선언과 테스트 경로는 제외합니다.
- 파싱한 파일이 500개를 넘으면 리포트가 파일 상세를 데이터로 싣고 파일을 펼칠 때 그립니다. Django 5.0 리포트가 6.6MB에서 2.2MB로 줄었습니다. 500개 이하에서는 이전처럼 전부 HTML에 들어 있습니다.
- 지도 뷰어 `map.html`을 추가했습니다. 부품 카드와 연결선으로 시스템을 보여 주고, 부품을 열어 파일까지 들어가며, 흐름과 목록 보기를 제공합니다.
- `brief.py`가 에이전트용 요약을, `map.py`가 `map.json`을 검사해 `atlas.json`을, `describe.py`가 설명 워크시트를 만듭니다. `map.json`이 없으면 폴더 기준 지도를 그립니다.
- `graph.json`에 읽어 낸 라우트 목록 `http_routes`가 추가됐습니다.
- 투어 단계에 `range_sha256`을 넣으면 파일의 다른 부분이 바뀌어도 인용한 줄을 따라가 재사용합니다. `cite.py`가 단계를 만들고 기존 투어를 현재 스캔에 맞춰 다시 고정합니다.
- Python 분석과 감사가 빨라졌습니다. Django 5.0 전체(파싱 2,818개 파일) 실행이 약 18초에서 약 9초로 줄었습니다.
- Kotlin에서 같은 패키지의 최상위 함수를 import 없이 호출하는 연결을 추론으로 표시합니다.
- 평가 리포트(`arche-eval`)에 같은 서체와 다크 모드를 적용했습니다.
- Java와 Kotlin을 지원합니다. 완전한 이름으로 import를 해석하고, 같은 패키지에서 import 없이 쓰는 타입과 와일드카드 import는 추론으로 표시합니다.
- 리포트를 다시 설계했습니다. 개요 수치, 핵심 파일 순위, 폴더를 펼치는 의존성 맵, 라이트·다크 테마, 한국어 화면(`--lang ko`)을 제공합니다.
- `arche.py` 한 줄로 스캔, import 해석, 렌더링을 실행합니다.
- 투어에 `title`·`summary`와 단계별 `title`·`note`를 적으면 리포트에 설명이 함께 실립니다. 최근 Git 이력에는 커밋 제목이 표시됩니다.
- HTTP 연결 후보가 `app.get("/path", …)` 형태의 라우트, FastAPI·Flask 데코레이터, `fetch`·axios 요청, Dart 헬퍼 경유 요청을 읽습니다. `:id` 같은 변수 경로도 맞추고, 외부 호스트로 가는 요청은 `external_host`로 구분합니다.
- 화면과 버튼에서 소스 근거를 좁혀 보는 기능을 추가했습니다. 모바일 요청과 서버 핸들러의 HTTP 연결 후보는 추정으로 표시합니다.
- Git 두 리비전의 의존 후보와 감사 후보의 추가·해소 여부를 비교합니다.
- `arche-eval`이 합성 코드 이해 및 수정 과제를 실행하고 로컬 재채점, 비교 HTML, 블라인드 리뷰 표본을 제공합니다.
- 기존 0.1 스냅샷과 투어를 읽을 수 있습니다. 태그에서 두 스킬 ZIP과 SHA-256 체크섬을 만들고 설치를 점검합니다.

[공개 로드맵](ROADMAP.md) · [설치](installation-and-reuse.md) · [평가](evaluation.md)

## 0.1.0-rc.1

첫 공개 프리릴리스에서 Codex 설치, 읽기 전용 레포 탐색, 화면별 소스 안내, 오프라인 HTML과 근거 투어 내보내기를 제공했습니다.
