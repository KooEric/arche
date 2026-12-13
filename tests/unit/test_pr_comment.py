import pytest

from arche_lib import pr_comment as pc


def test_code_wraps_with_longer_fence():
    assert pc.code("a`b") == "`` a`b ``"
    assert pc.code("plain") == "`plain`"


def test_code_pads_when_name_edges_are_backticks():
    assert pc.code("`a") == "`` `a ``"
    assert pc.code("a`") == "`` a` ``"


def test_hostile_names_stay_inert():
    for name in ["<img src=x>", "@team", "#12", "[x](http://e)", "a\nb", "a\x07b", "a\r\tb"]:
        out = pc.code(name)
        assert out.startswith("`") and out.endswith("`")
        assert "\n" not in out and "\x07" not in out and "\r" not in out and "\t" not in out
    assert pc.cell("a|b") == "`a\\|b`"
    assert pc.code("<img src=x>") == "`<img src=x>`"
    assert pc.code("@team") == "`@team`"
    assert pc.code("[x](http://e)") == "`[x](http://e)`"
    assert pc.code("a\nb\x07c") == "`a?b?c`"


def test_code_neutralises_bidi_and_zero_width():
    for ch in ["\u200b", "\u200f", "\u202a", "\u202e", "\u2066", "\u2069", "\ufeff"]:
        assert pc.code("a" + ch + "b") == "`a?b`"


def _gfm_split(row):
    """Split a table row on unescaped pipes, treating backslash pairs as escapes."""
    cells, current, i = [], "", 0
    body = row.strip()[1:-1]
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body) and body[i + 1] in "\\|":
            current += body[i:i + 2]
            i += 2
        elif body[i] == "|":
            cells.append(current)
            current, i = "", i + 1
        else:
            current += body[i]
            i += 1
    return cells + [current]


@pytest.mark.parametrize("name", ["models/x\\|@team <img src=x>.sql", "a\\\\|b", "a\\\\\\|b", "a|b", "a\\"])
def test_cell_never_splits_a_table_row(name):
    row = "| " + pc.cell(name) + " | Modified | 1 |"
    cells = _gfm_split(row)
    assert len(cells) == 3
    assert cells[0].strip().startswith("`") and cells[0].strip().endswith("`")


def test_long_names_are_cut():
    out = pc.code("x" * 500)
    assert out.endswith("…`") and len(out) <= pc.NAME_LIMIT + 4
    assert pc.code("x" * 200) == "`" + "x" * 200 + "`"


def test_constants():
    assert pc.MARKER == "<!-- arche:pr-impact -->"
    assert (pc.MAX_CHARS, pc.TOP, pc.NAME_LIMIT) == (60000, 10, 200)


# --- renderer -------------------------------------------------------------

import pytest


def _side(*paths, state="analyzed"):
    return {"state": state, "paths": list(paths)}


def _file(path, status="modified", head=(), base=(), head_state="analyzed",
          base_state="analyzed", old_path=None):
    item = {
        "status": status,
        "path": path,
        "impact": list(head),
        "comparison": {"base": _side(*base, state=base_state),
                       "head": _side(*head, state=head_state)},
    }
    if old_path:
        item["old_path"] = old_path
    return item


def _seed(column, change="redefined", path="models/a.sql"):
    return {"column": "col:" + column, "change": change,
            "seed": "file" if change == "file" else "column_diff", "path": path}


def _affected(column, status="verified", depth=1):
    return {"column": "col:" + column, "depth": depth, "kinds": ["direct"],
            "status": status, "files": []}


def _changes(**over):
    data = {
        "base": "a1b2c3d" + "0" * 33,
        "head": "e4f5a6b" + "0" * 33,
        "impact_available": True,
        "files": [_file("src/a.py", head=["src/b.py", "src/c.py"])],
    }
    data.update(over)
    return data


def _column_impact(**over):
    data = {
        "available": True,
        "seeds": [_seed("mart.revenue.net_amount")],
        "affected": [_affected("mart.ltv.total_net")],
        "used_by": [],
        "affected_files": ["models/x.sql"],
        "affected_tables": ["mart.ltv"],
        "truncated": False,
    }
    data.update(over)
    return data


def _build(changes, lang="en"):
    return pc.build(changes, lang, "1.5.0", "https://example.com/run/1")


def test_columns_come_before_files():
    out = _build(_changes(column_impact=_column_impact()))
    assert out.index("Column impact") < out.index("File impact")


def test_no_columns_section_without_seeds():
    assert "Column impact" not in _build(_changes())
    out = _build(_changes(column_impact=_column_impact(seeds=[])))
    assert "Column impact" not in out


def test_seed_order_removed_redefined_added():
    seeds = [_seed("z.added", "added"), _seed("y.redefined", "redefined"),
             _seed("x.removed", "removed"), _seed("a.file", "file")]
    out = _build(_changes(column_impact=_column_impact(seeds=seeds)))
    order = [out.index(n) for n in ("x.removed", "y.redefined", "z.added", "a.file")]
    assert order == sorted(order)
    assert "Written by this file" in out


def test_seed_without_path_shows_dash():
    seeds = [_seed("a.b.c", "removed", path=None)]
    out = _build(_changes(column_impact=_column_impact(seeds=seeds)))
    assert "| `a.b.c` | Removed | — |" in out


def test_downstream_status_labels():
    affected = [_affected("a.v", "verified"), _affected("a.i", "inferred"),
                _affected("a.u", "unresolved")]
    out = _build(_changes(column_impact=_column_impact(affected=affected)), "ko")
    assert "검증됨" in out
    assert "추론됨 · 확인 필요" in out
    assert "해석 못 함 · 확인 필요" in out


def test_downstream_sorted_by_depth_then_name():
    affected = [_affected("b.x", depth=2), _affected("z.x", depth=1), _affected("a.x", depth=2)]
    out = _build(_changes(column_impact=_column_impact(affected=affected)))
    assert out.index("z.x") < out.index("a.x") < out.index("b.x")


def test_used_by_tables_counted_and_listed():
    ci = _column_impact(
        used_by=[{"table": "table:report.alerts", "kinds": ["filter", "order_key"], "status": "verified", "files": []}],
        affected_tables=["mart.ltv", "report.alerts"],
    )
    out = _build(_changes(column_impact=ci), "ko")
    assert "테이블 2개(그중 키로 쓰는 테이블 1개)" in out
    assert "키(필터·조인·그룹·정렬)로 쓰는 테이블: `report.alerts` (필터, 정렬 키)" in out
    assert "로만" not in out
    assert out.index("</details>") > out.index("`report.alerts`")
    assert "table:" not in out and "col:" not in out


def test_used_by_table_with_affected_columns_is_not_called_key_only():
    ci = _column_impact(
        affected=[_affected("mart.revenue.net_amount")],
        used_by=[{"table": "table:mart.revenue", "kinds": ["order_key"], "status": "verified", "files": []}],
        affected_tables=["mart.revenue"],
    )
    out = _build(_changes(column_impact=ci))
    assert "only" not in out
    assert "Tables using them as keys (filter, join, group, order): `mart.revenue` (order key)" in out
    assert "1 tables (1 using them as keys)" in out


def test_deleted_file_uses_base_side():
    item = _file("old.py", "deleted", head=["h1.py"], base=["b1.py", "b2.py", "b3.py"])
    out = _build(_changes(files=[item]))
    assert "| `old.py` | Deleted | 3 |" in out


def test_unknown_state_reads_not_analyzed():
    item = _file("docs/x.md", head_state="unknown")
    assert "Not analyzed" in _build(_changes(files=[item]))
    assert "분석 대상 아님" in _build(_changes(files=[item]), "ko")


def test_rename_shows_old_and_new():
    item = _file("new.py", "renamed", head=["u.py"], old_path="old.py")
    assert "`old.py` → `new.py`" in _build(_changes(files=[item]))


def test_file_without_comparison_falls_back_to_impact():
    item = {"status": "modified", "path": "a.py", "impact": ["b.py", "c.py"]}
    assert "| `a.py` | Modified | 2 |" in _build(_changes(files=[item]))


def test_files_sorted_by_candidates_then_path():
    files = [_file("b.py", head=["x"]), _file("a.py", head=["x"]),
             _file("c.py", head=["x", "y", "z"])]
    out = _build(_changes(files=files))
    assert out.index("| `c.py`") < out.index("| `a.py`") < out.index("| `b.py`")


def test_more_than_top_rows_says_and_n_more():
    files = [_file("f%02d.py" % i, head=["x"]) for i in range(14)]
    out = _build(_changes(files=files))
    table_rows = [ln for ln in out.splitlines() if ln.startswith("| `f")]
    assert len(table_rows) == pc.TOP
    assert "and 4 more" in out
    assert "외 4개" in _build(_changes(files=files), "ko")


def test_impact_unavailable_message():
    out = _build(_changes(impact_available=False))
    assert "dependency graph could not be built" in out


@pytest.mark.parametrize("reason,needle", [
    ("columns_disabled", "Column lineage is off"),
    ("base_without_columns", "base commit has no column data"),
    ("graph_mismatch", "built differently"),
])
def test_each_column_reason_message(reason, needle):
    ci = _column_impact(available=False, reason=reason, seeds=[], affected=[],
                        affected_files=[], affected_tables=[])
    assert needle in _build(_changes(column_impact=ci))


def test_truncated_message():
    out = _build(_changes(column_impact=_column_impact(truncated=True)))
    assert "hit its limit" in out


def test_no_impact_still_renders_short_comment():
    files = [_file("a.py"), _file("b.py")]
    out = _build(_changes(files=files))
    assert "No dependent candidates" in out
    assert out.splitlines()[0] == pc.MARKER


def test_huge_change_stays_under_limit():
    files = [_file("src/f%04d.py" % i, head=["dep/%04d_%02d.py" % (i, j) for j in range(50)])
             for i in range(3000)]
    out = _build(_changes(files=files))
    assert len(out) <= pc.MAX_CHARS
    assert "only part of it is shown" in out
    assert len([ln for ln in out.splitlines() if ln.startswith("| `src/")]) == pc.TOP
    assert "only part" not in pc.build(_changes(), "en", "1.5.0")


def test_hostile_names_are_inert_in_output():
    item = _file("<img src=x>|@team.py", head=["#12", "[x](http://e)"])
    out = _build(_changes(files=[item]))
    assert "`<img src=x>\\|@team.py`" in out
    stripped = out.replace("`<img src=x>\\|@team.py`", "").replace("`<img src=x>|@team.py`", "")
    assert "<img" not in stripped


def _query_changes():
    column = _column_impact(
        seeds=[_seed("mart.rev.net"), _seed("query:dags/sql/more.sql#1.entry_id", path="dags/sql/more.sql"),
               _seed("query:dags/sql/more.sql#2.x", change="removed")],
        affected=[_affected("mart.ltv.total"), _affected("query:dags/sql/more.sql#3.y")],
        used_by=[{"table": "table:query:dags/sql/more.sql#6"}, {"table": "table:mart.dim"}],
        affected_tables=["table:mart.ltv", "table:query:dags/sql/more.sql#6"])
    return _changes(column_impact=column)


def test_query_ids_are_not_listed_but_counted():
    out = _build(_query_changes())
    assert "query:" not in out
    assert "2 unnamed query outputs changed (not listed)." in out
    assert "Changed columns (1) may reach 1 downstream columns, 1 tables (1 using them as keys)" in out
    assert out.index("unnamed query") < out.index("File impact")


def test_all_query_seeds_drop_column_table_but_keep_line_under_files():
    column = _column_impact(seeds=[_seed("query:a.sql#1.x"), _seed("query:a.sql#2.y")], affected=[])
    out = _build(_changes(column_impact=column))
    assert "Column impact" not in out and "query:" not in out
    assert out.index("File impact") < out.index("2 unnamed query outputs changed")


def test_unnamed_line_in_korean():
    assert "이름 없는 쿼리 출력 2개가 바뀌었습니다(목록에서 제외)." in _build(_query_changes(), "ko")


def test_footer_mentions_static_references():
    assert "static references (imports and table use)" in _build(_changes())
    assert "정적 참조" in _build(_changes(), "ko")


def test_long_list_note_wording():
    assert "전체는 리포트에서 보세요." in pc.translator("ko")(
        "The list is long, so only part of it is shown. See the full report.")


def test_first_line_is_marker_and_footer_has_version():
    out = _build(_changes())
    assert out.splitlines()[0] == pc.MARKER
    assert "arche v1.5.0" in out
    assert "https://github.com/Meerkatia/arche" in out
    assert "[Full report](https://example.com/run/1)" in out
    assert "Full report" not in pc.build(_changes(), "en", "1.5.0")


def test_failure_comment():
    out = pc.failure("en", "1.5.0", "https://example.com/run/1")
    assert out.splitlines()[0] == pc.MARKER
    assert "could not be analyzed" in out
    assert "https://example.com/run/1" in out
    assert "arche v1.5.0" in out
    assert "분석하지 못했습니다" in pc.failure("ko", "1.5.0")


def test_english_and_korean():
    changes = _changes(column_impact=_column_impact())
    en, ko = _build(changes, "en"), _build(changes, "ko")
    assert en != ko
    assert "### Arche impact" in en
    assert "### Arche 영향 분석" in ko and "Arche impact" not in ko
    assert "컬럼 영향" in ko and "파일 영향" in ko


def test_file_count_sentence_reads_for_one_file():
    out = _build(_changes())
    assert "Changed files (" in out and " changed files have " not in out


def test_run_time_name_parts_read_as_templates():
    ci = _column_impact(
        seeds=[_seed("{}_marts.orders.total")],
        affected=[_affected("{}.ledger.amount")],
        used_by=[{"table": "table:{}.audit", "kinds": ["filter"], "status": "verified", "files": []}],
        affected_tables=["{}.ledger", "{}.audit"],
    )
    out = _build(_changes(column_impact=ci))
    assert "{}" not in out
    assert "`{{…}}_marts.orders.total`" in out
    assert "`{{…}}.ledger.amount`" in out and "`{{…}}.audit` (filter)" in out
    assert "`{{…}}` stands for a name part set at run time (a template)." in out
    assert "실행 때 정해지는 이름(템플릿)" in _build(_changes(column_impact=ci), "ko")


def test_no_template_note_without_run_time_names():
    assert "stands for a name part" not in _build(_changes(column_impact=_column_impact(
        affected=[_affected("mart.ltv.total")])))
