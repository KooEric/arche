import re
import json

LOADER = "export const f = (n: string) => import(`./p/${n}`);\n"
THREE = {
    "src/loader.ts": LOADER,
    "src/other.ts": "export const g = (n: string) => import(`./q/${n}`);\n",
    "src/evil.ts": "// <script>alert(1)</script>\nexport const h = (n: string) => import(`./r/${n}`); // <script>alert(2)</script>\n",
    "src/real.ts": "export const x = 1;\n",
}


def test_brief_lists_gaps_before_route_lines(make_repo, run_script, tmp_path):
    repo = make_repo({"src/loader.ts": LOADER})
    out = tmp_path / "out"
    assert run_script("arche.py", repo, "--out", out).returncode == 0
    assert run_script("brief.py", "--out", out).returncode == 0
    text = (out / "brief.txt").read_text()
    assert text.index("GAPS (1 the scan could not settle") < text.index("ROUTE-LIKE LINES NOT READ")
    assert "edge dynamic  src/loader.ts:1" in text


def test_report_shows_open_answered_closed_and_escapes(make_repo, run_script, tmp_path):
    repo = make_repo(THREE)
    out = tmp_path / "out"
    assert run_script("arche.py", repo, "--out", out).returncode == 0
    gaps = json.loads((out / "gaps.json").read_text())["gaps"]
    by_path = {g["path"]: g["id"] for g in gaps}
    assert len(gaps) == 3
    cite = {"path": "src/loader.ts", "start_line": 1}
    links = [
        {"gap": by_path["src/loader.ts"], "from": "src/loader.ts", "to": ["src/real.ts"], "evidence": cite, "note": "picks <b>real</b>"},
        {"gap": by_path["src/other.ts"], "outcome": "runtime_only", "note": "chosen by config"},
    ]
    (out / "map.json").write_text(json.dumps({"version": 1, "parts": [
        {"id": "all", "label": "All", "kind": "library", "summary": "s", "paths": ["src"]}], "links": links}))
    done = run_script("map.py", "--out", out)
    assert done.returncode == 0, done.stderr
    done = run_script("render.py", "--out", out, "--lang", "ko")
    assert done.returncode == 0, done.stderr
    html = (out / "report.html").read_text(encoding="utf-8")
    assert 'id="gaps"' in html and "열림" in html and "에이전트가 인용함" in html
    assert "실행 시에만 정해짐" in html
    assert "<script>alert" not in html and "&lt;script&gt;" in html
    assert "<b>real</b>" not in html
    assert re.search(r'<a href="#[^"]+"><code>src/loader\.ts</code></a>:1\b', html.split('id="gaps"', 1)[1])


def test_report_without_gaps_says_none(make_repo, run_script, tmp_path):
    repo = make_repo({"src/real.ts": "export const x = 1;\n"})
    out = tmp_path / "out"
    assert run_script("arche.py", repo, "--out", out).returncode == 0
    assert run_script("render.py", "--out", out).returncode == 0
    html = (out / "report.html").read_text(encoding="utf-8")
    assert "No gaps: the scan settled every import, reference and request." in html


def test_report_without_gaps_json_points_at_imports(make_repo, run_script, tmp_path):
    repo = make_repo({"src/real.ts": "export const x = 1;\n"})
    out = tmp_path / "out"
    assert run_script("arche.py", repo, "--out", out).returncode == 0
    (out / "gaps.json").unlink()
    assert run_script("render.py", "--out", out).returncode == 0
    assert "No gaps.json for this scan; run imports.py." in (out / "report.html").read_text(encoding="utf-8")
