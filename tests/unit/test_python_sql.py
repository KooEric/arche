"""SQL kept in Python string constants: folded without running the code, read as virtual models."""
import ast
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

from arche_lib.langs.python_sql import embedded_sql, read_virtual, split_virtual  # noqa: E402

PY = '''
RULE = """(users.kind <> 'test'
  AND users.signup_minutes > 15)"""
REAL = f"SELECT id FROM users WHERE {RULE}"
BASE = "SELECT o.id, o.amount FROM orders o "
ORDERS_SQL = BASE + f"WHERE o.customer_id IN ({REAL})"
FUNNEL_SQL = f"""
WITH u AS (SELECT id, substr(created_at, 1, 10) AS c FROM users WHERE id IN ({REAL})),
per AS (SELECT u.id, EXISTS (SELECT 1 FROM orders x WHERE x.customer_id = u.id) AS bought,
               u.c <= date('now', '-7 days') AS mature FROM u)
SELECT count(*) AS signed_up, sum(mature) AS m_signed_up, sum(mature AND bought) AS m_bought FROM per
"""
SKIPPED = f"SELECT {len(RULE)}"          # a call: not folded
FORMATTED = f"SELECT {RULE!r} AS x"      # a conversion: not folded
LIMIT = 10
NOT_SQL = "hello"


def query(con):
    return con.execute(FUNNEL_SQL)
'''


def test_constants_are_folded_like_python_would():
    found = {q["name"]: q for q in embedded_sql(ast.parse(PY))}
    assert set(found) == {"REAL", "BASE", "ORDERS_SQL", "FUNNEL_SQL"}  # BASE is a query too
    ns = {}
    exec(compile(PY, "x.py", "exec"), ns)  # the reference: what Python itself builds
    for name in found:
        assert found[name]["sql"] == ns[name].strip()
    assert found["REAL"]["line"] == 4


def test_virtual_paths_read_back_from_the_file():
    assert split_virtual("etl/report.py#FUNNEL_SQL") == ("etl/report.py", "FUNNEL_SQL")
    assert split_virtual("models/a.sql") is None and split_virtual("x.sql#A") is None
    text = read_virtual("etl/report.py#REAL", lambda path: PY if path == "etl/report.py" else None)
    assert text.startswith("create view real as\nSELECT id FROM users WHERE (users.kind")
    assert read_virtual("etl/report.py#MISSING", lambda path: PY) is None


CATALOG = {"version": 1, "sources": [{"name": "app", "kind": "sqlite", "remote": False, "schema": "main",
                                      "tables": ["main.users", "main.orders"]}]}


def test_python_sql_reaches_columns_graph_and_fons_context(make_repo, run_script, tmp_path):
    repo, out = make_repo({"etl/report.py": PY}), tmp_path / "out"
    for script, args in (("scan.py", (repo, "--out", out)), ("imports.py", ("--out", out))):
        done = run_script(script, *args)
        assert done.returncode == 0, done.stderr
    columns = json.loads((out / "columns.json").read_text(encoding="utf-8"))
    targets = {e["to"].split(".")[0] for e in columns["edges"]}
    assert {"col:funnel_sql", "col:orders_sql", "col:real"} <= targets
    graph = json.loads((out / "graph.json").read_text(encoding="utf-8"))
    external = {(t["from"], t["table"]): t for t in graph["external_tables"]}
    assert set(external) == {("file:etl/report.py", "orders"), ("file:etl/report.py", "users")}
    assert external[("file:etl/report.py", "users")]["line"] == 4  # REAL, the first constant reading it
    assert not [n for n in graph["nodes"] if n["id"].startswith("file:") and "#" in n["id"]]  # the .py stays the node

    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps(CATALOG), encoding="utf-8")
    assert run_script("fons_link.py", "--out", out, "--catalog", catalog).returncode == 0
    done = run_script("fons_context.py", "--out", out)
    assert done.returncode == 0, done.stderr
    text = json.loads((out / "fons-context.json").read_text(encoding="utf-8"))["text"]
    assert "funnel_sql (etl/report.py, constant FUNNEL_SQL) reads app.main.orders, app.main.users" in text
    # the CTE columns the final SELECT uses, with what they use in turn
    assert "u.c <= date('now', '-7 days') AS mature" in text
    assert "EXISTS (SELECT 1 FROM orders x WHERE x.customer_id = u.id) AS bought" in text
    assert "substr(created_at, 1, 10) AS c" in text
    assert "count(*) AS signed_up" in text  # a final column with no source column
