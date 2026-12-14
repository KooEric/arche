"""map.html carries the column graph for the path mode, opens on a change's columns, and the report links to it."""
import base64
import hashlib
import json
import re

from render import _column_seeds

SQL = {
    "staging/orders.sql": "CREATE TABLE stage.orders AS SELECT id, CAST(amount AS DECIMAL(12,2)) AS amount FROM raw.orders;\n",
    "marts/revenue.sql": "CREATE TABLE mart.revenue AS SELECT sum(amount) AS revenue FROM stage.orders;\n",
    "app/main.py": "pass\n",
}


def _map_data(out):
    html = (out / "map.html").read_text(encoding="utf-8")
    block = re.search(r'<script type="application/json" id="atlas">(.*?)</script>', html, re.S)[1]
    return html, json.loads(block.replace("\\u003c", "<"))


def _script_allowed(html):
    for tag in ("style", "script"):
        body = re.findall(f"<{tag}>(.*?)</{tag}>", html, re.S)
        assert len(body) == 1
        digest = base64.b64encode(hashlib.sha256(body[0].encode()).digest()).decode()
        assert f"{tag}-src 'sha256-{digest}'" in html


def test_a_scan_with_sql_puts_its_columns_on_the_map_and_links_the_report_to_them(make_repo, run_script, tmp_path):
    out = tmp_path / "out"
    assert run_script("arche.py", make_repo(SQL), "--out", out).returncode == 0
    html, data = _map_data(out)
    _script_allowed(html)
    assert "col:stage.orders.amount" in data["columns"]["ids"] and "column_seeds" not in data
    files = [item["path"] for item in data["files"]]
    made = {data["columns"]["ids"][column]: files[file] for column, file in data["columns"]["made"]}
    assert made["col:mart.revenue.revenue"] == "marts/revenue.sql"
    report = (out / "report.html").read_text(encoding="utf-8")
    assert 'href="map.html#col/stage.orders.amount/down"' in report


def test_a_scan_without_sql_has_no_column_block(make_repo, run_script, tmp_path):
    out = tmp_path / "out"
    assert run_script("arche.py", make_repo({"app/main.py": "pass\n"}), "--out", out).returncode == 0
    html, data = _map_data(out)
    _script_allowed(html)
    assert "columns" not in data


def test_after_a_compared_change_the_map_opens_on_the_columns_it_touches(make_repo, run_script, git_cmd, tmp_path):
    repo = make_repo(SQL)
    (repo / "marts" / "revenue.sql").write_text(
        "CREATE TABLE mart.revenue AS SELECT sum(amount * 1.1) AS revenue FROM stage.orders;\n", encoding="utf-8")
    git_cmd(repo, "commit", "-q", "-am", "change revenue")
    out = tmp_path / "out"
    assert run_script("arche.py", repo, "--out", out).returncode == 0
    assert run_script("changes.py", "--out", out, "--base", "HEAD~1", "--head", "HEAD").returncode == 0
    assert run_script("render.py", "--out", out).returncode == 0
    assert _map_data(out)[1]["column_seeds"] == ["col:mart.revenue.revenue"]


def test_removed_columns_are_not_map_seeds_because_the_map_shows_the_head_snapshot():
    changes = {"column_impact": {"seeds": [{"column": "col:a.t.x", "change": "removed"}, {"column": "col:a.t.y", "change": "added"},
                                           {"column": "col:a.t.z", "change": "file"}, {"change": "file"}, "junk"]}}
    assert _column_seeds(changes) == {"col:a.t.y", "col:a.t.z"}
    assert _column_seeds(None) == set() and _column_seeds({"column_impact": {}}) == set()


def test_the_map_text_for_column_paths_exists_in_both_languages():
    from arche_lib.mapview import _TEXT
    keys = [key for key in _TEXT if key.startswith("p_")]
    assert len(keys) >= 18
    for key in keys:
        english, korean = _TEXT[key]
        assert english and korean and ("{n}" in english) == ("{n}" in korean)
