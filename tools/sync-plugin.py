#!/usr/bin/env python3
"""Copy skills/arche into plugins/arche/skills/arche, the folder the Claude plugin ships.

skills/arche stays the one place to edit. Run this after changing it; `--check` fails when
the copy or the plugin version is out of date, and CI runs that.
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
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", ".*")


def version() -> str:
    text = (SOURCE / "scripts" / "arche_lib" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__ = "([^"]+)"', text).group(1)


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
        found = differences()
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
    print("plugins/arche/skills/arche updated, version " + version())
    return 0


if __name__ == "__main__":
    sys.exit(main())
