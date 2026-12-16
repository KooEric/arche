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


def test_action_inputs_are_exactly_four():
    assert _top_level_keys("inputs") == ["lang", "columns", "diagram", "upload-report"]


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


def test_version_is_current():
    assert '__version__ = "1.10.1"' in INIT


ARCHE_PR = (REPO_ROOT / ".github" / "workflows" / "arche-pr.yml").read_text(encoding="utf-8")
README = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
NOTES = (REPO_ROOT / "docs" / "release-notes.md").read_text(encoding="utf-8")
CONCURRENCY = ("concurrency:\n  group: arche-${{ github.event.pull_request.number }}\n"
               "  cancel-in-progress: true\n")


def _step(name):
    block = ACTION.split("    - name: " + name, 1)[1]
    return block.split("\n    - name:", 1)[0]


def test_pr_workflow_and_readme_cancel_overlapping_runs():
    assert CONCURRENCY in ARCHE_PR
    assert CONCURRENCY in README


def test_upload_step_cannot_fail_the_job():
    assert "continue-on-error: true" in _step("Upload the report")


def test_release_v1_move_is_non_fatal():
    assert "::warning::Could not move the v1 tag; create it by hand: git tag -f v1 $RELEASE_TAG && git push -f origin refs/tags/v1" in RELEASE
    assert "exit 0" in RELEASE.split("Move the v1 tag", 1)[1]


def test_run_url_only_passed_when_report_is_uploaded():
    step = _step("Analyze the pull request")
    assert "ARCHE_UPLOAD: ${{ inputs.upload-report }}" in step
    assert '[ "$ARCHE_UPLOAD" = "true" ]' in step
    assert "args+=(--run-url" in step
    assert "--run-url" not in step.split("args+=(--run-url")[0]


def test_gate_summarises_skips_and_validates_lang():
    gate = _step("Check the event and Python")
    assert "Arche PR impact skipped: python3 3.9+ not found." in gate
    assert '"$ARCHE_LANG" != "en"' in gate and '"$ARCHE_LANG" != "ko"' in gate
    assert "ARCHE_LANG: ${{ inputs.lang }}" in gate
    assert gate.count("$GITHUB_STEP_SUMMARY") >= 2


def test_release_notes_mention_failure_notice():
    section = NOTES.split("## 1.5.0", 1)[1].split("## 1.4.2", 1)[0]
    assert "분석하지 못했다" in section or "분석하지 못했습니다" in section
