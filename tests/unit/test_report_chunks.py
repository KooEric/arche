"""render_chunks gives the same text as render without joining it, and the page template is filled piece by piece."""
import pytest

from arche_lib import report
from arche_lib.pagefill import fill_template


def test_fill_template_substitutes_names_braces_and_dollar_escapes():
    chunks = fill_template("a $x ${y} $$z", {"x": "1", "y": ["2", "3"]})

    assert "".join(chunks) == "a 1 23 $z"


def test_fill_template_rejects_a_missing_name():
    with pytest.raises(KeyError):
        fill_template("$missing", {})


def test_fill_template_rejects_a_bare_dollar():
    with pytest.raises(ValueError):
        fill_template("cost $ 5", {})


def test_render_chunks_join_to_the_same_text_as_render():
    from test_report_columns import TEMPLATE, _chain, _graph

    chunks = report.render_chunks(TEMPLATE, _graph(), [], "match", columns=_chain(), lang="ko")

    assert "".join(chunks) == report.render(TEMPLATE, _graph(), [], "match", columns=_chain(), lang="ko")


def test_fill_template_turns_non_text_values_into_text_like_substitute():
    assert "".join(fill_template("$n items", {"n": 3})) == "3 items"
