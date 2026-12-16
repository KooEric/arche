"""The PR comment's change map: the top-level parts a change touches, and the scan's links between them."""
from arche_lib import pr_comment as pc
from arche_lib.i18n import translator

ATLAS = {
    "parts": [
        {"id": "app", "label": "App", "parent": None}, {"id": "app:app/ui", "label": "ui/", "parent": "app"},
        {"id": "sql", "label": "Warehouse", "parent": None}, {"id": "reports", "label": "Reports", "parent": None},
        {"id": "docs", "label": "Docs", "parent": None}],
    "files": [
        {"path": "app/core.py", "part": "app"}, {"path": "app/ui/screen.py", "part": "app:app/ui"},
        {"path": "sql/stage.sql", "part": "sql"}, {"path": "reports/daily.py", "part": "reports"},
        {"path": "docs/x.md", "part": "docs"}, {"path": "loose.py", "part": None}],
    "links": [
        {"from": "app:app/ui", "to": "app", "status": "verified", "kind": "import", "count": 1},
        {"from": "reports", "to": "sql", "status": "verified", "kind": "read", "count": 1},
        {"from": "reports", "to": "app", "status": "inferred", "kind": "import", "count": 1},
        {"from": "docs", "to": "app", "status": "verified", "kind": "import", "count": 1}]}


def _changes(*items):
    return {"files": [{"path": path, "status": "modified", "impact": impact} for path, impact in items]}


def test_changed_and_dependent_parts_with_links_between_them():
    out = pc._change_map(_changes(("sql/stage.sql", ["reports/daily.py"]), ("app/core.py", ["app/ui/screen.py", "reports/daily.py"])),
                         ATLAS, translator("en"))
    text = "\n".join(out)
    assert "```mermaid" in text and "flowchart LR" in text
    # Both changed parts come first (thick), then the one that only depends on them; Docs is not involved.
    assert 'p1["App · 1 changed · 1 dependent"]' in text.replace("#183;", "·")
    assert "Warehouse" in text and "Reports" in text and "Docs" not in text
    assert "p3 --> p2" in text and "p3 -.-> p1" in text  # reports reads the warehouse, imports app (inferred)
    assert "class p1,p2 changed" in text


def test_one_part_or_no_atlas_means_no_map():
    assert pc._change_map(_changes(("app/core.py", ["app/ui/screen.py"])), ATLAS, translator("en")) == []
    assert pc._change_map(_changes(("sql/stage.sql", ["reports/daily.py"])), None, translator("en")) == []


def test_files_in_no_part_and_hostile_labels_stay_text():
    atlas = dict(ATLAS, parts=ATLAS["parts"] + [{"id": "evil", "label": 'x"] --> y[%%{init}', "parent": None}],
                 files=ATLAS["files"] + [{"path": "evil/a.py", "part": "evil"}])
    lines = pc._change_map(_changes(("evil/a.py", ["loose.py"])), atlas, translator("ko"))
    nodes = [line.strip() for line in lines if line.strip().startswith("p") and '["' in line]
    assert len(nodes) == 2 and any("부품 밖 파일" in line for line in nodes)
    for line in nodes:
        inner = line[line.index('["') + 2:-2]
        assert '"' not in inner and "]" not in inner and "%%" not in inner and line.endswith('"]')


def test_the_comment_carries_the_change_map_only_with_an_atlas():
    changes = dict(_changes(("sql/stage.sql", ["reports/daily.py"])), base="a" * 40, head="b" * 40)
    with_map = pc.build(changes, "ko", "1.0", atlas=ATLAS)
    assert "변경 지도" in with_map and "```mermaid" in with_map
    assert "변경 지도" not in pc.build(changes, "ko", "1.0")


def test_a_change_that_only_deletes_files_draws_no_empty_class_line():
    """The deleted file is in no part of the head map, so no box is thick; `class  changed` with no
    node would be a Mermaid syntax error and GitHub would show the error instead of the map."""
    changes = {"files": [{"path": "gone.py", "status": "deleted", "impact": ["app/core.py", "reports/daily.py"]}]}
    out = pc._change_map(changes, ATLAS, translator("en"))
    text = "\n".join(out)
    assert 'p1["App · 1 dependent"]' in text and 'p2["Reports · 1 dependent"]' in text
    assert "class " not in text and "classDef" not in text


def test_parts_the_scan_made_from_folders_get_their_map_names():
    atlas = {"parts": [{"id": "root", "label": ".", "parent": None, "unnamed": True},
                       {"id": "other", "label": "other folders", "parent": None, "unnamed": True},
                       {"id": "src", "label": "src", "parent": None, "unnamed": True}],
             "files": [{"path": "setup.py", "part": "root"}, {"path": "misc/a.py", "part": "other"}, {"path": "src/b.py", "part": "src"}],
             "links": []}
    changes = _changes(("src/b.py", ["setup.py", "misc/a.py"]))
    english = "\n".join(pc._change_map(changes, atlas, translator("en")))
    assert '["Root files · 1 dependent"]' in english and '["Other folders · 1 dependent"]' in english
    korean = "\n".join(pc._change_map(changes, atlas, translator("ko")))
    assert "루트 파일" in korean and "기타 폴더" in korean
    # A part an author named "." keeps its name.
    atlas["parts"][0]["unnamed"] = False
    assert '[". · 1 dependent"]' in "\n".join(pc._change_map(changes, atlas, translator("en")))
