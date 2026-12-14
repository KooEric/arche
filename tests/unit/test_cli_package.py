"""The meerkatia-arche command line runs the skill's scripts as subcommands."""
import json
import subprocess
import sys
from pathlib import Path

import arche_cli

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "repair-translation-demo"


def _arche(*args, cwd=None):
    env_path = str(REPO_ROOT / "cli")
    return subprocess.run(
        [sys.executable, "-c", "import sys; sys.path.insert(0, %r); import arche_cli; sys.exit(arche_cli.main())" % env_path, *args],
        capture_output=True, text=True, cwd=cwd, check=False,
    )


def test_every_script_is_a_command():
    scripts = sorted(path.stem for path in (REPO_ROOT / "skills" / "arche" / "scripts").glob("*.py"))
    names = arche_cli.commands()
    assert len(names) == len(scripts)
    assert names["run"].name == "arche.py"
    assert names["data-profile"].name == "data_profile.py"


def test_version_matches_the_skill():
    done = _arche("--version")
    assert done.returncode == 0
    init = (REPO_ROOT / "skills" / "arche" / "scripts" / "arche_lib" / "__init__.py").read_text(encoding="utf-8")
    assert done.stdout.strip() == "arche " + init.split('__version__ = "', 1)[1].split('"', 1)[0]


def test_unknown_command_fails_with_usage():
    done = _arche("nope")
    assert done.returncode == 2
    assert "unknown command" in done.stderr
    assert "Commands:" in done.stderr


def test_run_maps_a_repository(tmp_path):
    out = tmp_path / "run"
    done = _arche("run", str(FIXTURE), "--out", str(out), "--lang", "en", cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    summary = json.loads(done.stdout.strip().splitlines()[-1])
    assert Path(summary["report"]).is_file()
    assert Path(summary["map"]).is_file()
    done = _arche("brief", "--out", str(out), cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    assert (out / "brief.txt").is_file()


def test_script_errors_keep_their_exit_code(tmp_path):
    done = _arche("render", "--out", str(tmp_path / "missing"), cwd=tmp_path)
    assert done.returncode != 0
