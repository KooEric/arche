"""The map gallery in docs/examples/gallery: every entry is complete, pinned and carries its licence."""
import json
import re
import struct
from pathlib import Path

GALLERY = Path(__file__).resolve().parents[2] / "docs" / "examples" / "gallery"


def _entries():
    return json.loads((GALLERY / "gallery.json").read_text(encoding="utf-8"))["repos"]


def test_every_entry_has_its_map_report_card_licence_and_source():
    index = (GALLERY / "index.html").read_text(encoding="utf-8")
    for entry in _entries():
        folder = GALLERY / entry["slug"]
        assert re.fullmatch(r"[0-9a-f]{40}", entry["commit"]), entry["slug"]
        for name in ("map.html", "report.html", "card.png", "LICENSE.txt", "source/map.json"):
            assert (folder / name).is_file(), f"{entry['slug']}/{name}"
        png = (folder / "card.png").read_bytes()
        assert png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", png[16:24]) == (1200, 630)
        assert f'href="{entry["slug"]}/map.html"' in index and entry["commit"] in index and entry["license"] in index


def test_gallery_pages_name_no_local_path():
    # An absolute path starts after a quote, a space or a bracket, not inside a relative one like models/staging/tmp/.
    absolute = re.compile(r"(?<![\w./-])/(?:tmp|home|Users|root)/")
    found = [str(page) for page in GALLERY.glob("*/*.html") if absolute.search(page.read_text(encoding="utf-8"))]
    assert found == []
