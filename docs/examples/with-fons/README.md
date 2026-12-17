# arche + fons: answers in your company's definitions

[한국어](#한국어)

<img src="arche-fons.gif" width="760" alt="Real Bash session: asked through fons alone, Claude answers 550 active customers. arche maps the four SQL models and links 5 tables to the fons source; the context shows the active_customers definition (delivered, since 2025-11-01, not marketplace). Asked again with that context, Claude answers 1834.">

<sub>A real run in Bash with Claude Code (Sonnet 5.5). Each wait for Claude is shortened to 2.5 s and marked "Claude is answering" (added when the GIF was drawn). Recording: <a href="arche-fons.cast">arche-fons.cast</a>.</sub>

fons gives an AI agent read-only access to your data. It does not know what your company
means by "active customer" or "net revenue". That meaning lives in your SQL code. arche reads
the code and writes `fons-context.json`: for every table the code builds, the tables it reads,
its joins, the rows it keeps and its column formulas, each with a file and line. fons hands
that to the agent when the session starts (`fons mcp --context`).

![Same question asked three times: fons only answered 581, 2,592 and 4,260; fons + arche answered 1,834 each time](same-question-en.png)

![200 SQL models on TPC-H data: shell + code 18/18 at 22.3k input tokens and $0.31; fons only 3/18 at 5.1k and $0.14; fons + arche 18/18 at 8.5k and $0.15](200-models-en.png)

| | questions | fons only | fons + arche | shell + the code |
|---|---|---|---|---|
| Made-up shop, 4 SQL models | 6 × 3 runs | 0/18 | 18/18, 6,366 input tokens, $0.174 | 18/18, 12,543, $0.238 |
| TPC-H (scale 0.1), 200 SQL models | 6 × 3 runs | 3/18 | 18/18, 8,510 input tokens, $0.152 | 18/18, 22,328, $0.305 |

Claude Code 2.1.348, Sonnet 5.5, 2026-12-16. Input tokens are the median per question; cost
is for all 18 runs. Every run is a fresh session that gets either fons tools only or a shell
only, and each is told to answer with the company's definitions. The shell agent can read
the SQL code; the fons agents cannot. The data and questions are made up or public; the
scripts and raw records are in [fons bench/tokens](https://github.com/Meerkatia/fons/tree/main/bench/tokens).

What this does not show: these repositories are small and clean, every definition is in SQL
(a definition kept in a dashboard tool or in someone's head is not found), and the shell
agent was not given a hint about which files to read.

## Try it

You need [fons](https://github.com/Meerkatia/fons#install), arche (`uv tool install
meerkatia-arche`), Claude Code signed in, Python 3 and jq.

```sh
git clone --depth 1 https://github.com/Meerkatia/fons && cd fons/bench/tokens
python3 make_data.py shop.sqlite          # a made-up shop, fixed seed
fons add shop shop.sqlite
arche run repo --out map --fons           # writes map/fons-context.json
curl -fsSLO https://raw.githubusercontent.com/Meerkatia/arche/main/docs/examples/with-fons/ask.sh
chmod +x ask.sh
./ask.sh "How many active customers do we have?"                       # fons alone
./ask.sh "How many active customers do we have?" map/fons-context.json  # fons + arche
```

`ask.sh` runs `claude -p` with only the fons tools (`fons mcp`, plus `--context` when you
pass the file) and prints the `ANSWER:` line. The right answer is what the code's
`active_customers` model returns: 1,834.

For your own repository, add the MCP server once:

```sh
arche run path/to/analytics-repo --out map --fons
claude mcp add fons -- fons mcp --context "$PWD/map/fons-context.json"
```

Run `arche run ... --fons` again after the SQL changes. In a repository with many models the
context names the tables only, and the agent fetches the definitions it needs with fons's
`definitions` tool.

## 한국어

fons는 AI 에이전트에게 데이터를 읽기 전용으로 열어 줍니다. 하지만 회사가 말하는 "활성 고객"이나
"순매출"이 무엇인지는 모릅니다. 그 정의는 SQL 코드에 있습니다. arche가 코드를 읽어
`fons-context.json`을 만듭니다. 코드가 만드는 테이블마다 읽는 테이블, 조인, 남기는 행, 컬럼
계산식을 파일과 줄 번호와 함께 적은 파일입니다. fons는 세션이 시작될 때 이것을 에이전트에게
넘깁니다(`fons mcp --context`).

![같은 질문을 세 번: fons만 준 경우 581, 2,592, 4,260으로 모두 틀렸고, fons와 arche를 준 경우 세 번 모두 1,834로 맞혔습니다](same-question-ko.png)

![SQL 모델 200개(TPC-H): 셸 + 코드 18/18, 입력 토큰 22.3k, $0.31. fons만 3/18, 5.1k, $0.14. fons + arche 18/18, 8.5k, $0.15](200-models-ko.png)

| | 질문 | fons만 | fons + arche | 셸 + 코드 |
|---|---|---|---|---|
| 가상 쇼핑몰, SQL 모델 4개 | 6개 × 3회 | 0/18 | 18/18, 입력 토큰 6,366, $0.174 | 18/18, 12,543, $0.238 |
| TPC-H(규모 0.1), SQL 모델 200개 | 6개 × 3회 | 3/18 | 18/18, 입력 토큰 8,510, $0.152 | 18/18, 22,328, $0.305 |

Claude Code 2.1.348, Sonnet 5.5, 2026-12-16. 입력 토큰은 질문당 중앙값, 비용은 18회 합계입니다.
매번 새 세션에서 fons 도구만 주거나 셸만 주고, 회사 정의대로 답하라고 했습니다. 셸 에이전트는
SQL 코드를 읽을 수 있고, fons 에이전트는 읽을 수 없습니다. 데이터와 질문은 가상이거나 공개된
것이고, 스크립트와 원본 기록은 [fons bench/tokens](https://github.com/Meerkatia/fons/tree/main/bench/tokens)에 있습니다.

한계: 두 레포 모두 작고 깔끔합니다. 정의가 SQL에 있어야 찾습니다(대시보드 도구나 사람 머릿속에
있는 정의는 못 찾습니다). 셸 에이전트에게 어느 파일을 읽으라는 힌트는 주지 않았습니다.

### 직접 해 보기

위 [Try it](#try-it)의 명령을 그대로 쓰면 됩니다. 정답은 코드의 `active_customers` 모델이 돌려주는
1,834입니다. 내 레포에는 `arche run <레포> --out map --fons` 뒤에
`claude mcp add fons -- fons mcp --context "$PWD/map/fons-context.json"`를 한 번 실행합니다. SQL이
바뀌면 arche를 다시 돌립니다.
