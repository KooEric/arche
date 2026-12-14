"""A map drawn from folders says what the scan counted in each part, and what each line carries."""
import pytest

from arche_lib.atlas import build_atlas, is_test_path
from arche_lib.mapview import _TEXT
from test_graph_multilang import _graph


def _atlas(sources):
    graph = _graph(sources)
    inventory = {"files": [{"path": n["id"][5:], "status": "analyzed", "lines": n["lines"], "sha256": n["sha256"]}
                           for n in graph["nodes"] if n["type"] == "file"]}
    return build_atlas(inventory, graph)


SOURCES = {
    "staging/orders.sql": "CREATE TABLE stage.orders AS SELECT id, amount FROM raw.orders;\n",
    "marts/revenue.sql": "CREATE TABLE mart.revenue AS SELECT sum(amount) AS revenue FROM stage.orders;\n",
    "marts/daily.sql": "CREATE TABLE mart.daily AS SELECT sum(amount) AS total FROM stage.orders;\n",
    "tests/test_marts.py": "def test_x():\n    pass\n",
    "scripts/load.py": "pass\n",
    "deploy/jobs.yaml": "a: 1\n",
}


def test_folder_parts_get_a_kind_and_the_counts_the_scan_found():
    parts = {part["id"]: part for part in _atlas(SOURCES)["parts"]}

    assert {part_id: part["kind"] for part_id, part in parts.items()} == {
        "deploy": "config", "marts": "data", "scripts": "script", "staging": "data", "tests": "test"}
    marts = parts["marts"]["facts"]
    assert marts["langs"] == [["sql", 2]]
    assert (marts["writes"], marts["writes_shown"]) == (2, ["mart.daily", "mart.revenue"])
    # stage.orders is written inside the repository, so it is not an outside table.
    assert marts["reads_outside"] == 0
    staging = parts["staging"]["facts"]
    assert (staging["writes_shown"], staging["reads_outside_shown"]) == (["stage.orders"], ["raw.orders"])
    assert parts["tests"]["facts"]["tests"] == 1
    assert all(part["unnamed"] and part["summary"] == "" for part in parts.values())


def test_a_named_part_keeps_the_kind_its_author_gave():
    graph = _graph(SOURCES)
    inventory = {"files": [{"path": n["id"][5:], "status": "analyzed", "lines": n["lines"], "sha256": n["sha256"]}
                           for n in graph["nodes"] if n["type"] == "file"]}
    document = {"version": 1, "project": {"name": "demo"}, "parts": [
        {"id": "sql", "label": "SQL", "kind": "library", "paths": ["staging", "marts"]},
        {"id": "rest", "label": "Rest", "kind": "script", "summary": "s", "paths": ["tests", "scripts", "deploy"]}]}
    parts = {part["id"]: part for part in build_atlas(inventory, graph, document, {})["parts"]}
    assert parts["sql"]["kind"] == "library"
    assert parts["sql"]["facts"]["writes"] == 3


def test_file_links_say_which_kinds_they_count_and_which_tables_a_file_reads():
    atlas = _atlas(SOURCES)
    paths = [item["path"] for item in atlas["files"]]
    reads = {(paths[a], paths[b]): detail for a, b, status, count, detail in atlas["file_links"]}
    assert reads[("marts/revenue.sql", "staging/orders.sql")] == {"kinds": {"read": 1}, "tables": ["stage.orders"]}


@pytest.mark.parametrize("path, expected", [
    ("tests/unit/test_a.py", True), ("pkg/test_a.py", True), ("pkg/a_test.go", True), ("web/a.spec.ts", True),
    ("web/a.test.jsx", True), ("src/OrderTest.java", True), ("lib/a_test.dart", True),
    ("pkg/testing.py", False), ("pkg/contest.py", False), ("src/latest/a.py", False)])
def test_test_files_are_found_by_folder_or_name(path, expected):
    assert is_test_path(path) is expected


def test_every_new_map_text_has_both_languages_and_fills_its_numbers():
    for key in ("facts", "factsnote", "f_routes", "f_writes", "f_reads", "f_tests", "usedby_n", "tables_n", "table_1",
                "k_import", "k_read", "k_reference", "k_http", "k_package", "k_cited", "direction"):
        english, korean = _TEXT[key]
        assert english and korean
        assert ("{n}" in english) == ("{n}" in korean) and ("{x}" in english) == ("{x}" in korean)
