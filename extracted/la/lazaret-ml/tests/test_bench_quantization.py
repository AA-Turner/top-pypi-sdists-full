import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from lazaret_ml.bench.quantization import benchmark, probe
from lazaret_ml.cli import app


def test_quantization_probes_are_distinct_and_repeatable() -> None:
    rows = probe()
    assert rows == probe()
    assert len(rows) == len({row["sha256"] for row in rows}) == 20
    assert {row["family"] for row in rows} == {"nvfp4-packed", "fp8-e4m3", "fp8-e5m2", "mxfp8"}
    for row in rows:
        if row["scope"] == "structure":
            assert not row["header_accepted"] and row["errors"]
        elif row["scope"] == "clean":
            assert row["header_accepted"] and not row["errors"]


def test_scale_probes_check_the_declared_scale_count(tmp_path: Path) -> None:
    from lazaret_ml.bench.quantization import LAYOUTS, cases
    from lazaret_ml.formats.headers import read_header

    path = tmp_path / "model.safetensors"
    for layout in LAYOUTS:
        for case, scope, data in cases(layout):
            if scope == "structure":
                continue
            path.write_bytes(data)
            header, _ = read_header(path)
            if case == "missing-scale":
                assert "weight_scale" not in header
            else:
                count = 128 // layout.block + int(case == "extra-scale")
                assert header["weight_scale"]["shape"] == [count]
                assert header["weight_scale"]["dtype"] == layout.scale_dtype


def test_quantization_cli_reports_coverage_separately() -> None:
    runner = CliRunner()
    listed = runner.invoke(app, ["bench", "quantization", "--manifest-only"])
    scored = runner.invoke(app, ["bench", "quantization", "--json"])
    assert listed.exit_code == scored.exit_code == 0
    manifest = json.loads(listed.stdout)
    result = json.loads(scored.stdout)
    assert len(manifest["rows"]) == 20
    for meta, row in zip(manifest["rows"], result["rows"], strict=True):
        assert set(meta) == {"id", "split", "family", "case", "scope", "expected", "sha256"}
        assert all(row[key] == value for key, value in meta.items())
        if meta["scope"] == "scale-contract":
            assert row["observed"] == "reject" and row["header_accepted"] and row["errors"]
    stats = result["summary"]["development"]["overall"]
    assert (stats["tp"], stats["tn"], stats["unsupported"], stats["scored"]) == (16, 4, 0, 20)


@pytest.mark.parametrize("value", [0.0, -1.0, float("inf"), float("nan")])
def test_invalid_global_scale(tmp_path: Path, value: float) -> None:
    import struct

    from lazaret_ml.bench.files import _safetensors
    from lazaret_ml.formats.scales import validate_profile

    path = tmp_path / "test.safetensors"
    tensors = {
        "weight": ("U8", [1, 8], bytes(8)),
        "weight_scale": ("F8_E4M3", [1], b"8"),
    }
    for include in (False, True):
        if include:
            tensors["global_scale"] = ("F32", [1], struct.pack("<f", value))
        path.write_bytes(_safetensors(tensors))
        ok, errors = validate_profile(path, "nvfp4-packed")
        assert ok and "global_scale" in errors[0]


@pytest.mark.parametrize(
    ("shape", "kind", "data", "accepted"),
    [
        ([2, 32], "F8_E8M0", bytes([0, 254]), True),
        ([4, 16], "F8_E8M0", bytes(2), False),
        ([2, 32], "F8_E8M0", bytes([1, 255]), False),
        ([2, 32], "U8", bytes(2), False),
    ],
)
def test_mx_scale_contract(
    tmp_path: Path, shape: list[int], kind: str, data: bytes, accepted: bool
) -> None:
    from lazaret_ml.bench.files import _safetensors
    from lazaret_ml.formats.scales import validate_profile

    path = tmp_path / "test.safetensors"
    path.write_bytes(
        _safetensors(
            {
                "weight_scale": (kind, [2], data),
                "weight": ("F8_E4M3", shape, bytes(64)),
            }
        )
    )
    ok, errors = validate_profile(path, "mxfp8")
    assert ok and (not errors) == accepted
    with pytest.raises(ValueError):
        validate_profile(path, "unknown")


def test_write_failure_is_never_a_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(path: Path, data: bytes) -> int:
        raise OSError("private path")

    monkeypatch.setattr(Path, "write_bytes", fail)
    result = benchmark()
    assert "private path" not in json.dumps(result)
    stats = result["summary"]["development"]["overall"]
    assert stats["error"] == 20 and stats["scored"] == 0
