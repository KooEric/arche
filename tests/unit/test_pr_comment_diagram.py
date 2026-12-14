"""The PR comment's Mermaid path diagram: what it draws, how much, and that hostile names stay text."""
import re

from arche_lib import pr_comment as pc

HOSTILE = [
    'x"] --> evil["',
    "%%{init: {'securityLevel': 'loose'}}%%",
    "a```b",
    "<img src=x onerror=alert(1)>",
    'click n1 "javascript:alert(1)"',
    "end",
    "line\nbreak|pipe#hash;semi",
    "매출[원]",
]


def _doc(columns, edges):
    return {"columns": [{"id": "col:" + table + "." + name, "table": table} for table, name in columns],
            "edges": [{"from": a, "to": b, "kind": kind, "status": status} for a, b, kind, status in edges]}


def _changes(seed, affected, used_by=()):
    return {"base": "a" * 40, "head": "b" * 40, "files": [{"path": "x.sql", "status": "modified", "impact": []}],
            "column_impact": {"available": True,
                              "seeds": [{"column": seed, "change": "redefined", "path": "x.sql"}],
                              "affected": [{"column": c, "depth": d, "status": "verified", "kinds": ["transform"], "files": []} for c, d in affected],
                              "used_by": [{"table": t, "kinds": ["join_key"], "status": "verified", "files": []} for t in used_by],
                              "affected_files": [], "affected_tables": [], "truncated": False}}


def _mermaid(text):
    found = re.search(r"```mermaid\n(.*?)\n```", text, re.S)
    return found[1] if found else None


def test_draws_one_box_per_table_with_solid_and_dashed_steps():
    doc = _doc([("stage.orders", "amount"), ("mart.revenue", "revenue"), ("mart.daily", "total")],
               [("col:stage.orders.amount", "col:mart.revenue.revenue", "aggregate", "verified"),
                ("col:stage.orders.amount", "col:mart.daily.total", "aggregate", "inferred"),
                ("col:stage.orders.amount", "table:mart.join", "join_key", "verified")])
    changes = _changes("col:stage.orders.amount", [("col:mart.revenue.revenue", 1), ("col:mart.daily.total", 1)], ["table:mart.join"])
    chart = _mermaid(pc.build(changes, "en", "1.10.0", columns=[doc]))
    assert chart.splitlines()[0] == "flowchart LR"
    assert 'subgraph s1["stage.orders"]' in chart and 'n1["amount"]' in chart
    # Reached columns come by depth, then name: mart.daily.total (inferred) is n2, mart.revenue.revenue n3.
    assert "n1 -.-> n2" in chart and "n1 --> n3" in chart
    assert 'n4[("mart.join")]' in chart and "n1 -->|join key| n4" in chart
    assert "class n1 seed" in chart


def test_no_columns_documents_or_no_edges_means_no_diagram():
    changes = _changes("col:t.a", [("col:t.b", 1)])
    assert _mermaid(pc.build(changes, "en", "1")) is None
    assert _mermaid(pc.build(changes, "en", "1", columns=[_doc([("t", "a"), ("t", "b")], [])])) is None


def test_caps_the_drawing_at_fifteen_names_and_says_so():
    names = ["col:t.c" + str(i) for i in range(30)]
    doc = _doc([("t", "c" + str(i)) for i in range(30)], [(names[0], name, "transform", "verified") for name in names[1:]])
    text = pc.build(_changes(names[0], [(name, 1) for name in names[1:]]), "en", "1", columns=[doc])
    chart = _mermaid(text)
    assert re.findall(r"\bn(\d+)\[", chart)[-1] == str(pc.DIAGRAM_NODES)
    assert "Showing 15 of 30 names" in text


def test_hostile_names_become_entities_and_cannot_leave_the_label():
    seed = "col:src." + HOSTILE[0]
    affected = ["col:dst." + name for name in HOSTILE[1:]]
    doc = {"columns": [{"id": seed, "table": "src"}] + [{"id": name, "table": "dst"} for name in affected],
           "edges": [{"from": seed, "to": name, "kind": "transform", "status": "verified"} for name in affected]}
    text = pc.build(_changes(seed, [(name, 1) for name in affected]), "en", "1", columns=[doc])
    chart = _mermaid(text)
    assert chart is not None and text.count("```mermaid") == 1 and "`" not in chart
    body = chart.splitlines()
    for line in body[1:]:
        # Every line is a known statement shape; labels hold no quote, bracket, pipe, backtick, % or <.
        assert re.fullmatch(r'\s*(subgraph s\d+\["[^"\[\]|`%<>]*"\]|end|n\d+\["[^"\[\]|`%<>]*"\]|n\d+ -(->|\.->) n\d+'
                            r'|classDef seed stroke-width:3px|class n\d+(,n\d+)* seed)', line), line
    assert "#34;" in chart and "#37;#37;" in chart and "#96;" in chart and "#60;img" in chart
    assert '["end"]' in chart and "매출#91;원#93;" in chart


def test_cli_can_leave_the_diagram_out(tmp_path):
    from arche_lib.jsonio import write_json
    import pr_comment as cli
    doc = _doc([("t", "a"), ("t", "b")], [("col:t.a", "col:t.b", "transform", "verified")])
    write_json(tmp_path / "changes.json", _changes("col:t.a", [("col:t.b", 1)]))
    write_json(tmp_path / "columns.json", doc)
    cli.main(["--out", str(tmp_path), "--output", str(tmp_path / "on.md")])
    cli.main(["--out", str(tmp_path), "--output", str(tmp_path / "off.md"), "--no-diagram"])
    assert "```mermaid" in (tmp_path / "on.md").read_text(encoding="utf-8")
    assert "```mermaid" not in (tmp_path / "off.md").read_text(encoding="utf-8")
