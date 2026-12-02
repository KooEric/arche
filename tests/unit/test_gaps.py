import json
from pathlib import Path

from arche_lib import gaps
from arche_lib.gaps import DEFAULT_HINT, HINTS, build_gaps, load_gaps

SKILL_DIR = Path(__file__).resolve().parent.parent.parent / "skills" / "arche"


def _file(path, lang="python"):
    return {"id": f"file:{path}", "type": "file", "lang": lang, "lines": 10}


def _graph(edges=(), http=(), nodes_lang=None, files=()):
    paths = {p: "python" for p in files}
    paths.update(nodes_lang or {})
    for e in edges:
        paths.setdefault(e["from"][5:], "python")
        if e["to"]:
            paths.setdefault(e["to"][5:], "python")
    return {"inventory_sha256": "abc", "repo": {"name": "r"},
            "nodes": [_file(p, lang) for p, lang in sorted(paths.items())],
            "edges": list(edges), "http_connections": list(http), "http_routes": []}


def _edge(src, line, quote, status, reason=None, to=None, kind="IMPORTS", spec="<dynamic>", **extra):
    edge = {"from": f"file:{src}", "to": to, "kind": kind, "status": status, "spec": spec,
            "evidence": {"path": src, "line": line, "quote": quote}}
    if reason:
        edge["reason"] = reason
    edge.update(extra)
    return edge


def _dyn(src, line, quote):
    return _edge(src, line, quote, "unresolved", "dynamic", dynamic=True)


def _unres(src, line, reason):
    return _edge(src, line, "q", "unresolved", reason, spec="./x")


def _ok(src, dst):
    return _edge(src, 1, "q", "verified", to=f"file:{dst}", spec="./x")


def _conn(path, line, reason):
    return {"status": "unresolved", "reason": reason, "candidates": [],
            "request": {"file": path, "line": line, "method": "POST", "path": "/orders/{}", "dynamic": True}}


def test_unresolved_edges_become_gaps_and_skip_reasons_do_not():
    doc = build_gaps(_graph(edges=[_dyn("src/loader.ts", 2, "return import(`./p/${n}`);"),
                                   _unres("src/a.ts", 1, reason="target_skipped"),
                                   _unres("src/a.ts", 2, reason="outside_root")]))
    assert [(g["kind"], g["reason"], g["path"], g["line"]) for g in doc["gaps"]] == [("edge", "dynamic", "src/loader.ts", 2)]
    assert doc["total"] == doc["listed"] == 1 and doc["truncated"] is False
    assert doc["by_kind"] == {"edge": 1, "http": 0, "route_line": 0}
    gap = doc["gaps"][0]
    assert gap["edge_kind"] == "IMPORTS" and gap["spec"] == "<dynamic>" and gap["candidates"] == []
    assert doc["inventory_sha256"] == "abc"


def test_unknown_reason_is_kept():
    assert build_gaps(_graph(edges=[_unres("a.py", 3, reason="brand_new")]))["gaps"][0]["hint"] == DEFAULT_HINT


def test_candidates_are_sorted_paths():
    edge = _edge("a.py", 1, "q", "unresolved", "ambiguous", spec="x",
                 candidates=["file:b/z.py", "file:b/a.py"])
    assert build_gaps(_graph(edges=[edge]))["gaps"][0]["candidates"] == ["b/a.py", "b/z.py"]


def test_http_external_host_is_skipped_and_others_kept():
    doc = build_gaps(_graph(http=[_conn("m.dart", 12, "external_host"), _conn("m.dart", 20, "no_literal_handler")]))
    assert [(g["kind"], g["line"], g["request"]["method"]) for g in doc["gaps"]] == [("http", 20, "POST")]
    assert doc["gaps"][0]["request"] == {"method": "POST", "path": "/orders/{}", "dynamic": True}


def test_http_quote_comes_from_reader():
    reader = {"m.dart": "a\nb\n  post(x);  \n"}.get
    doc = build_gaps(_graph(http=[_conn("m.dart", 3, "no_literal_handler")], files=["m.dart"]), reader)
    assert doc["gaps"][0]["quote"] == "post(x);"
    assert build_gaps(_graph(http=[_conn("m.dart", 3, "no_literal_handler")]))["gaps"][0]["quote"] == ""


def test_ids_ignore_line_numbers_and_split_repeated_lines():
    first = build_gaps(_graph(edges=[_dyn("x.ts", 2, "import(a)"), _dyn("x.ts", 5, "import(a)")]))
    moved = build_gaps(_graph(edges=[_dyn("x.ts", 4, "import(a)"), _dyn("x.ts", 9, "import(a)")]))
    ids = [g["id"] for g in first["gaps"]]
    assert len(set(ids)) == 2 and ids == [g["id"] for g in moved["gaps"]]
    assert all(i.startswith("g-") and len(i) == 14 for i in ids)


def test_weight_order_priority_cap_and_truncation(monkeypatch):
    monkeypatch.setattr(gaps, "MAX_GAPS", 3)
    monkeypatch.setattr(gaps, "PRIORITY", 2)
    edges = [_ok("a.ts", "hub.ts"), _ok("b.ts", "hub.ts"), _ok("hub.ts", "c.ts"), _ok("b.ts", "c.ts"),
             _dyn("hub.ts", 1, "i(h)"), _dyn("b.ts", 1, "i(b)"), _dyn("tests/x_test.ts", 1, "i(t)"),
             _dyn("d.ts", 1, "i(d)"), _dyn("e.ts", 1, "i(e)")]
    edges += [_ok("tests/x_test.ts", "hub.ts")]
    doc = build_gaps(_graph(edges=edges))
    assert doc["total"] == 5 and doc["listed"] == 3 and doc["truncated"] is True
    assert doc["by_kind"]["edge"] == 5
    assert [g["path"] for g in doc["gaps"]][0] == "hub.ts"
    assert doc["gaps"][0]["weight"] == 4
    assert [g["priority"] for g in doc["gaps"]] == [True, True, False]


def test_quote_is_cut_at_300_characters():
    assert len(build_gaps(_graph(edges=[_dyn("a.py", 1, "<x>" + "가" * 400)]))["gaps"][0]["quote"]) == 300


def test_route_lines_need_a_reader():
    graph = _graph(nodes_lang={"api/app.py": "python"})
    reader = {"api/app.py": "app = X()\n@app.get('/health')\ndef h(): pass\n"}.get
    assert build_gaps(graph)["by_kind"]["route_line"] == 0
    doc = build_gaps(graph, reader)
    assert [(g["kind"], g["line"], g["reason"], g["quote"]) for g in doc["gaps"]] == [
        ("route_line", 2, "route_line", "@app.get('/health')")]


def test_no_gaps_still_writes_a_document():
    assert build_gaps(_graph())["gaps"] == [] and build_gaps(_graph())["gaps_version"] == 1


def test_imports_writes_gaps_json_and_counts_it(make_repo, run_script, tmp_path):
    repo = make_repo({"src/loader.ts": "export const f = (n: string) => import(`./p/${n}`);\n"})
    out = tmp_path / "out"
    done = run_script("arche.py", repo, "--out", out)
    assert done.returncode == 0
    written = json.loads((out / "gaps.json").read_text())
    assert written["by_kind"]["edge"] == 1
    again = tmp_path / "again"
    run_script("arche.py", repo, "--out", again)
    assert (out / "gaps.json").read_bytes() == (again / "gaps.json").read_bytes()


def test_imports_summary_counts_gaps(make_repo, run_script, tmp_path):
    repo = make_repo({"src/loader.ts": "export const f = (n: string) => import(`./p/${n}`);\n"})
    out = tmp_path / "out"
    run_script("arche.py", repo, "--out", out)
    done = run_script("imports.py", "--out", out)
    assert json.loads(done.stdout)["gaps"] == {"total": 1, "edge": 1, "http": 0, "route_line": 0}


def test_load_gaps_rejects_missing_broken_and_foreign(tmp_path):
    graph = {"inventory_sha256": "abc"}
    warning = "gaps.json is missing or from another scan; run imports.py"
    assert load_gaps(tmp_path, graph) == (None, warning)
    (tmp_path / "gaps.json").write_text("{")
    assert load_gaps(tmp_path, graph) == (None, warning)
    (tmp_path / "gaps.json").write_text(json.dumps({"inventory_sha256": "other"}))
    assert load_gaps(tmp_path, graph) == (None, warning)
    (tmp_path / "gaps.json").write_text(json.dumps({"inventory_sha256": "abc", "gaps": []}))
    assert load_gaps(tmp_path, graph) == ({"inventory_sha256": "abc", "gaps": []}, None)


def test_test_files_get_weight_zero_and_no_priority():
    doc = build_gaps(_graph(edges=[_ok("tests/x_test.ts", "a.ts"), _dyn("tests/x_test.ts", 1, "i(t)")]))
    assert [(g["weight"], g["priority"]) for g in doc["gaps"]] == [(0, False)]


def test_every_hint_appears_in_answering_gaps_md():
    text = (SKILL_DIR / "references" / "answering-gaps.md").read_text(encoding="utf-8")
    assert all(f"`{reason}`" in text and hint in text for reason, hint in HINTS.items())
    assert DEFAULT_HINT in text


def test_skill_md_names_the_gap_step():
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert "gaps.json" in text and "references/answering-gaps.md" in text and "links_dropped" in text
