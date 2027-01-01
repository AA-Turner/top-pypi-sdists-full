"""Strict safetensors header validation, on small synthetic files."""

import json
import struct
from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.formats.headers import MAX_HEADER_BYTES, validate, validate_file
from lazaret_ml.worker import main as worker


def tensor(begin: int, end: int, shape: list[int], dtype: str = "F32") -> dict[str, Any]:
    return {"dtype": dtype, "shape": shape, "data_offsets": [begin, end]}


def write(path: Path, header: dict[str, Any] | bytes, data: bytes = b"", pad: int = 0) -> Path:
    raw = header if isinstance(header, bytes) else json.dumps(header).encode()
    raw += b" " * pad
    path.write_bytes(struct.pack("<Q", len(raw)) + raw + data)
    return path


GOOD = {
    "__metadata__": {"format": "pt"},
    "a": tensor(0, 16, [2, 2]),
    "b": tensor(16, 24, [4], "BF16"),
    "empty": tensor(24, 24, [0, 3]),
}


def errors(path: Path) -> list[str]:
    return validate_file(path, path.name).errors


def test_good_file(tmp_path: Path) -> None:
    report = validate_file(write(tmp_path / "m.safetensors", GOOD, bytes(24), pad=7), "m")
    assert report.ok, report.errors
    assert report.tensors == 3


@pytest.mark.parametrize(
    ("header", "data", "message"),
    [
        ({"a": tensor(0, 4096, [2, 2])}, bytes(16), "needs 16"),
        ({"a": tensor(0, 16, [2, 2])}, bytes(16) + b"MZ payload", "10 bytes after the last tensor"),
        ({"a": tensor(0, 16, [2, 2]), "b": tensor(8, 24, [4])}, bytes(24), "overlaps"),
        ({"a": tensor(4, 20, [2, 2])}, bytes(20), "leaves a gap"),
        ({"a": tensor(0, 16, [2, 2], "PICKLE")}, bytes(16), "unknown dtype"),
        ({"a": {**tensor(0, 16, [2, 2]), "dtype": []}}, bytes(16), "unknown dtype"),
        ({"a": tensor(0, 16, [2, -2])}, bytes(16), "non-negative"),
        ({"a": tensor(0, 16, [2, 2.0])}, bytes(16), "non-negative"),  # type: ignore[list-item]
        ({"a": tensor(0, 16, [True, 2])}, bytes(16), "non-negative"),
        (
            {"a": {"dtype": "F32", "shape": [4], "data_offsets": [0, 16], "x": 1}},
            bytes(16),
            "exactly",
        ),
        ({"a": tensor(16, 0, [4])}, bytes(16), "begin <= end"),
        ({"a": tensor(0, 1, [1], "F4")}, bytes(1), "whole bytes"),
        ({"__metadata__": {"k": 1}, "a": tensor(0, 4, [1])}, bytes(4), "strings to strings"),
        ({"a": tensor(0, 32, [2, 2])}, bytes(16), "needs 16"),
    ],
)
def test_bad_tensors(tmp_path: Path, header: dict[str, Any], data: bytes, message: str) -> None:
    found = errors(write(tmp_path / "m.safetensors", header, data))
    assert any(message in e for e in found), found


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        (b'{"a": 1, "a": 2}', "duplicate key"),
        (b'{"a": NaN}', "not valid JSON"),
        (b"[1, 2]", "start with '{'"),
        (b"{not json", "not JSON"),
        (b'{"a": "\xff"}', "not UTF-8"),
        (b"{" + b'"a":' * 0 + b'"x": ' + b"[" * 100_000 + b"]" * 100_000 + b"}", "nested"),
    ],
)
def test_bad_json(tmp_path: Path, raw: bytes, message: str) -> None:
    found = errors(write(tmp_path / "m.safetensors", raw))
    assert any(message in e for e in found), found


def test_header_length_checks(tmp_path: Path) -> None:
    short = tmp_path / "short.safetensors"
    short.write_bytes(b"\x01\x02")
    assert "shorter than" in errors(short)[0]
    huge = tmp_path / "huge.safetensors"
    huge.write_bytes(struct.pack("<Q", MAX_HEADER_BYTES + 1) + b"{}")
    assert "not sane" in errors(huge)[0]
    past = tmp_path / "past.safetensors"
    past.write_bytes(struct.pack("<Q", 1000) + b"{}")
    assert "past the end" in errors(past)[0]
    zero = tmp_path / "zero.safetensors"
    zero.write_bytes(struct.pack("<Q", 0))
    assert "not sane" in errors(zero)[0]


def test_sharded_index(tmp_path: Path) -> None:
    write(tmp_path / "model-1.safetensors", {"a": tensor(0, 4, [1])}, bytes(4))
    write(tmp_path / "model-2.safetensors", {"b": tensor(0, 4, [1])}, bytes(4))
    index = tmp_path / "model.safetensors.index.json"
    files = ["model-1.safetensors", "model-2.safetensors", index.name]

    index.write_text(json.dumps({"weight_map": {"a": files[0], "b": files[1]}}))
    assert validate(tmp_path, files)["ok"] is True

    index.write_text(json.dumps({"weight_map": {"a": files[1], "b": files[1]}}))
    result = validate(tmp_path, files)
    assert result["ok"] is False
    assert "a is not in model-2.safetensors" in result["index_errors"][0]

    index.write_text(json.dumps({"weight_map": {"a": files[0]}}))
    assert "does not list" in validate(tmp_path, files)["index_errors"][0]

    index.write_text(json.dumps({"weight_map": {"a": files[0], "b": "../evil.safetensors"}}))
    assert "not in the model" in validate(tmp_path, files)["index_errors"][0]

    index.write_text(json.dumps({"weight_map": ["a"]}))
    assert "weight_map" in validate(tmp_path, files)["index_errors"][0]


def test_index_in_a_subfolder(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    write(tmp_path / "sub" / "m-1.safetensors", {"a": tensor(0, 4, [1])}, bytes(4))
    (tmp_path / "sub" / "model.safetensors.index.json").write_text(
        json.dumps({"weight_map": {"a": "m-1.safetensors"}})
    )
    result = validate(tmp_path, ["sub/m-1.safetensors", "sub/model.safetensors.index.json"])
    assert result["ok"] is True, result


def test_worker_headers_task(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    files = tmp_path / "files"
    files.mkdir()
    write(files / "m.safetensors", {"a": tensor(0, 4, [1])}, bytes(4) + b"!")
    monkeypatch.setattr(worker, "QUARANTINE", tmp_path)
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"task": "headers", "files": ["m.safetensors"]}))
    worker.main([str(job)])
    output = json.loads(capsys.readouterr().out)
    assert output["ok"] is False
    assert output["files"][0]["errors"] == ["1 bytes after the last tensor"]


def test_selftest_checks_the_one_writable_folder(tmp_path: Path) -> None:
    assert worker._folder_writable(tmp_path, "rebuilt").ok is False  # not there
    (tmp_path / "rebuilt").mkdir()
    result = worker._folder_writable(tmp_path, "rebuilt")
    assert result.ok and result.name == "rebuilt-writable"
    assert not (tmp_path / "rebuilt" / ".selftest").exists()


def test_selftest_read_only_quarantine(tmp_path: Path) -> None:
    result = worker._quarantine_read_only(tmp_path / "missing")
    assert not result.ok
    assert worker._quarantine_read_only(tmp_path).ok is False
