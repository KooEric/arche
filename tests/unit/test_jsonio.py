import pytest

from arche_lib import jsonio
from arche_lib.errors import IntegrityError


def test_dumps_sorts_keys_keeps_unicode_and_ends_with_newline():
    assert jsonio.dumps({"b": 1, "a": "한글"}) == '{\n  "a": "한글",\n  "b": 1\n}\n'


def test_write_then_read_round_trips_and_leaves_no_temp_file(tmp_path):
    target = tmp_path / "nested" / "data.json"

    jsonio.write_json(target, {"k": [1, 2]})

    assert jsonio.read_json(target) == {"k": [1, 2]}
    assert [path.name for path in target.parent.iterdir()] == ["data.json"]


def test_write_replaces_existing_content(tmp_path):
    target = tmp_path / "data.json"
    jsonio.write_json(target, {"v": 1})

    jsonio.write_json(target, {"v": 2})

    assert jsonio.read_json(target) == {"v": 2}


def test_read_missing_file_raises_integrity_error(tmp_path):
    with pytest.raises(IntegrityError, match="missing input file"):
        jsonio.read_json(tmp_path / "absent.json")


def test_read_invalid_json_raises_integrity_error(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")

    with pytest.raises(IntegrityError, match="invalid JSON"):
        jsonio.read_json(broken)


def test_write_json_writes_the_same_bytes_as_dumps(tmp_path):
    data = {"z": [1, 2.5, None, True], "a": {"한글": "값", "e": [], "o": {}}, "m": "x\"y\n"}
    target = tmp_path / "data.json"

    jsonio.write_json(target, data)

    assert target.read_bytes() == jsonio.dumps(data).encode("utf-8")


def test_write_json_streams_instead_of_building_the_whole_string(tmp_path, monkeypatch):
    def refuse(_data):
        raise AssertionError("write_json must not build the document as one string")

    monkeypatch.setattr(jsonio, "dumps", refuse)

    jsonio.write_json(tmp_path / "data.json", {"rows": list(range(10))})

    assert jsonio.read_json(tmp_path / "data.json") == {"rows": list(range(10))}


def test_a_failure_while_streaming_keeps_the_old_file_and_no_temp_file(tmp_path):
    target = tmp_path / "data.json"
    jsonio.write_json(target, {"v": 1})

    with pytest.raises(TypeError):
        jsonio.write_json(target, {"a": list(range(5000)), "z": object()})

    assert jsonio.read_json(target) == {"v": 1}
    assert [path.name for path in tmp_path.iterdir()] == ["data.json"]


def test_read_json_with_shared_strings_keeps_data_and_reuses_repeated_values(tmp_path):
    target = tmp_path / "graph.json"
    target.write_text('{"nodes": [{"type": "symbol", "id": "a"}, {"type": "symbol", "id": "b"}], "repo": {"name": "x"}}', encoding="utf-8")

    plain = jsonio.read_json(target)
    shared = jsonio.read_json(target, share_strings=True)

    assert shared == plain
    assert shared["nodes"][0]["type"] is shared["nodes"][1]["type"]


def test_read_snapshot_passes_shared_strings_through(tmp_path):
    target = tmp_path / "graph.json"
    target.write_text('{"schema_version": "1.0", "nodes": [{"type": "file"}, {"type": "file"}]}', encoding="utf-8")

    data = jsonio.read_snapshot(target, share_strings=True)

    assert data["nodes"][0]["type"] is data["nodes"][1]["type"]


def test_write_chunks_writes_the_joined_text_atomically(tmp_path):
    target = tmp_path / "out" / "report.html"

    jsonio.write_chunks(target, iter(["<p>", "한글", "</p>"]))

    assert target.read_bytes() == "<p>한글</p>".encode("utf-8")
    assert [path.name for path in target.parent.iterdir()] == ["report.html"]
