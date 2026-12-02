"""Every reason a resolver can put in gaps.json has a report label and a Korean translation."""
import re
from pathlib import Path

from arche_lib import gaps, i18n, report_gaps

LANGS = Path(gaps.__file__).parent / "langs"
REASON = re.compile(r'_unresolved\([^\n]*?,\s*"([a-z_]+)"\)')


def _resolver_reasons() -> set:
    found = set()
    for source in LANGS.glob("*.py"):
        found.update(REASON.findall(source.read_text(encoding="utf-8")))
    return found - set(gaps.SKIP_REASONS)


def test_resolver_reasons_are_found():
    assert {"library_name", "module_not_found", "dynamic"} <= _resolver_reasons()


def test_every_resolver_reason_has_a_label_and_korean():
    missing = sorted(r for r in _resolver_reasons() if r not in report_gaps.REASONS)
    assert missing == []
    untranslated = sorted(report_gaps.REASONS[r] for r in report_gaps.REASONS if report_gaps.REASONS[r] not in i18n._KO)
    assert untranslated == []


def test_every_resolver_reason_has_a_hint():
    assert sorted(r for r in _resolver_reasons() if r not in gaps.HINTS) == []
