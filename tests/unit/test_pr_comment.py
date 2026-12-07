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


def test_long_names_are_cut():
    out = pc.code("x" * 500)
    assert out.endswith("…`") and len(out) <= pc.NAME_LIMIT + 4
    assert pc.code("x" * 200) == "`" + "x" * 200 + "`"


def test_constants():
    assert pc.MARKER == "<!-- arche:pr-impact -->"
    assert (pc.MAX_CHARS, pc.TOP, pc.NAME_LIMIT) == (60000, 10, 200)
