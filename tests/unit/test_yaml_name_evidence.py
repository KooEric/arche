"""A bare YAML file name reaches same-named files in other folders only with evidence of a read.

A constant such as `_ACTION_FILES = ("action.yml",)` is a pattern for recognising
files, not a file read. Linking it to every `action.yml` in the repository made a
PR that touched `action.yml` report every importer of the pattern's module as
impact (51 files on Arche itself)."""
from arche_lib.changes import _dependents, _reverse_imports
from test_yaml_config import _graph

IMPORTERS = {f"pkg/use_{i}.py": "from pkg import schemas\n" for i in range(6)}


def _yaml_name_edges(sources):
    return sorted((e["from"][5:], e["to"][5:]) for e in _graph(sources)["edges"]
                  if e.get("via") == "python:yaml_name")


def test_a_tuple_of_marker_names_does_not_link_to_files_elsewhere():
    sources = {
        "pkg/__init__.py": "",
        "pkg/schemas.py": '_ACTION_FILES = ("action.yml", "action.yaml")\n'
                          "def is_action(path):\n    return path.rsplit('/', 1)[-1] in _ACTION_FILES\n",
        "action.yml": "name: demo\nruns:\n  using: composite\n",
        **IMPORTERS,
    }

    assert _yaml_name_edges(sources) == []
    assert _dependents(_reverse_imports(_graph(sources)), "action.yml") == []


def test_dict_keys_call_arguments_and_comparisons_stay_in_their_own_folder():
    sources = {
        "tests/test_dbt.py": 'FILES = {"dbt_project.yml": "name: shop\\n"}\n'
                             'project = yaml_config.extract("dbt_project.yml", "name: x\\n")\n',
        "lib/dart.py": 'PUBSPEC_NAME = "pubspec.yaml"\n'
                       "def find(paths):\n    return [p for p in paths if p.endswith('/' + PUBSPEC_NAME) or p == PUBSPEC_NAME]\n",
        "lib/markers.py": 'c.ref(item, "packages.local", value, "dir", markers=("dbt_project.yml",))\n',
        "fixtures/dbt/dbt_project.yml": "name: shop\n",
        "fixtures/dart/pubspec.yaml": "name: app\n",
    }

    assert _yaml_name_edges(sources) == []


def test_a_name_joined_to_a_folder_still_reaches_the_file_elsewhere():
    sources = {
        "tests/unit/test_action.py": "ACTION = (REPO_ROOT / 'action.yml').read_text()\n",
        "action.yml": "name: demo\n",
    }

    assert _yaml_name_edges(sources) == [("tests/unit/test_action.py", "action.yml")]


def test_a_named_constant_used_in_a_path_still_reaches_the_file_elsewhere():
    sources = {
        "common/loader.py": "import yaml\nCONF = 'dag_config.yaml'\n"
                            "def load(d):\n    return yaml.safe_load(open(d / CONF))\n",
        "dags/a/dag_config.yaml": "dag_id: a\n",
    }

    assert _yaml_name_edges(sources) == [("common/loader.py", "dags/a/dag_config.yaml")]


def test_a_marker_name_next_to_the_file_keeps_the_same_folder_link():
    sources = {
        "tool/check.py": 'NAMES = ("config.yaml",)\n',
        "tool/config.yaml": "x: 1\n",
        "other/config.yaml": "x: 2\n",
    }

    assert _yaml_name_edges(sources) == [("tool/check.py", "tool/config.yaml")]


V, I = "verified", "inferred"


def test_impact_lists_a_file_reached_by_an_inferred_reference_but_does_not_walk_past_it():
    reverse = {
        "conf.yaml": {("loader.py", "REFERENCES", I)},
        "loader.py": {("dag.py", "IMPORTS", V)},
        "dag.py": {("main.py", "IMPORTS", V)},
        "lib.py": {("loader.py", "IMPORTS", V)},
        "a.sql": {("b.sql", "READS", I)},
        "b.sql": {("c.sql", "READS", V)},
    }

    assert _dependents(reverse, "conf.yaml") == ["loader.py"]
    assert _dependents(reverse, "a.sql") == ["b.sql"]
    assert _dependents(reverse, "lib.py") == ["dag.py", "loader.py", "main.py"]
    assert _dependents(reverse, "loader.py") == ["dag.py", "main.py"]


def test_inferred_imports_are_still_followed_transitively():
    # `from arche_lib import x` resolved by unique module name: the import is real.
    reverse = {
        "lib/x.py": {("scripts/run.py", "IMPORTS", I)},
        "scripts/run.py": {("scripts/cli.py", "IMPORTS", I)},
    }

    assert _dependents(reverse, "lib/x.py") == ["scripts/cli.py", "scripts/run.py"]


def test_a_verified_path_wins_over_an_inferred_reference_to_the_same_file():
    reverse = {
        "a.py": {("b.py", "REFERENCES", I), ("c.py", "IMPORTS", V)},
        "c.py": {("b.py", "IMPORTS", V)},
        "b.py": {("d.py", "IMPORTS", V)},
    }

    assert _dependents(reverse, "a.py") == ["b.py", "c.py", "d.py"]
