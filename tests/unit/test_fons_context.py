"""fons_context.py: the SQL's joins, kept rows and columns for the tables fons serves, as text for an agent."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))

CATALOG = {"version": 1, "sources": [
    {"name": "wh", "kind": "redshift", "remote": True, "schema": "public",
     "tables": ["public.orders", "public.customers", "public.refunds"]},
]}

SQL = """-- delivered only
CREATE TABLE mart.revenue AS
SELECT c.country, sum(o.total_amount) AS revenue
FROM orders o
JOIN customers c ON c.id = o.customer_id
WHERE o.status = 'delivered'
GROUP BY 1;
"""


def test_context_from_sql(make_repo, run_script, tmp_path):
    repo, out = make_repo({"sql/revenue.sql": SQL}), tmp_path / "out"
    for script, args in (("scan.py", (repo, "--out", out)), ("imports.py", ("--out", out))):
        done = run_script(script, *args)
        assert done.returncode == 0, done.stderr
    columns = json.loads((out / "columns.json").read_text(encoding="utf-8"))
    conditions = {(e["kind"], e["from"]): e.get("expression") for e in columns["edges"] if e["kind"] in ("filter", "join_key")}
    assert conditions[("filter", "col:orders.status")] == "o.status = 'delivered'"
    assert conditions[("join_key", "col:customers.id")] == "c.id = o.customer_id"

    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps(CATALOG), encoding="utf-8")
    assert run_script("fons_link.py", "--out", out, "--catalog", catalog).returncode == 0
    done = run_script("fons_context.py", "--out", out)

    assert done.returncode == 0, done.stderr
    doc = json.loads((out / "fons-context.json").read_text(encoding="utf-8"))
    assert doc["version"] == 1 and doc["tables"] == ["wh.public.customers", "wh.public.orders"]
    text = doc["text"]
    assert "mart.revenue (sql/revenue.sql:2) reads wh.public.customers, wh.public.orders" in text
    assert "  join: c.id = o.customer_id" in text and "  keeps: o.status = 'delivered'" in text
    assert "sum(o.total_amount) AS revenue" in text
    assert "refunds" not in text  # only tables the code reads


def test_context_needs_fons_link(make_repo, run_script, tmp_path):
    repo, out = make_repo({"sql/revenue.sql": SQL}), tmp_path / "out"
    for script, args in (("scan.py", (repo, "--out", out)), ("imports.py", ("--out", out))):
        assert run_script(script, *args).returncode == 0
    done = run_script("fons_context.py", "--out", out)
    assert done.returncode != 0 and "fons.json is missing" in done.stderr


RULE = ("NOT (u.provider = 'google' AND (julianday(u.last_active_at) - julianday(u.created_at)) * 1440 < 15 "
        "AND julianday('now') - julianday(u.created_at) >= 1 "
        "AND NOT EXISTS (SELECT 1 FROM orders t WHERE t.customer_id = u.id AND t.status = 'delivered'))")
SHARED = {  # two models keep the same long rule, one of them inside `id IN (SELECT ...)`
    "sql/real.sql": f"CREATE TABLE mart.real_users AS\nSELECT u.id FROM users u WHERE {RULE};\n",
    "sql/orders.sql": ("CREATE TABLE mart.real_orders AS\nSELECT o.id, o.total_amount FROM orders o\n"
                       f"WHERE o.customer_id IN (SELECT u.id FROM users u WHERE {RULE});\n"),
}


def test_long_shared_rule_is_written_once_in_full(make_repo, run_script, tmp_path):
    repo, out = make_repo(SHARED), tmp_path / "out"
    for script, args in (("scan.py", (repo, "--out", out)), ("imports.py", ("--out", out))):
        assert run_script(script, *args).returncode == 0
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps({"version": 1, "sources": [
        {"name": "app", "kind": "sqlite", "remote": False, "schema": "main",
         "tables": ["main.users", "main.orders"]}]}), encoding="utf-8")
    assert run_script("fons_link.py", "--out", out, "--catalog", catalog).returncode == 0
    assert run_script("fons_context.py", "--out", out).returncode == 0
    text = json.loads((out / "fons-context.json").read_text(encoding="utf-8"))["text"]
    assert len(RULE) > 200 and text.count(RULE) == 1  # whole, not cut at 200 characters, and once
    assert f"  R1: {RULE}" in text
    assert "keeps: rule R1" in text  # mart.real_users
    assert "keeps: o.customer_id IN (SELECT u.id FROM users u WHERE (rule R1))" in text


REPEAT = """-- Repeat buyer: at least three delivered orders.
CREATE TABLE mart.repeat_buyers AS
SELECT o.customer_id, count(*) AS orders
FROM orders o
WHERE o.status = 'delivered' -- returns do not count
GROUP BY o.customer_id
HAVING count(*) >= 3;
SELECT 1 AS later; -- a later statement's comment stays with it
"""


def _context(make_repo, run_script, tmp_path, files):
    repo, out = make_repo(files), tmp_path / "out"
    for script, args in (("scan.py", (repo, "--out", out)), ("imports.py", ("--out", out))):
        assert run_script(script, *args).returncode == 0
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps(CATALOG), encoding="utf-8")
    assert run_script("fons_link.py", "--out", out, "--catalog", catalog).returncode == 0
    done = run_script("fons_context.py", "--out", out)
    assert done.returncode == 0, done.stderr
    return json.loads((out / "fons-context.json").read_text(encoding="utf-8"))


def test_having_and_comments_are_kept(make_repo, run_script, tmp_path):
    doc = _context(make_repo, run_script, tmp_path, {"sql/repeat.sql": REPEAT})
    text = doc["text"]
    assert "  keeps: count(*) >= 3" in text  # HAVING reads no source column, so lineage has no edge for it
    assert "  note: Repeat buyer: at least three delivered orders. returns do not count" in text
    assert "later statement" not in text
    assert [b["name"] for b in doc["blocks"]] == ["mart.repeat_buyers"]
    assert "count(*) >= 3" in doc["blocks"][0]["text"]


def test_many_tables_name_all_and_keep_each_definition(make_repo, run_script, tmp_path):
    files = {"sql/repeat.sql": REPEAT}
    for i in range(120):
        files[f"sql/m{i:03d}.sql"] = (f"CREATE TABLE mart.filler_{i:03d} AS\nSELECT o.channel, count(*) AS n\n"
                                      f"FROM orders o WHERE o.status = 's{i}' GROUP BY 1;\n")
    doc = _context(make_repo, run_script, tmp_path, files)
    text = doc["text"]
    assert len(text) <= 4000
    assert "left out for length" not in text
    assert "call definitions" in text and "defines 121 tables" in text
    assert "mart.repeat_buyers" not in text and len(text) < 300  # sent with every request: one line
    assert len(doc["blocks"]) == 121
    repeat = next(b for b in doc["blocks"] if b["name"] == "mart.repeat_buyers")
    assert "count(*) >= 3" in repeat["text"] and repeat["reads"] == ["wh.public.orders"]


def test_a_comment_that_restates_the_sql_is_left_out(make_repo, run_script, tmp_path):
    sql = ("-- orders daily for the stg layer.\nCREATE TABLE stg.stg_orders_daily AS\n"
           "SELECT o.channel, count(*) AS orders FROM orders o GROUP BY 1;\n")
    doc = _context(make_repo, run_script, tmp_path, {"sql/a.sql": sql, "sql/repeat.sql": REPEAT})
    assert "note: orders daily" not in doc["text"]
    assert "note: Repeat buyer" in doc["text"]
