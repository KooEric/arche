#!/usr/bin/env python3
"""Copy skills/arche into the two Claude plugin folders.

plugins/arche/skills/arche is a full copy: the plugin that the arche marketplace installs runs
the bundled scripts. directory/arche is the plugin submitted to the Claude plugin directory,
which takes Markdown only from organizations without Verified status: its skill is SKILL.md and
the references with each `python3 -B <scripts>/NAME.py` turned into the `arche NAME` command
of the meerkatia-arche package, which runs the same scripts.

skills/arche stays the one place to edit. Run this after changing it; `--check` fails when
a copy or the marketplace plugin's version is out of date, and CI runs that. The directory
plugin's version is left alone: raising it submits a new directory version and restarts its
review, so that is a deliberate edit of directory/arche/.claude-plugin/plugin.json and
tools/directory-plugin.sha256.
"""
import argparse
import filecmp
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills" / "arche"
PLUGIN = ROOT / "plugins" / "arche"
COPY = PLUGIN / "skills" / "arche"
MANIFEST = PLUGIN / ".claude-plugin" / "plugin.json"
DIRECTORY = ROOT / "directory" / "arche"
DIRECTORY_SKILL = DIRECTORY / "skills" / "arche"
DIRECTORY_MANIFEST = DIRECTORY / ".claude-plugin" / "plugin.json"
# Sentences of SKILL.md that speak of the bundled scripts, and what the directory skill says
# instead. Each must appear exactly once, so a change to one of them in skills/arche fails
# the check until this table follows it.
DIRECTORY_TEXT = [
    (
        "Use the bundled helpers for repository facts,",
        "Use the arche program for repository facts,",
    ),
    (
        "Check that Python 3.9+ is available before scanning. If the interpreter is\n"
        "missing or older, explain the requirement and how to check with `python3 --version`.",
        "Run `arche --version` before scanning. If the command is not found, tell the user that\n"
        "arche is a separate program that must already be on their computer, and that the arche\n"
        "project's own documentation explains how to get it. Do not try to get it yourself.",
    ),
    (
        "Use Python 3.9 or newer. Git is optional for history and worktree checks.",
        "Git is optional for history and worktree checks.",
    ),
    (
        "Resolve the target directory and the absolute path to this skill's `scripts` directory. "
        "Create a fresh, private output directory outside the target repository and the skill "
        "installation. Use Python's `-B` flag so the helpers leave no bytecode in the skill "
        "installation. In the commands below, a name in angle brackets such as `<scripts>`, "
        "`<repo>` or `<out>` stands",
        "Resolve the target directory. Create a fresh, private output directory outside the "
        "target repository. In the commands below, a name in angle brackets such as `<repo>` "
        "or `<out>` stands",
    ),
    # The directory refuses text that tells Claude or the user to start an MCP server the
    # plugin does not declare; it allows naming the plugin that has the server.
    (
        "Give it to fons with `fons mcp --context <out>/fons-context.json` so an agent that "
        "queries through fons starts with the code's definitions; it names tables only, never "
        "rows. When every definition does not fit in about 4,000 characters (a repository with "
        "many models), the text is one line and fons 0.4+ hands out the definitions a question "
        "needs through its `definitions` tool (the file keeps each one under `blocks`).",
        "The fons-mcp plugin can use this file as fons's context, so an agent that queries "
        "through fons starts with the code's definitions; it names tables only, never rows. When "
        "every definition does not fit in about 4,000 characters (a repository with many models), "
        "the text is one line and fons 0.4+ hands out the definitions a question needs on "
        "request (the file keeps each one under `blocks`).",
    ),
    (
        "(`fons peek`, `fons sql --on`, or its MCP tools)",
        "(`fons peek`, `fons sql --on`, or the fons-mcp plugin)",
    ),
]
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", ".*")


def version() -> str:
    text = (SOURCE / "scripts" / "arche_lib" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__ = "([^"]+)"', text).group(1)


def command(stem: str) -> str:
    """The meerkatia-arche subcommand for a helper script (see cli/arche_cli)."""
    return "arche run" if stem == "arche" else "arche " + stem.replace("_", "-")


def directory_text(text: str, name: str) -> str:
    """A skill Markdown file as the directory plugin ships it."""
    for old, new in DIRECTORY_TEXT:
        if name == "SKILL.md":
            if text.count(old) != 1:
                raise SystemExit("SKILL.md no longer has, exactly once: " + old[:60] + "...")
            text = text.replace(old, new)
    scripts = {path.stem for path in (SOURCE / "scripts").glob("*.py")}
    text = re.sub(r"python3 -B <scripts>/([a-z_]+)\.py", lambda m: command(m.group(1)), text)
    text = re.sub(
        r"\b([a-z_]+)\.py\b",
        lambda m: command(m.group(1)) if m.group(1) in scripts else m.group(0),
        text,
    )
    for left in ("<scripts>", "python3", "bundled", "fons mcp", "mcp add"):
        if left in text:
            raise SystemExit("%s still mentions %s after the directory rewrite" % (name, left))
    return text


def directory_files() -> dict:
    """Relative path to content for every generated file of directory/arche/skills/arche."""
    wanted = {"SKILL.md": SOURCE / "SKILL.md"}
    for path in sorted((SOURCE / "references").glob("*.md")):
        wanted["references/" + path.name] = path
    return {name: directory_text(path.read_text(encoding="utf-8"), name) for name, path in wanted.items()}


def directory_differences() -> list:
    found = []
    wanted = directory_files()
    present = files(DIRECTORY_SKILL) if DIRECTORY_SKILL.is_dir() else set()
    found += ["missing in directory plugin: " + name for name in sorted(set(wanted) - present)]
    found += ["only in directory plugin: " + name for name in sorted(present - set(wanted))]
    found += [
        "differs in directory plugin: " + name
        for name in sorted(set(wanted) & present)
        if (DIRECTORY_SKILL / name).read_text(encoding="utf-8") != wanted[name]
    ]
    # The directory plugin keeps its own version (see the module docstring).
    manifest = json.loads(DIRECTORY_MANIFEST.read_text(encoding="utf-8"))
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(manifest.get("version"))):
        found.append("directory plugin.json version %r is not X.Y.Z" % manifest.get("version"))
    return found


def write_directory() -> None:
    if DIRECTORY_SKILL.exists():
        shutil.rmtree(DIRECTORY_SKILL)
    for name, text in directory_files().items():
        target = DIRECTORY_SKILL / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def files(base: Path) -> set:
    return {
        path.relative_to(base).as_posix()
        for path in base.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
        and not path.name.endswith(".pyc") and not path.name.startswith(".")
    }


def differences() -> list:
    found = []
    source, copy = files(SOURCE), files(COPY) if COPY.is_dir() else set()
    found += ["missing in plugin: " + name for name in sorted(source - copy)]
    found += ["only in plugin: " + name for name in sorted(copy - source)]
    found += [
        "differs: " + name
        for name in sorted(source & copy)
        if not filecmp.cmp(SOURCE / name, COPY / name, shallow=False)
    ]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("version") != version():
        found.append("plugin.json version %s, skill version %s" % (manifest.get("version"), version()))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report differences and change nothing")
    if parser.parse_args().check:
        found = differences() + directory_differences()
        for line in found:
            print(line)
        if found:
            print("run: python tools/sync-plugin.py")
        return 1 if found else 0
    if COPY.exists():
        shutil.rmtree(COPY)
    shutil.copytree(SOURCE, COPY, ignore=SKIP)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["version"] = version()
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_directory()
    print("plugins/arche/skills/arche (version " + version() + ") and directory/arche skill files updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
