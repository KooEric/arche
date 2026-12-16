"""Hotspots: branch counting per language, the ranking, the fix task, Git change counts, and where they show."""
import json
import time

from arche_lib import hotspots as hs
from arche_lib import pr_comment as pc
from arche_lib.gitinfo import file_churn
from arche_lib.i18n import translator
from arche_lib.mapview import _TEXT


def test_python_branches_go_to_the_innermost_function():
    text = (
        "class K:\n"
        "    def m(self, a):\n"
        "        if a and b or c:\n"
        "            return [x for x in a if x if x > 1]\n"
        "        def inner():\n"
        "            while True:\n"
        "                pass\n"
        "        try:\n"
        "            pass\n"
        "        except E:\n"
        "            pass\n"
        "x = 1 if y else 2\n")
    total, functions = hs.complexity(text, "python")
    # if 1 + and/or 2 + comprehension conditions 2 + except 1 in m; while 1 in inner; the module-level conditional 1.
    assert total == 8
    assert functions == [("K.m", 2, 6), ("K.m.inner", 5, 1)]
    assert hs.complexity("def broken(:\n", "python") is None


def test_brace_languages_skip_comments_strings_and_keywords():
    ts = (
        "// if comment if\n"
        "export function load(a: string): number {\n"
        "  if (a && b) { return 1 } else if (c) { const s = \"if || for\"; }\n"
        "  const inner = async (x) => {\n"
        "    for (const y of x) { if (y) {} }\n"
        "  };\n"
        "}\n"
        "class A {\n"
        "  render(): void {\n"
        "    switch (k) { case 1: case 2: break; }\n"
        "    useEffect(() => { if (z) {} }, []);\n"
        "  }\n"
        "}\n")
    total, functions = hs.complexity(ts, "typescript")
    assert total == 8
    assert functions == [("load", 2, 3), ("inner", 4, 2), ("render", 9, 3)]
    go = ("package x\nfunc (s *S) Run(a int) (int, error) {\n\tif a > 0 || a < -1 { return 0, nil }\n"
          "\tfor i := range xs { switch i { case 1: } }\n\treturn 1, nil\n}\nfunc Plain() { if x {} }\n")
    assert hs.complexity(go, "go") == (5, [("Run", 2, 4), ("Plain", 7, 1)])
    kotlin = "class A {\n  fun go(y: Int): Int {\n    return when (y) { 1 -> 2 else -> if (y > 3) 1 else 0 }\n  }\n}\n"
    assert hs.complexity(kotlin, "kotlin") == (2, [("go", 2, 2)])
    assert hs.complexity("select case when a then 1 end", "sql") is None


def _branches(n, name="f"):
    return f"def {name}(a):\n" + "".join(f"    if a == {i}:\n        return {i}\n" for i in range(n))


def _graph(files, imports=()):
    nodes = [{"id": "file:" + path, "type": "file", "lang": lang, "lines": text.count("\n"), "sha256": sha}
             for path, (lang, text, sha) in files.items()]
    edges = [{"from": "file:" + a, "to": "file:" + b, "kind": "IMPORTS", "status": "verified",
              "evidence": {"path": a, "line": 1}} for a, b in imports]
    return {"nodes": nodes, "edges": edges}


def test_ranking_needs_complexity_merges_copies_and_finds_cycles():
    files = {
        "app/core.py": ("python", _branches(30), "c1"),
        "vendor_copy/core.py": ("python", _branches(30), "c1"),   # same content: one entry, the most changed path leads
        "app/busy.py": ("python", _branches(12), "b"),
        "app/plain.py": ("python", _branches(3), "p"),             # under MIN_BRANCHES: never ranked
        "app/a.py": ("python", _branches(15, "g"), "a"),
        "tests/test_core.py": ("python", _branches(40), "t"),     # tests are left out
        "app/notes.md": ("markdown", "", "m"),
    }
    imports = [("app/busy.py", "app/core.py"), ("app/a.py", "app/core.py"), ("app/core.py", "app/a.py"), ("app/plain.py", "app/core.py")]
    churn = {"app/core.py": 9, "vendor_copy/core.py": 1, "app/plain.py": 50, "app/busy.py": 2, "app/a.py": 1}
    texts = {path: text for path, (_, text, _) in files.items()}
    spots = hs.build_hotspots(_graph(files, imports), texts.get, churn, 40)
    assert [spot["path"] for spot in spots] == ["app/core.py", "app/a.py", "app/busy.py"]
    top = spots[0]
    assert top["copies"] == ["vendor_copy/core.py"] and top["branches"] == 30 and top["fan_in"] == 3 and top["fan_out"] == 1
    assert top["churn"] == 9 and top["churn_window"] == 40
    assert top["cycle"] == ["app/core.py", "app/a.py", "app/core.py"]
    assert top["functions"] == [{"name": "f", "line": 1, "branches": 30}]
    assert spots[2]["cycle"] is None
    # Without Git history the ranking uses complexity and coupling alone.
    alone = hs.build_hotspots(_graph(files, imports), texts.get)
    assert alone[0]["churn"] is None and alone[0]["path"] == "app/core.py"
    assert hs.build_hotspots(_graph({"x.py": ("python", _branches(2), "x")}), {"x.py": _branches(2)}.get) == []


def test_fix_task_names_the_reasons_the_importers_and_how_to_check():
    spot = {"rank": 1, "path": "app/core.py", "lines": 90, "branches": 30, "functions": [{"name": "f", "line": 1, "branches": 30}],
            "fan_in": 10, "fan_out": 1, "importers": [f"app/m{i}.py" for i in range(8)], "churn": 9, "churn_window": 40,
            "cycle": ["app/core.py", "app/a.py", "app/core.py"], "copies": ["vendor_copy/core.py"]}
    task = hs.fix_task(spot, translator("en"), "0123456789abcdef")
    assert task.startswith("Reduce the complexity of `app/core.py` without changing what it does.")
    assert "@ 0123456" in task and "`f` (line 1, 30)" in task and "changed in 9 of the last 40 commits" in task
    assert "`app/m7.py` and 2 more" in task and "in an import cycle: `app/core.py` → `app/a.py` → `app/core.py`" in task
    assert "4. If it fits the change, break the import cycle" in task and "5. Run the tests" in task
    assert "`vendor_copy/core.py`" in task.split("\n")[-1]
    korean = hs.fix_task(spot, translator("ko"), None)
    assert "`app/core.py`의 동작은 그대로 두고" in korean and "외 2개" in korean
    # Every sentence of the task is translated.
    for english in ("Why this file", "Steps:", "Keep every importer", "Run the tests", "These files have"):
        assert english not in korean
    plain = hs.fix_task({**spot, "cycle": None, "copies": [], "importers": [], "fan_in": 0, "churn": None}, translator("en"))
    assert "4. Run the tests" in plain and "Keep its callers working." in plain and "commits" not in plain


def test_file_churn_counts_commits_per_path_relative_to_the_scanned_folder(make_repo, git_cmd):
    root = make_repo({"sub/a.py": "1\n", "sub/b.py": "1\n", "top.py": "1\n"})
    for n in range(2):
        (root / "sub/a.py").write_text(f"{n + 2}\n")
        (root / "top.py").write_text(f"{n + 2}\n")
        git_cmd(root, "commit", "-qam", f"c{n}")
    head = git_cmd(root, "rev-parse", "HEAD").strip()
    counts, commits = file_churn(root, head)
    assert commits == 3 and counts == {"sub/a.py": 3, "sub/b.py": 1, "top.py": 3}
    counts, commits = file_churn(root / "sub", head)
    assert commits == 3 and counts == {"a.py": 3, "b.py": 1}
    assert file_churn(root, head, limit=1) == ({"sub/a.py": 1, "top.py": 1}, 1)


def test_file_churn_counts_paths_git_would_quote(make_repo, git_cmd):
    """Git quotes a name with non-ASCII letters ("\\355\\225\\234.py") unless names come NUL-separated."""
    root = make_repo({"core/한글 모듈.py": "1\n", "core/a`b.py": "1\n"})
    (root / "core/한글 모듈.py").write_text("2\n", encoding="utf-8")
    git_cmd(root, "commit", "-qam", "c1")
    head = git_cmd(root, "rev-parse", "HEAD").strip()
    assert file_churn(root, head) == ({"core/한글 모듈.py": 2, "core/a`b.py": 1}, 2)


def test_file_churn_leaves_out_the_commit_a_shallow_clone_was_cut_at(make_repo, git_cmd, tmp_path):
    """Git shows the commit where a shallow history ends as adding every file; that is not a change."""
    root = make_repo({"a.py": "1\n", "b.py": "1\n"})
    for n in range(2):
        (root / "a.py").write_text(f"{n + 2}\n")
        git_cmd(root, "commit", "-qam", f"c{n}")
    head = git_cmd(root, "rev-parse", "HEAD").strip()
    assert file_churn(root, head) == ({"a.py": 3, "b.py": 1}, 3)  # a full history counts its first commit
    two = tmp_path / "two"
    git_cmd(tmp_path, "clone", "-q", "--depth", "2", root.as_uri(), str(two))
    assert file_churn(two, head) == ({"a.py": 1}, 1)
    one = tmp_path / "one"
    git_cmd(tmp_path, "clone", "-q", "--depth", "1", root.as_uri(), str(one))
    assert file_churn(one, head) is None


def test_a_long_run_of_calls_without_braces_is_counted_in_linear_time():
    """`[f(1), f(2), ...]` with no `{`, `;` or `=`: the header pattern must not rescan the run from every call."""
    started = time.monotonic()
    total, functions = hs.complexity("export const table = [" + "row(1), " * 60000 + "];\nfunction after(a) { if (a) {} }\n", "typescript")
    assert total == 1 and functions == [("after", 2, 1)]
    assert time.monotonic() - started < 10  # about 0.3 s; the unbounded pattern took minutes
    java = "class A { public List<String> run(int a) throws IOException, OtherException { if (a > 0) {} } }"
    assert hs.complexity(java, "java") == (1, [("run", 1, 1)])


def test_generated_files_are_not_ranked():
    """`reduce the complexity of client.gen.ts` is the wrong task: its generator writes it."""
    for path in ("web/src/client/utils.gen.ts", "api/user_pb2.py", "api/user_pb2_grpc.py", "pkg/user.pb.go", "lib/model.g.dart",
                 "lib/model.freezed.dart", "web/__generated__/types.ts", "web/app.min.js", "db/schema_generated.go", "web/types.d.ts"):
        assert hs._TEST_PATH.search(path), path
    for path in ("web/src/generator.ts", "api/pb2.py", "lib/g.dart", "src/gen.py", "src/general.ts", "app/minify.js"):
        assert not hs._TEST_PATH.search(path), path


def test_pr_comment_lists_the_hotspots_a_change_edits():
    changes = {"files": [{"path": "app/core.py", "status": "modified", "impact": []},
                         {"path": "app/gone.py", "status": "deleted", "impact": []}]}
    head = [{"path": "app/core.py", "rank": 2, "branches": 31, "copies": []},
            {"path": "app/other.py", "rank": 1, "branches": 50, "copies": []},
            {"path": "app/gone.py", "rank": 3, "branches": 20, "copies": []}]
    lines = pc._hotspot_lines(changes, head, [{"path": "app/core.py", "branches": 28}], translator("en"))
    assert lines[0] == "**Hotspots this change edits**"
    assert lines[2] == "- `app/core.py` · hotspot #2, 28 → 31 branch points"
    assert len([line for line in lines if line.startswith("- ")]) == 1
    assert pc._hotspot_lines(changes, [head[1]], None, translator("en")) == []
    body = pc.build(changes, "ko", "1.10.0", hotspots=head)
    assert "이 변경이 고친 핫스팟" in body and "핫스팟 #2, 분기 31개" in body


def test_map_texts_exist_in_both_languages():
    keys = [key for key in _TEXT if key.startswith("h_") or key.startswith("hotspots")]
    assert {"hotspots", "hotspotshint", "h_rank", "h_count", "h_task", "h_copy", "h_copied", "h_button", "h_fn"} <= set(keys)
    for key in keys:
        english, korean = _TEXT[key]
        assert english and korean and english != korean
    assert "{l}" in _TEXT["h_fn"][1] and "{n}" in _TEXT["h_coupling"][1] and "{m}" in _TEXT["h_coupling"][1]


def test_a_scan_ranks_hotspots_in_audit_report_and_map(make_repo, run_script, tmp_path):
    root = make_repo({"app/core.py": _branches(25, "decide") + "\n\ndef other():\n    pass\n",
                      "app/main.py": "from app import core\n" + _branches(11, "run"),
                      "app/__init__.py": ""})
    out = tmp_path / "out"
    done = run_script("arche.py", root, "--out", out)
    assert done.returncode == 0, done.stderr
    audit = json.loads((out / "audit.json").read_text())
    assert [spot["path"] for spot in audit["hotspots"]] == ["app/core.py", "app/main.py"]
    assert "task" not in audit["hotspots"][0] and audit["hotspots"][0]["churn"] == 1
    report = (out / "report.html").read_text()
    assert 'id="hotspots"' in report and "data-copy-task" in report and "decide" in report
    assert "Reduce the complexity of `app/core.py`" in report
    page = (out / "map.html").read_text()
    data = json.loads(page.split('<script type="application/json" id="atlas">', 1)[1].split("</script>", 1)[0].replace("\\u003c", "<"))
    assert data["hotspots"][0]["path"] == "app/core.py" and data["hotspots"][0]["task"].startswith("Reduce the complexity")
    assert sum(part.get("hot", 0) for part in data["parts"]) == 2


def test_report_lead_is_translated():
    from arche_lib import report_hotspots

    assert translator("ko")(report_hotspots.LEAD).startswith("복잡도, 결합도, 잦은 변경이")
