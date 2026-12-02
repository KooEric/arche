import pytest

import score
from arche_lib.gaps import build_gaps


@pytest.mark.parametrize("fixture, expected", [
    ("ts-dynamic", {"edge": 2, "http": 0}), ("py-dynamic", {"edge": 2, "http": 0}),
    ("airflow-sql", {"edge": 4, "http": 0}), ("hono-mobile", {"edge": 0, "http": 2}),
    ("py-basic", {"edge": 0, "http": 0})])
def test_fixture_gap_counts(fixture, expected):
    doc = build_gaps(score.run_pipeline(score.FIXTURES_DIR / fixture / "repo"))
    assert {k: doc["by_kind"][k] for k in expected} == expected
