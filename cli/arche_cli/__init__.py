"""The arche command line: each helper script of the arche skill as a subcommand.

`arche run REPO --out OUT` is the skill's `arche.py`; every other script keeps its name with
dashes for underscores (`data_profile.py` is `arche data-profile`). The wheel carries the
skill's `scripts` and `assets` folders unchanged, so the command and the skill run the same code.
"""
import runpy
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
# Installed: the wheel puts the skill under arche_cli/skill. A source checkout uses skills/arche.
SKILL = _HERE / "skill" if (_HERE / "skill" / "scripts").is_dir() else _HERE.parents[1] / "skills" / "arche"
SCRIPTS = SKILL / "scripts"
FULL_RUN = "arche"


def command_name(script: str) -> str:
    return "run" if script == FULL_RUN else script.replace("_", "-")


def commands() -> dict:
    """Subcommand name to script path, for every helper script."""
    return {command_name(path.stem): path for path in sorted(SCRIPTS.glob("*.py"))}


def version() -> str:
    for line in (SCRIPTS / "arche_lib" / "__init__.py").read_text(encoding="utf-8").splitlines():
        if line.startswith("__version__"):
            return line.split("=", 1)[1].strip().strip("\"'")
    return "unknown"


def usage() -> str:
    names = ", ".join(sorted(commands()))
    return (
        "usage: arche COMMAND [ARGS]\n\n"
        "A source-backed map of a repository. Start with: arche run REPO --out OUT --lang en\n"
        "Commands: " + names + "\n"
        "Run arche COMMAND --help for a command's options.\n"
    )


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        sys.stdout.write(usage())
        return 0
    if args[0] in ("-V", "--version", "version"):
        sys.stdout.write("arche " + version() + "\n")
        return 0
    script = commands().get(args[0])
    if script is None:
        sys.stderr.write("arche: unknown command %r\n\n%s" % (args[0], usage()))
        return 2
    # Leave no bytecode beside the installed scripts, as `python3 -B` does for the skill.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SCRIPTS))
    sys.argv = ["arche " + args[0]] + args[1:]
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as done:
        code = done.code
        if code is None:
            return 0
        if isinstance(code, int):
            return code
        sys.stderr.write(str(code) + "\n")
        return 1
    return 0
