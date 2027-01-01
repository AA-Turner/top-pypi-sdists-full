"""Small GGUF fixtures exercise the same decoder used inside the worker."""

import json
import struct
from pathlib import Path

import pytest

from fakes import FakeSandbox
from lazaret_ml.formats.gguf_file import GGML_TYPES
from lazaret_ml.runs import Status
from lazaret_ml.steps.scan import TENSOR_ANOMALIES
from lazaret_ml.worker import anomalies, gguf_values
from lazaret_ml.worker import main as worker
from test_scan import make_run, scan, statuses
from weightfiles import gguf, safetensors

FILE = "model.gguf"
QUANTS = [kind for kind, t in GGML_TYPES.items() if t.layout]


@pytest.mark.parametrize("kind", QUANTS)
def test_quantized_values_and_scales(tmp_path: Path, kind: int) -> None:
    t = GGML_TYPES[kind]
    assert t.layout is not None
    block = bytearray(t.size)
    dims = (t.block, 1024 // t.block)

    def check() -> dict[str, object]:
        gguf(tmp_path / FILE, [("blk.0.weight", dims, kind, bytes(block) * dims[1])])
        return anomalies.scan(tmp_path, [FILE])

    result = check()
    assert result["coverage"] == {FILE: [1, 0]}
    assert "all zero" in str(result["warnings"])
    if t.layout.packed_scale is not None:
        at = t.layout.packed_scale
        struct.pack_into("<4H", block, at, 0, 0, 0xC000, 0x7000)
    else:
        struct.pack_into("<H", block, t.layout.scales[0][0], 0x7C00)
    assert check()["problems"]


@pytest.mark.parametrize(
    "kind,bad",
    [
        (0, struct.pack("<f", float("nan"))),
        (1, b"\x00\x7c"),
        (28, struct.pack("<d", float("inf"))),
        (30, b"\x80\x7f"),
    ],
)
def test_float_tensor_offsets(tmp_path: Path, kind: int, bad: bytes) -> None:
    gguf(tmp_path / FILE, [("ids", (1,), 24, b"x"), ("bias", (2,), kind, bytes(len(bad)) + bad)])
    result = anomalies.scan(tmp_path, [FILE])
    assert result["coverage"] == {FILE: [1, 1]}
    assert result["skip_reasons"] == {FILE: {"unsupported_dtype": 1}}
    assert "bias" in result["problems"][0]


def test_model_boundaries(tmp_path: Path) -> None:
    block = struct.pack("<e", 0.5) + bytes(range(32))
    weights = block * 32
    gguf(tmp_path / FILE, [(f"blk.{i}.weight", (32, 32), 8, weights) for i in [0, 1]])
    gguf(tmp_path / "other.gguf", [("blk.2.weight", (32, 32), 8, weights)])
    safetensors(tmp_path / "m.safetensors", {"w": ("F32", [1], bytes(4))})
    result = anomalies.scan(tmp_path, [FILE, "other.gguf", "m.safetensors"])
    assert result["coverage"] == {FILE: [2, 0], "other.gguf": [1, 0], "m.safetensors": [1, 0]}
    assert len(result["warnings"]) == 1
    assert "identical" in result["warnings"][0] and "other.gguf" not in result["warnings"][0]


def test_bad_files(tmp_path: Path) -> None:
    gguf(tmp_path / FILE, [("bad", (32,), 8, bytes(33))])
    assert anomalies.scan(tmp_path, [FILE])["ok"] is False
    assert anomalies.scan(tmp_path, ["../model.gguf"])["ok"] is False


def test_scan_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    gguf(tmp_path / "files" / FILE, [("q", (32,), 8, struct.pack("<e", float("nan")) + bytes(32))])
    monkeypatch.setattr(worker, "QUARANTINE", tmp_path)
    spec = tmp_path / "job.json"
    spec.write_text(json.dumps({"task": TENSOR_ANOMALIES, "files": [FILE]}))
    worker.main([str(spec)])
    result = json.loads(capsys.readouterr().out)
    box = FakeSandbox(anomalies_result=result)
    run = scan(tmp_path / "bad", make_run({FILE: "gguf"}, ()), box)
    assert statuses(run)[TENSOR_ANOMALIES] is Status.FAILED
    assert result["problems"]
    assert "gguf-headers" in box.read_only_jobs and TENSOR_ANOMALIES in box.read_only_jobs
    result.update(coverage={FILE: [0, 1]}, problems=[])
    run = scan(tmp_path / "missing", make_run({FILE: "gguf"}, ()), box)
    assert statuses(run)[TENSOR_ANOMALIES] is Status.FAILED


def test_chunk_boundaries_and_signed_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gguf_values, "CHUNK_ITEMS", 33)
    block = struct.pack("<e", 0.5) + bytes([0, 1, 255, 128]) * 8
    gguf(tmp_path / FILE, [("w", (32, 3), 8, block * 3)])
    _, _, entry = next(gguf_values.entries(tmp_path, FILE))
    chunks = list(gguf_values.chunks(entry, None))
    assert len(chunks) == 3
    for chunk in chunks:
        assert chunk.tolist() == [0, 0.5, -0.5, -64] * 8
    bad = struct.pack("<e", float("nan")) + bytes(32)
    gguf(tmp_path / FILE, [("w", (32, 3), 8, block * 2 + bad)])
    assert anomalies.scan(tmp_path, [FILE])["problems"]


def test_header_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = gguf(
        tmp_path / "files" / FILE,
        [("q", (32,), 8, bytes(34)), ("ids", (1,), 24, b"x"), ("bias", (1,), 0, bytes(4))],
    )
    monkeypatch.setattr(worker, "QUARANTINE", tmp_path)
    spec = tmp_path / "headers.json"
    spec.write_text(json.dumps({"task": "gguf-headers", "files": [FILE]}))
    worker.main([str(spec)])
    result = json.loads(capsys.readouterr().out)
    assert result["coverage"] == {FILE: [2, 1]}
    target.write_bytes(target.read_bytes()[:-1])
    worker.main([str(spec)])
    assert not json.loads(capsys.readouterr().out)["ok"]


def test_left_out_gguf(tmp_path: Path) -> None:
    box = FakeSandbox()
    scan(tmp_path, make_run({FILE: "gguf"}, (FILE,)), box)
    assert "gguf-headers" not in box.read_only_jobs and TENSOR_ANOMALIES not in box.read_only_jobs
