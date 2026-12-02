#!/usr/bin/env python3
"""Write a deterministic synthetic repository (Python, TypeScript and SQL) for timing the report.

    python3 evals/synthetic_repo.py OUT_DIR --files 3000 --seed 7

Imports follow a power law so a few hub files are imported by many others. The same seed gives the same bytes,
and the single commit uses a fixed identity and date, so the commit id repeats too.
"""
import argparse
import os
import random
import subprocess
import sys
from pathlib import Path

MODULES = 20
SUBDIRS = 6
LANGS = ("py", "ts", "sql")
FIXED_DATE = "2026-01-01T00:00:00+0000"
GIT_ENV = {"GIT_AUTHOR_NAME": "Synthetic", "GIT_AUTHOR_EMAIL": "synthetic@example.invalid", "GIT_COMMITTER_NAME": "Synthetic",
           "GIT_COMMITTER_EMAIL": "synthetic@example.invalid", "GIT_AUTHOR_DATE": FIXED_DATE, "GIT_COMMITTER_DATE": FIXED_DATE,
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
IMPORTS_PER_FILE = 3
POWER = 1.4  # larger means a few files take most imports


def plan(count: int):
    """Path and language of every file; module and folder are spread round-robin."""
    return [(f"mod{n % MODULES:02d}/pkg{(n // MODULES) % SUBDIRS}/file_{n:04d}", LANGS[n % len(LANGS)]) for n in range(count)]


def targets(rng: random.Random, n: int) -> list:
    """Earlier files this one imports, drawn from a Pareto-like rank distribution (low rank = hub)."""
    if n == 0:
        return []
    picked = set()
    for _ in range(IMPORTS_PER_FILE):
        picked.add(min(int(rng.paretovariate(POWER)) - 1, n - 1))
    return sorted(picked)


def body(rel: str, lang: str, deps: list, files: list, rng: random.Random) -> str:
    lines = rng.randint(5, 60)
    if lang == "py":
        head = [f"from {files[d][0].replace('/', '.')} import value" for d in deps if files[d][1] == "py"]
        return "\n".join(head + [f"def f{i}(x):\n    return x + {i}" for i in range(lines // 3)]) + "\n"
    if lang == "ts":
        head = [f"import {{ value }} from '../../{files[d][0]}';" for d in deps if files[d][1] == "ts"]
        return "\n".join(head + [f"export const v{i} = (x: number) => x + {i};" for i in range(lines)]) + "\n"
    table = f"s{int(rel[3:5]) % 5}.t{rng.randint(0, 40)}"
    reads = [f"s{int(files[d][0][3:5]) % 5}.t{d % 41}" for d in deps if files[d][1] == "sql"]
    source = reads[0] if reads else "raw.events"
    return f"INSERT INTO {table}\nSELECT id, amount, created_at\nFROM {source}\nWHERE amount > {rng.randint(0, 99)};\n"


def build(out: Path, count: int, seed: int) -> None:
    rng = random.Random(seed)
    files = plan(count)
    for n, (rel, lang) in enumerate(files):
        target = out / f"{rel}.{lang}"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body(rel, lang, targets(rng, n), files, rng), encoding="utf-8", newline="\n")


def commit(out: Path) -> None:
    env = {**os.environ, **GIT_ENV}
    for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "synthetic")):
        subprocess.run(["git", "-C", str(out), *args], check=True, env=env, stdout=subprocess.DEVNULL)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--files", type=int, default=3000)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)
    if args.files < 1:
        parser.error("--files must be at least 1")
    if args.out.exists() and any(args.out.iterdir()):
        print(f"{args.out} is not empty", file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    build(args.out, args.files, args.seed)
    commit(args.out)
    print(f"{args.files} files in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
