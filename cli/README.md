# arche

**Change one line of SQL. See what it affects.**

![A real Bash session: arche maps a two-file orders folder and traces the column sales.amount into revenue, marked inferred](https://raw.githubusercontent.com/Meerkatia/arche/main/docs/assets/terminal/arche.gif)

A real run, recorded in Bash through the skill script. The `arche` command runs the same code.

arche reads a repository and writes a map of it: which file imports which, which routes answer
which requests, which SQL builds which table and column. It writes an offline HTML report and a
map of the parts of the system, and every claim links to the source line it came from.

This package is the arche command line. It runs the same code as the arche skill for Claude Code
and Codex, and needs only Python 3.9 or newer.

```sh
arche run path/to/repo --out /tmp/arche-run --lang en
```

The JSON line it prints gives the paths of `report.html` and `map.html`. `arche --help` lists
the other commands (`scan`, `imports`, `render`, `brief`, `map`, `describe`, `changes`,
`data-profile`, `fons-link` and more), each the skill's helper script of the same name.

The scan is read-only: it does not change the repository, run its code or make network calls.
See the [arche repository](https://github.com/Meerkatia/arche) for the skill, the GitHub Action
and the documentation.
