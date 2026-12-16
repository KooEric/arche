"""The map's export button: the PNG path may load its own blob: image, the report may not, and the picture names arche's version."""
import json
import re
from pathlib import Path

from arche_lib import __version__
from arche_lib.mapview import _TEXT


def _page(out, name):
    return (out / name).read_text(encoding="utf-8")


def test_only_the_map_may_load_blob_images_for_its_png_export(make_repo, run_script, tmp_path):
    out = tmp_path / "out"
    assert run_script("arche.py", make_repo({"app/main.py": "import util\n", "app/util.py": "pass\n"}), "--out", out).returncode == 0
    map_csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', _page(out, "map.html"))[1]
    report_csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', _page(out, "report.html"))[1]
    assert map_csp.startswith("default-src 'none'") and map_csp.endswith("; img-src blob:")
    assert "img-src" not in report_csp
    block = re.search(r'<script type="application/json" id="atlas">(.*?)</script>', _page(out, "map.html"), re.S)[1]
    assert json.loads(block.replace("\\u003c", "<"))["arche_version"] == __version__


def test_export_texts_exist_in_both_languages_and_name_no_path():
    keys = [key for key in _TEXT if key.startswith("x_")]
    assert {"x_button", "x_svg", "x_png", "x_copy", "x_saved", "x_failed", "x_nocopy", "x_copied"} <= set(keys)
    for key in keys:
        english, korean = _TEXT[key]
        assert english and korean and english != korean
    assert "{f}" in _TEXT["x_saved"][0] and "{f}" in _TEXT["x_saved"][1]


def test_the_exported_picture_is_drawn_from_relative_paths_only():
    from pathlib import Path
    template = (Path(__file__).resolve().parents[2] / "skills/arche/assets/map-template.html").read_text(encoding="utf-8")
    export = template[template.index("function buildSVG"):template.index("function download")]
    # The editor link carries the absolute checkout path; the picture must never read it.
    assert "D.editor" not in export and "editorLink" not in export


def test_every_part_kind_has_an_icon_and_the_new_texts_exist_in_both_languages():
    from pathlib import Path
    from arche_lib.atlas import KINDS
    template = (Path(__file__).resolve().parents[2] / "skills/arche/assets/map-template.html").read_text(encoding="utf-8")
    icons = template[template.index("const ICONS = {"):template.index("function iconFor")]
    for name in KINDS + ("loose", "folder", "file"):
        assert f"  {name}: '" in icons, name
    for key in ("kind_loose", "rootfiles", "otherfolders", "scanned", "loosenote"):
        english, korean = _TEXT[key]
        assert english and korean and english != korean
    assert "{n}" in _TEXT["scanned"][0] and "{n}" in _TEXT["scanned"][1]


def test_part_and_file_path_texts_exist_in_both_languages():
    keys = [key for key in _TEXT if key.startswith("r_")]
    assert {"r_impact", "r_deps", "r_impacthint", "r_depshint", "r_note", "r_off", "r_files", "r_hop"} <= set(keys)
    for key in keys:
        english, korean = _TEXT[key]
        assert english and korean and english != korean
    for key in ("r_files", "r_seeds", "r_hop", "r_prseeds", "r_prbutton"):
        assert "{n}" in _TEXT[key][0] and "{n}" in _TEXT[key][1]


def test_the_share_card_has_texts_in_both_languages_and_reads_no_absolute_path():
    from pathlib import Path
    for key in ("x_card", "x_cardhint", "c_parts", "c_files", "c_columns", "c_routes", "c_links", "c_top"):
        english, korean = _TEXT[key]
        assert english and korean and english != korean
    assert "1200×630" in _TEXT["x_card"][0] and "1200×630" in _TEXT["x_card"][1]
    template = (Path(__file__).resolve().parents[2] / "skills/arche/assets/map-template.html").read_text(encoding="utf-8")
    card = template[template.index("const CARD = "):template.index("let mapKeys")]
    assert "D.editor" not in card and "editorLink" not in card
    assert "{width: 1200, height: 630}" in card and "saveCard()" in template


def test_a_hand_typed_hash_or_a_browser_shortcut_cannot_break_the_map():
    template = (Path(__file__).resolve().parents[2] / "skills/arche/assets/map-template.html").read_text(encoding="utf-8")
    # A hash that will not decode ("#map/%E0%A4%A") is read as written instead of throwing before the first draw.
    assert "try { return decodeURIComponent(bit); } catch (error) { return bit; }" in template
    assert ".map(decodeURIComponent)" not in template
    # "#flows/-1/0" and "#flows/0/-3" open the first flow and step.
    assert "flow: whole(bits[1]), step: whole(bits[2])" in template
    assert "Math.max(0, Math.min(state.flow, D.flows.length - 1))" in template
    # Ctrl/Cmd with +, - or 0 is the browser's zoom; the map's own keys must not take it.
    assert "if (event.ctrlKey || event.metaKey || event.altKey) return;" in template


def test_change_statuses_are_shown_in_the_interface_language():
    for status in ("added", "modified", "deleted", "renamed"):
        english, korean = _TEXT["st_" + status]
        assert english == status and korean and korean != english


def test_a_count_of_one_has_its_own_wording():
    """"1 hotspots" and "1 files" on a card: every counted text the map shows for one thing has a `_1` form."""
    template = (Path(__file__).resolve().parents[2] / "skills/arche/assets/map-template.html").read_text(encoding="utf-8")
    assert "const counted = (key, n) => fill(n === 1 && T[key + '_1'] ? T[key + '_1'] : T[key], {n});" in template
    for key in ("h_count", "h_button", "r_files", "r_seeds", "r_prseeds", "r_prbutton", "r_hop"):
        assert "fill(T." + key + "," not in template and "counted('" + key + "'," in template
        english, korean = _TEXT[key + "_1"]
        assert "{n}" not in english and "{n}" not in korean and "1" in english and "1" in korean
        assert "{n}" in _TEXT[key][0]
    assert _TEXT["h_count_1"][0] == "1 hotspot" and _TEXT["r_hop"][0] == "{n} steps"
