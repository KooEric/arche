"""The map's column walk (JavaScript in map-template.html) lights the same columns the PR comment counts.

The walk is cut out of the template between its markers and run with Node on the block columnmap.py
embeds; its result must equal `column_impact.downstream` on the same columns.json. Node is not part of
the skill; the test is skipped where it is not installed, and runs in CI."""
import json
import shutil
import subprocess

import pytest

from arche_lib.column_impact import downstream
from arche_lib.columnmap import column_block
from conftest import SCRIPTS_DIR

TEMPLATE = SCRIPTS_DIR.parent / "assets" / "map-template.html"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")

RUNNER = """
const C = JSON.parse(process.argv[1]), seeds = JSON.parse(process.argv[2]), limit = Number(process.argv[3]), up = process.argv[4] === 'up';
const at = name => C.ids.indexOf(name);
const result = walkColumns(C, seeds.map(at).filter(i => i >= 0), limit, up);
const listing = (entries, name) => [...entries].sort((a, b) => (C.ids[a[0]] < C.ids[b[0]] ? -1 : 1)).map(([id, entry]) => {
  const item = {[name]: C.ids[id]};
  if (name === 'column') item.depth = entry.depth;
  item.kinds = [...entry.kinds].sort();
  item.status = ['unresolved', 'inferred', 'verified'][entry.status];
  item.files = [...new Set(entry.edges.filter(e => e[4] >= 0).map(e => C.files[e[4]]))].sort();
  return item;
});
console.log(JSON.stringify({affected: listing(result.affected, 'column'), used_by: listing(result.used_by, 'table'), truncated: result.truncated}));
"""


def _walk_js(block, seeds, limit=5000, upstream=False):
    text = TEMPLATE.read_text(encoding="utf-8")
    code = text.split("// arche:walk begin", 1)[1].split("// arche:walk end", 1)[0]
    out = subprocess.run([NODE, "-e", code + RUNNER, json.dumps(block), json.dumps(seeds), str(limit), "up" if upstream else "down"],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def _edge(source, target, kind="direct", status="verified", path="m.sql", line=1):
    return {"from": source, "to": target, "kind": kind, "status": status, "evidence": {"path": path, "line": line}}


# A diamond whose weak branch is reached first, a cycle, a usage edge, an edge with no evidence, and a seed in the middle.
EDGES = [
    _edge("col:raw.t.a", "col:s.t.a", status="inferred", path="s.sql"),
    _edge("col:s.t.a", "col:m.y.a", status="inferred", path="my.sql"),
    _edge("col:s.t.a", "col:m.x.a", path="mx.sql"),
    _edge("col:m.y.a", "col:m.z.a", path="mz.sql"),
    _edge("col:m.x.a", "col:m.z.a", "aggregate", path="mz.sql", line=3),
    _edge("col:m.z.a", "col:m.w.a", path="mw.sql"),
    _edge("col:m.w.a", "col:m.z.a", path="mz.sql"),
    _edge("col:m.x.a", "table:m.y", "filter", path="my.sql", line=4),
    _edge("col:m.x.a", "table:m.q", "direct", path="mq.sql"),
    {"from": "col:m.z.a", "to": "col:m.v.a", "kind": "transform", "status": "verified"},
]
FILES = ["mq.sql", "mw.sql", "mx.sql", "my.sql", "mz.sql", "s.sql"]


def _block(edges, files=FILES):
    block = column_block({"edges": edges, "columns": []}, files)
    block["files"] = files
    return block


@needs_node
@pytest.mark.parametrize("seeds", [["col:raw.t.a"], ["col:s.t.a"], ["col:m.y.a", "col:m.x.a"], ["col:m.z.a"], ["col:none"]])
def test_the_map_walk_matches_the_pr_comment_walk(seeds):
    assert _walk_js(_block(EDGES), seeds) == downstream(EDGES, seeds)


@needs_node
def test_the_map_walk_stops_at_the_same_limit():
    assert _walk_js(_block(EDGES), ["col:raw.t.a"], limit=3) == downstream(EDGES, ["col:raw.t.a"], limit=3)


@needs_node
def test_the_map_walk_matches_on_a_scanned_repository(make_repo, run_script, tmp_path):
    repo = make_repo({
        "staging/orders.sql": "CREATE TABLE stage.orders AS SELECT id, customer_id, CAST(amount AS DECIMAL(12,2)) AS amount "
                              "FROM raw.orders WHERE status <> 'test';\n",
        "marts/revenue.sql": "CREATE TABLE mart.revenue AS SELECT customer_id, sum(amount) AS revenue FROM stage.orders GROUP BY customer_id;\n",
        "marts/daily.sql": "CREATE TABLE mart.daily AS SELECT count(*) AS n, sum(amount) AS total FROM stage.orders;\n"})
    out = tmp_path / "out"
    assert run_script("arche.py", repo, "--out", out).returncode == 0
    doc = json.loads((out / "columns.json").read_text())
    files = [item["path"] for item in json.loads((out / "inventory.json").read_text())["files"]]
    block = _block(doc["edges"], files)
    for column in ("col:raw.orders.amount", "col:stage.orders.amount", "col:stage.orders.customer_id"):
        result = _walk_js(block, [column])
        assert result == downstream(doc["edges"], [column])
    assert {item["column"] for item in _walk_js(block, ["col:stage.orders.amount"])["affected"]} == {
        "col:mart.daily.total", "col:mart.revenue.revenue"}


@needs_node
def test_upstream_follows_value_edges_back_to_their_sources():
    result = _walk_js(_block(EDGES), ["col:m.z.a"], upstream=True)
    assert [(item["column"], item["status"]) for item in result["affected"]] == [
        ("col:m.w.a", "verified"), ("col:m.x.a", "verified"), ("col:m.y.a", "verified"),
        ("col:raw.t.a", "inferred"), ("col:s.t.a", "verified")]
    assert result["used_by"] == []


def test_the_block_keeps_only_what_the_map_needs():
    block = column_block({"edges": EDGES, "columns": [], "truncated": False}, FILES)
    assert set(block) == {"ids", "kinds", "exprs", "edges", "made", "truncated"}
    first = block["edges"][0]
    assert [block["ids"][first[0]], block["ids"][first[1]], block["kinds"][first[2]], first[3], FILES[first[4]], first[5], first[6]] == [
        "col:raw.t.a", "col:s.t.a", "direct", 1, "s.sql", 1, -1]
    assert block["edges"][-1][4] == -1 and block["edges"][-1][5] == 0


def test_a_column_graph_over_the_limit_is_left_out_and_said_so():
    assert column_block({"edges": EDGES, "columns": []}, FILES, limit=5) == {"too_large": True, "edges_total": len(EDGES), "limit": 5}
    assert column_block(None, FILES) is None


def test_long_expressions_are_cut_and_each_column_is_placed_at_the_file_that_makes_it():
    edges = [dict(_edge("col:a.t.x", "col:b.t.y", path="b.sql"), expression="x" * 500)]
    block = column_block({"edges": edges, "columns": [{"id": "col:b.t.y", "defined": {"path": "b.sql", "line": 1}, "known_from": ["sql_output"]}]},
                         ["a.sql", "b.sql"])
    assert block["exprs"] == ["x" * 200]
    assert block["made"] == [[block["ids"].index("col:b.t.y"), 1]]
