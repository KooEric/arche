"""fons_link.py: tables named in SQL linked to the user's fons sources, from a saved catalog or a fons executable."""
import json
import os
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/arche/scripts"))
from arche_lib import fons

CATALOG = {"version": 1, "sources": [
    {"name": "wh", "kind": "redshift", "remote": True, "schema": "public",
     "tables": ["acc.ledger", "public.users", "prod_marts.orders"]},
    {"name": "lake", "kind": "trino", "remote": True, "catalog": "hive", "schema": "raw", "tables": ["raw.events"]},
    {"name": "events", "kind": "files", "tables": ["events"]},
    {"name": "down", "kind": "postgres", "tables": [], "error": "connection refused"},
]}


def test_link_statuses():
    linked = fons.link(["acc.ledger", "users", "hive.raw.events", "other.raw.events", "{}_marts.orders", "mart.revenue"], CATALOG)
    got = {(item["table"], item["source"]): (item["status"], item["command"]) for item in linked["links"]}
    assert got[("acc.ledger", "wh")] == ("verified", "fons peek wh.acc.ledger")
    assert got[("users", "wh")] == ("verified", "fons peek wh.public.users")
    assert got[("hive.raw.events", "lake")][0] == "verified"
    assert got[("other.raw.events", "lake")][0] == "inferred"
    assert got[("{}_marts.orders", "wh")] == ("inferred", "fons peek wh.prod_marts.orders")
    assert got[("hive.raw.events", "events")] == ("inferred", "fons peek events")
    assert linked["tables_without_source"] == ["mart.revenue"]
    assert fons.schemas_named(["acc.ledger", "users", "{}_marts.orders", "hive.raw.events"]) == ["acc", "raw"]


def _repo(make_repo):
    return make_repo({
        "sql/load.sql": "INSERT INTO acc.ledger SELECT * FROM raw.events;\n",
        "sql/mart.sql": "CREATE TABLE mart.revenue AS SELECT * FROM acc.ledger;\n",
    })


def _imports(run_script, repo, out):
    for script, args in (("scan.py", (repo, "--out", out)), ("imports.py", ("--out", out))):
        done = run_script(script, *args)
        assert done.returncode == 0, done.stderr


def test_saved_catalog_and_report(make_repo, run_script, tmp_path):
    repo, out = _repo(make_repo), tmp_path / "out"
    _imports(run_script, repo, out)
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps(CATALOG), encoding="utf-8")

    done = run_script("fons_link.py", "--out", out, "--catalog", catalog)

    assert done.returncode == 0, done.stderr
    summary = json.loads(done.stdout)
    assert (summary["tables"], summary["linked_tables"], summary["tables_without_source"], summary["sources_with_errors"]) == (3, 2, 1, 1)
    doc = json.loads((out / "fons.json").read_text(encoding="utf-8"))
    assert doc["sources"][0] == {"name": "wh", "kind": "redshift", "tables": 3}
    assert "public.users" not in json.dumps(doc)  # counts only, not every name a source holds
    rendered = run_script("render.py", "--out", out, "--lang", "ko")
    assert rendered.returncode == 0, rendered.stderr
    html = (out / "report.html").read_text(encoding="utf-8")
    assert "fons 소스" in html and "fons peek wh.acc.ledger" in html and "mart.revenue" in html


def test_runs_fons_and_passes_schemas(make_repo, run_script, tmp_path):
    repo, out = _repo(make_repo), tmp_path / "out"
    _imports(run_script, repo, out)
    fake = tmp_path / "fons"
    log = tmp_path / "args.txt"
    fake.write_text("#!/bin/sh\n" f'echo "$@" > "{log}"\n' f"cat <<'EOF'\n{json.dumps(CATALOG)}\nEOF\nexit 1\n", encoding="utf-8")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)

    done = run_script("fons_link.py", "--out", out, "--fons", fake)

    assert done.returncode == 0, done.stderr
    assert log.read_text().split() == ["catalog", "--json", "--schema", "acc", "--schema", "mart", "--schema", "raw"]
    assert json.loads(done.stdout)["linked_tables"] == 2


def test_bad_catalog_and_missing_fons(make_repo, run_script, tmp_path):
    repo, out = _repo(make_repo), tmp_path / "out"
    _imports(run_script, repo, out)
    bad = tmp_path / "bad.json"
    bad.write_text('{"version": 2, "sources": []}', encoding="utf-8")
    done = run_script("fons_link.py", "--out", out, "--catalog", bad)
    assert done.returncode != 0 and "fons catalog" in done.stderr
    missing = run_script("fons_link.py", "--out", out, env={"PATH": str(tmp_path / "empty")})
    assert missing.returncode != 0 and "not on PATH" in missing.stderr
    assert not (out / "fons.json").exists()


def test_arche_with_fons_catalog_and_without(make_repo, run_script, tmp_path):
    repo, out = _repo(make_repo), tmp_path / "out"
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps(CATALOG), encoding="utf-8")
    done = run_script("arche.py", repo, "--out", out, "--fons-catalog", catalog)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["fons"]["linked_tables"] == 2
    again = run_script("arche.py", repo, "--out", out)
    assert again.returncode == 0, again.stderr
    assert not (out / "fons.json").exists() and "fons peek" not in (out / "report.html").read_text(encoding="utf-8")
