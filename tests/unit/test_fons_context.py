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
