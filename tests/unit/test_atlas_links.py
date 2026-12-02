import json
import re

import pytest

from arche_lib.atlas import build_atlas
from arche_lib.errors import IntegrityError
from test_atlas import _inputs

LOADER = "export const f = (n: string) => import(`./p/${n}`);\n"


def _doc(links=None):
    base = {"version": 1, "parts": [{"id": "all", "label": "All", "kind": "library", "summary": "s", "paths": ["app", "api", "tools"]}]}
    return {**base, "links": links} if links is not None else base


def _link(gap, source, targets, **extra):
    item = {"from": source, "to": targets, "evidence": {"path": "app/main.py", "start_line": 1}, **extra}
    return {"gap": gap, **item} if gap else item


def _route(gap, method, path):
    return {"gap": gap, "route": {"method": method, "path": path}, "evidence": {"path": "app/main.py", "start_line": 1}}


def _close(gap, outcome, note="decided at run time"):
    return {"gap": gap, "outcome": outcome, "note": note}


def _gaps(*ids, kinds=None):
    kinds = kinds or {}
    items = [{"id": i, "kind": kinds.get(i, "edge"), "edge_kind": "IMPORTS"} for i in ids]
    return {"gaps_version": 1, "total": len(items), "listed": len(items), "truncated": False, "gaps": items}


def test_link_answer_adds_cited_file_links_and_answers_the_gap():
    atlas = build_atlas(*_inputs(), _doc([_link("g-1", "app/main.py", ["app/view.py", "tools/run.py"])]), gaps=_gaps("g-1", "g-2"))
    cited = [l for l in atlas["file_links"] if l[2] == "cited"]
    assert len(cited) == 2
    assert atlas["gaps"]["answered"] == 1 and atlas["gaps"]["open"] == 1
    assert not any(l["status"] == "cited" and l.get("kind") == "IMPORTS" for l in atlas["links"])
    answered = next(i for i in atlas["gaps"]["items"] if i["id"] == "g-1")["answer"]
    assert answered["kind"] == "IMPORTS" and answered["to"] == ["app/view.py", "tools/run.py"]


def test_answer_on_a_pair_with_a_verified_edge_keeps_both_and_scan_counts():
    before = build_atlas(*_inputs(), _doc(), gaps=_gaps())
    after = build_atlas(*_inputs(), _doc([_link(None, "app/main.py", ["api/server.py"])]), gaps=_gaps())
    verified = lambda a: [l for l in a["file_links"] if l[2] == "verified"]
    assert verified(before) == verified(after)
    assert any(l[2] == "cited" for l in after["file_links"]) and after["gaps"]["extra_links"] == 1


def test_route_and_close_answers_set_states():
    atlas = build_atlas(*_inputs(), _doc([_route("g-r", "get", "/health"), _close("g-c", "runtime_only")]),
                        gaps=_gaps("g-r", "g-c", kinds={"g-r": "route_line"}))
    assert {i["id"]: i["state"] for i in atlas["gaps"]["items"]} == {"g-r": "answered", "g-c": "closed"}
    assert atlas["routes"] == build_atlas(*_inputs(), _doc(), gaps=_gaps())["routes"]
    assert atlas["gaps"]["items"][0]["answer"]["route"] == {"method": "GET", "path": "/health"}


@pytest.mark.parametrize("bad, message", [
    ({"to": ["nope.py"]}, "links[0].to[0]"), ({"to": []}, "links[0].to"), ({"evidence": None}, "links[0].evidence"),
    ({"outcome": "maybe", "note": "x"}, "links[0].outcome"), ({"outcome": "external"}, "links[0].note"),
    ({"kind": "USES"}, "links[0].kind"), ({"note": "x" * 501}, "links[0].note"), ({"from": "nope.py"}, "links[0].from")])
def test_link_errors_name_the_field(bad, message):
    with pytest.raises(IntegrityError, match=re.escape(message)):
        build_atlas(*_inputs(), _doc([{**_link("g-1", "app/main.py", ["app/view.py"]), **bad}]), gaps=_gaps("g-1"))


def test_two_answers_for_one_gap_is_an_error():
    links = [_link("g-1", "app/main.py", ["app/view.py"]), _close("g-1", "unknown")]
    with pytest.raises(IntegrityError, match=re.escape("links[1].gap")):
        build_atlas(*_inputs(), _doc(links), gaps=_gaps("g-1"))


def test_not_route_on_an_edge_gap_is_an_error():
    with pytest.raises(IntegrityError, match=re.escape("links[0].outcome")):
        build_atlas(*_inputs(), _doc([_close("g-1", "not_route")]), gaps=_gaps("g-1"))
    atlas = build_atlas(*_inputs(), _doc([_close("g-1", "not_route")]), gaps=_gaps("g-1", kinds={"g-1": "route_line"}))
    assert atlas["gaps"]["closed"] == 1


def test_route_answer_on_a_non_route_gap_is_an_error():
    with pytest.raises(IntegrityError, match=re.escape("links[0].route")):
        build_atlas(*_inputs(), _doc([_route("g-1", "GET", "/x")]), gaps=_gaps("g-1"))
    atlas = build_atlas(*_inputs(), _doc([_route("g-1", "GET", "/x")]), gaps=_gaps("g-1", kinds={"g-1": "route_line"}))
    assert atlas["gaps"]["answered"] == 1
    build_atlas(*_inputs(), _doc([_route("g-zzz", "GET", "/x")]), gaps=_gaps("g-1"))


def test_default_kind_comes_from_the_gap():
    gaps = _gaps("g-h", kinds={"g-h": "http"})
    atlas = build_atlas(*_inputs(), _doc([_link("g-h", "app/main.py", ["api/server.py"])]), gaps=gaps)
    assert atlas["gaps"]["items"][0]["answer"]["kind"] == "HTTP"


def test_answer_to_an_unknown_gap_warns_and_still_draws():
    atlas = build_atlas(*_inputs(), _doc([_link("g-zzz", "app/main.py", ["app/view.py"])]), gaps=_gaps("g-1"))
    assert atlas["gaps"]["unknown_answers"] == 1 and any("g-zzz" in w for w in atlas["warnings"])
    assert any(l[2] == "cited" for l in atlas["file_links"])


def test_without_gaps_there_are_no_states_and_links_still_draw():
    atlas = build_atlas(*_inputs(), _doc([_link(None, "app/main.py", ["app/view.py"])]))
    assert atlas["gaps"] is None and any(l[2] == "cited" for l in atlas["file_links"])


def test_without_gaps_json_map_py_warns_once_and_keeps_old_maps(make_repo, run_script, tmp_path):
    repo, out = make_repo({"src/loader.ts": LOADER}), tmp_path / "out"
    assert run_script("arche.py", repo, "--out", out).returncode == 0
    (out / "gaps.json").unlink()
    done = run_script("map.py", "--out", out)
    assert done.returncode == 0, done.stderr
    summary = json.loads(done.stdout)
    assert summary["gaps_open"] is None and sum("gaps.json" in w for w in summary["warnings"]) == 1


def test_map_py_reports_counts_and_lock_records_gap_ids(make_repo, run_script, tmp_path):
    repo, out = make_repo({"src/loader.ts": LOADER}), tmp_path / "out"
    assert run_script("arche.py", repo, "--out", out).returncode == 0
    gap = json.loads((out / "gaps.json").read_text())["gaps"][0]["id"]
    (out / "map.json").write_text(json.dumps({**_doc([_close(gap, "runtime_only")]), "parts": [{"id": "all", "label": "All", "kind": "library", "summary": "s", "paths": ["src"]}]}))
    done = run_script("map.py", "--out", out)
    assert done.returncode == 0, done.stderr
    summary = json.loads(done.stdout)
    assert (summary["gaps_open"], summary["gaps_answered"], summary["gaps_closed"]) == (0, 0, 1)
    assert json.loads((out / "map.lock.json").read_text())["gaps"] == [gap]


def test_no_gaps_repo_has_zero_open_and_no_warning(make_repo, run_script, tmp_path):
    repo, out = make_repo({"a.py": "import b\n", "b.py": "pass\n"}), tmp_path / "out"
    done = run_script("arche.py", repo, "--out", out)
    assert done.returncode == 0, done.stderr
    summary = json.loads(done.stdout)
    assert summary["gaps"] == {"open": 0, "answered": 0, "closed": 0}
    assert not any("gaps.json" in w for w in summary["map_warnings"])
