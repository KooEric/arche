"""The map's part and file paths (walkFiles in map-template.html) list the same files the PR comment's impact list does.

The walk is cut out of the template between its markers and run with Node on the atlas's file links;
walking towards the files that use a seed must give `changes._dependents` on the same graph.json.
Node is not part of the skill; the test is skipped where it is not installed, and runs in CI."""
import json
import shutil
import subprocess

import pytest

from arche_lib.changes import _dependents, _reverse_imports
from conftest import SCRIPTS_DIR

TEMPLATE = SCRIPTS_DIR.parent / "assets" / "map-template.html"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")

RUNNER = """
const links = JSON.parse(process.argv[1]), seeds = JSON.parse(process.argv[2]), deps = process.argv[3] === 'deps';
const found = walkFiles(links, seeds, deps);
console.log(JSON.stringify([...found].map(([file, entry]) => [file, entry.depth, entry.status]).sort((a, b) => a[0] - b[0])));
"""

# An import chain with a cycle, a SQL table read, an import someone only inferred, and a file reached
# through a guessed path reference whose own importers must not be pulled in.
REPO = {
    "app/core.py": "def run():\n    return 1\n",
    "app/service.py": "from app import core\n",
    "app/api.py": "from app import service\nfrom app import helpers\n",
    "app/helpers.py": "from app import api\n",
    "app/cli.py": "from app import api\n",
    "conf/settings.yaml": "name: demo\n",
    "app/config.py": 'PATH = "conf/settings.yaml"\n',
    "app/main.py": "from app import config\n",
    "sql/stage.sql": "CREATE TABLE stage.orders AS SELECT id FROM raw.orders;\n",
    "sql/mart.sql": "CREATE TABLE mart.daily AS SELECT count(*) AS n FROM stage.orders;\n",
}


def _walk_js(links, seeds, deps=False):
    text = TEMPLATE.read_text(encoding="utf-8")
    code = text.split("// arche:reach begin", 1)[1].split("// arche:reach end", 1)[0]
    out = subprocess.run([NODE, "-e", code + RUNNER, json.dumps(links), json.dumps(seeds), "deps" if deps else "impact"],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)




@needs_node
def test_the_map_impact_walk_lists_what_the_pr_comment_lists(make_repo, run_script, tmp_path):
    out = tmp_path / "out"
    assert run_script("arche.py", make_repo(REPO), "--out", out).returncode == 0
    atlas = json.loads((out / "atlas.json").read_text())
    graph = json.loads((out / "graph.json").read_text())
    paths = [item["path"] for item in atlas["files"]]
    reverse = _reverse_imports(graph)
    statuses = {link[2] for link in atlas["file_links"]}
    assert {"verified", "inferred"} <= statuses, statuses
    for seed in paths:
        found = _walk_js(atlas["file_links"], [paths.index(seed)])
        assert sorted(paths[item[0]] for item in found) == _dependents(reverse, seed), seed
    # The guessed reference reaches config.py but stops there: main.py imports config.py and is not listed.
    listed = {paths[item[0]] for item in _walk_js(atlas["file_links"], [paths.index("conf/settings.yaml")])}
    assert "app/config.py" in listed and "app/main.py" not in listed


@needs_node
def test_dependencies_walk_the_other_way_with_depth_and_weakest_status(make_repo, run_script, tmp_path):
    out = tmp_path / "out"
    assert run_script("arche.py", make_repo(REPO), "--out", out).returncode == 0
    atlas = json.loads((out / "atlas.json").read_text())
    paths = [item["path"] for item in atlas["files"]]
    found = {paths[item[0]]: (item[1], item[2]) for item in _walk_js(atlas["file_links"], [paths.index("app/cli.py")], deps=True)}
    assert set(found) == {"app/api.py", "app/service.py", "app/helpers.py", "app/core.py"}
    assert found["app/api.py"][0] == 1 and found["app/core.py"][0] == 3
    sql = {paths[item[0]] for item in _walk_js(atlas["file_links"], [paths.index("sql/mart.sql")], deps=True)}
    assert sql == {"sql/stage.sql"}


@needs_node
def test_cited_links_and_seeds_are_not_listed():
    links = [[0, 1, "verified", 1, {"kinds": {"import": 1}}], [1, 2, "cited", 1, {"kinds": {"cited": 1}}], [2, 0, "verified", 1, {"kinds": {"import": 1}}]]
    assert _walk_js(links, [0]) == [[2, 1, 2]]
    assert _walk_js(links, [0, 1]) == [[2, 1, 2]]
