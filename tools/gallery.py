#!/usr/bin/env python3
"""Rebuild the map gallery in docs/examples/gallery from public repositories.

Each entry of gallery.json names a repository, a pinned commit and its licence. The agent-written
map (source/map.json and source/descriptions/) is kept beside the output, so a rebuild needs no
agent: the script fetches the commit into a temporary checkout, scans it with this repository's
skills/arche, applies the kept map and renders map.html and report.html in English. It copies the
repository's licence file next to them. It never runs code from the fetched repository.

The share card (card.png) comes from the map's own Export > Share card. With Node and Playwright
installed, `--cards` saves it headless through tools/gallery-card.js; without them, open each
map.html and save the card by hand.

    python3 tools/gallery.py            # every entry
    python3 tools/gallery.py click      # one entry
    python3 tools/gallery.py --cards    # and the share cards
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / "docs" / "examples" / "gallery"
SCRIPTS = ROOT / "skills" / "arche" / "scripts"


def run(*args, cwd=None):
    result = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"gallery: {' '.join(str(a) for a in args[:3])} failed:\n{result.stderr or result.stdout}")
    return result.stdout


def fetch(entry, into):
    run("git", "init", "-q", into)
    run("git", "-C", into, "fetch", "-q", "--depth", "1", entry["repo"] + ".git", entry["commit"])
    run("git", "-C", into, "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD")


def build(entry, cards):
    slug, target = entry["slug"], GALLERY / entry["slug"]
    source = target / "source"
    if not (source / "map.json").is_file():
        sys.exit(f"gallery: {slug} has no source/map.json")
    with tempfile.TemporaryDirectory(prefix="arche-gallery-") as temp:
        checkout, out = Path(temp) / slug, Path(temp) / "out"
        fetch(entry, checkout)
        python = [sys.executable, "-B"]
        run(*python, SCRIPTS / "arche.py", checkout, "--out", out, "--lang", "en")
        shutil.copy2(source / "map.json", out / "map.json")
        shutil.rmtree(out / "descriptions", ignore_errors=True)
        shutil.copytree(source / "descriptions", out / "descriptions")
        summary = json.loads(run(*python, SCRIPTS / "map.py", "--out", out).strip().splitlines()[-1])
        run(*python, SCRIPTS / "render.py", "--out", out, "--lang", "en")
        for name in ("map.html", "report.html"):
            shutil.copy2(out / name, target / name)
        shutil.copy2(checkout / entry["license_file"], target / "LICENSE.txt")
    print(json.dumps({"slug": slug, "files_assigned": summary.get("files_assigned"), "descriptions": summary.get("descriptions"),
                      "warnings": summary.get("warnings")}))
    if cards:
        run("node", ROOT / "tools" / "gallery-card.js", target / "map.html", target / "card.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("slugs", nargs="*", help="entries to rebuild (default: all)")
    parser.add_argument("--cards", action="store_true", help="also save each card.png (needs node and playwright)")
    args = parser.parse_args()
    entries = json.loads((GALLERY / "gallery.json").read_text(encoding="utf-8"))["repos"]
    unknown = set(args.slugs) - {entry["slug"] for entry in entries}
    if unknown:
        sys.exit(f"gallery: unknown entries {sorted(unknown)}")
    for entry in entries:
        if not args.slugs or entry["slug"] in args.slugs:
            build(entry, args.cards)


if __name__ == "__main__":
    main()
