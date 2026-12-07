"""Text-level checks of action.yml, the release workflow and the version (no YAML parser)."""
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ACTION = (REPO_ROOT / "action.yml").read_text(encoding="utf-8")
RELEASE = (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
INIT = (REPO_ROOT / "skills" / "arche" / "scripts" / "arche_lib" / "__init__.py").read_text(encoding="utf-8")


def _top_level_keys(block_name):
    keys = []
    inside = False
    for line in ACTION.splitlines():
        if not inside:
            inside = line.rstrip() == block_name + ":"
            continue
        if line and not line.startswith(" "):
            break
        match = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if match:
            keys.append(match.group(1))
    return keys


def test_action_inputs_are_exactly_three():
    assert _top_level_keys("inputs") == ["lang", "columns", "upload-report"]


def test_action_runs_scripts_without_isolated_flag():
    assert "python3 -B -E -s" in ACTION
    assert " -I " not in ACTION


def test_inputs_go_through_env():
    in_run = False
    run_indent = 0
    for line in ACTION.splitlines():
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if in_run and stripped and indent <= run_indent:
            in_run = False
        if not in_run and re.match(r"^\s*(- )?run:", line):
            in_run = True
            run_indent = indent
            assert "${{ inputs." not in line
            continue
        if in_run:
            assert "${{ inputs." not in line, line


def test_release_moves_v1_only_for_stable_tags():
    assert "^v1\\.[0-9]+\\.[0-9]+$" in RELEASE
    assert "refs/tags/v1" in RELEASE


def test_version_is_1_5_0():
    assert '__version__ = "1.5.0"' in INIT
