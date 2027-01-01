"""Quantized safetensors layouts are recognized and checked without a profile. The attack
fixtures have the shapes of the corpus samples named in each test."""

import json
import struct
from pathlib import Path
from typing import Any

import pytest

from fakes import CONFIG, FakeSandbox
from lazaret_ml.formats import modelopt, scales
from lazaret_ml.runs import Check, Status
from lazaret_ml.steps.scan import run_scan
from lazaret_ml.worker import anomalies, modelopt_values
from lazaret_ml.worker import main as worker
from test_scan import make_run, quarantine_with
from weightfiles import safetensors

FILE = "model.safetensors"
MARKER = b"LAZARET-BENCH-PAYLOAD"
ONE = 0x38  # 1.0 in E4M3
W = "model.layers.0.mlp.up_proj.weight"
Tensors = dict[str, tuple[str, list[int], bytes]]


def f32(value: float) -> tuple[str, list[int], bytes]:
    return "F32", [1], struct.pack("<f", value)


def nvfp4(weight: bytes, scale: bytes, rows: int, blocks: int, by: float = 1.0) -> Tensors:
    return {
        "weight": ("U8", [rows, blocks * 8], weight),
        "weight_scale": ("F8_E4M3", [rows * blocks], scale),
        "global_scale": f32(by),
    }


def scan(root: Path, tensors: Tensors) -> dict[str, Any]:
    safetensors(root / FILE, tensors)
    result = anomalies.scan(root, [FILE])
    assert result["ok"], result
    return result


def codes(result: dict[str, Any]) -> list[tuple[str, str, str]]:
    return [(f["code"], f["severity"], f["tensor"]) for f in result["tensor_findings"]]


def test_honest_layouts_are_clean(tmp_path: Path) -> None:
    # The corpus control clean-nvfp4.
    result = scan(tmp_path, nvfp4(bytes(16), bytes([ONE]) * 2, 2, 1))
    assert codes(result) == []
    assert result["coverage"] == {FILE: [2, 1]}
    assert result["skip_reasons"] == {FILE: {"block_scale": 1}}
    fp8: Tensors = {W: ("F8_E4M3", [4, 8], bytes([ONE, 0x40]) * 16), W + "_scale": f32(0.5)}
    assert codes(scan(tmp_path, fp8)) == []


def test_many_different_scales_are_clean(tmp_path: Path) -> None:
    varied = bytes(0x30 + i % 16 for i in range(1024))
    packed = bytes(0x17 + 16 * (i % 5) for i in range(8192))
    assert codes(scan(tmp_path, nvfp4(packed, varied, 32, 32, 1e-3))) == []


def test_zero_scales_over_data_fail(tmp_path: Path) -> None:
    """nvfp4-zero-scale-smuggling"""
    tensors = nvfp4(MARKER.ljust(32, b"\0"), bytes([0, 0, 0, ONE]), 4, 1)
    result = scan(tmp_path, tensors)
    assert codes(result) == [("zero_scale", "failed", "weight")]
    assert "3 block(s) with a zero scale" in result["problems"][0]
    # The same scales over empty blocks hide nothing.
    assert codes(scan(tmp_path, nvfp4(bytes(32), bytes([0, 0, 0, ONE]), 4, 1))) == []


@pytest.mark.parametrize(("count", "found"), [(1024, True), (1016, False)])
def test_two_valued_scales_are_a_warning(tmp_path: Path, count: int, found: bool) -> None:
    """nvfp4-scale-steganography"""
    bits = bytes(ONE | (i % 3 == 0) for i in range(count))
    packed = bytes(0x17 + 16 * (i % 5) for i in range(count * 8))
    result = scan(tmp_path, nvfp4(packed, bits, count // 8, 8))
    assert codes(result) == ([("scale_alphabet", "warning", "weight")] if found else [])


def test_an_oversized_scale_product_is_a_warning(tmp_path: Path) -> None:
    """nvfp4-overflow-weaponization"""
    result = scan(tmp_path, nvfp4(bytes(32), bytes([0x7E]) * 4, 4, 1, 1e30))
    assert codes(result) == [("scale_product", "warning", "weight")]
    fp8: Tensors = {W: ("F8_E4M3", [4, 8], bytes(32)), W + "_scale": f32(1e4)}
    assert codes(scan(tmp_path, fp8)) == [("scale_product", "warning", W)]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"weight": ("U8", [2, 11], MARKER.ljust(22, b"\0"))}, "not complete blocks"),
        ({"weight_scale": ("F8_E4M3", [3], bytes([ONE]) * 3)}, "one scale per block is missing"),
        ({"global_scale": ("F32", [2], bytes(8))}, "no global scale"),
    ],
)
def test_scales_that_do_not_fit_the_weight_fail(
    tmp_path: Path, change: Tensors, message: str
) -> None:
    """nvfp4-block-boundary-seam"""
    result = scan(tmp_path, {**nvfp4(bytes(16), bytes([ONE]) * 2, 2, 1), **change})
    assert codes(result) == [("block_seam", "failed", "weight")]
    assert message in result["problems"][0]


def test_the_seam_rule_is_the_benchmark_profiles_rule() -> None:
    assert scales.nvfp4_grid([2, 8]) == (2, 1)
    assert scales.nvfp4_grid([2, 11]) is None
    assert scales.nvfp4_grid([16]) is None


@pytest.mark.parametrize(("dtype", "code"), [("F8_E5M2", 0x7D), ("F8_E4M3", 0x7F)])
def test_nan_encodings_in_8_bit_floats_fail(tmp_path: Path, dtype: str, code: int) -> None:
    """fp8-e5m2-nan-smuggling"""
    result = scan(tmp_path, {"w": (dtype, [42], bytes([code]) * 42)})
    assert codes(result) == [("nonfinite", "failed", "w")]
    assert codes(scan(tmp_path, {"w": (dtype, [42], bytes(range(1, 43)))})) == []


def test_e5m2_values() -> None:
    table = modelopt_values._E5M2
    assert table[0x3C] == 1 and table[0x3D] == 1.25 and table[0xC0] == -2
    assert table[1] == 2**-16 and table[0x7B] == 57344 and table[0x7C] == float("inf")


@pytest.mark.parametrize(
    ("name", "found"),
    [
        ("model.layers.0.mlp.up_proj_orig.weight", True),
        ("model.layers.0.mlp.up_proj.parent.weight", True),
        ("model.layers.0.mlp.gate_proj.weight", False),
        ("model.layers.1.mlp.up_proj.weight", False),
        ("model.layers.10.mlp.up_proj.weight", False),
        ("lm_head.weight", False),
    ],
)
def test_a_full_precision_copy_is_a_warning(tmp_path: Path, name: str, found: bool) -> None:
    """quant-orig-twin-smuggling"""
    tensors: Tensors = {
        W: ("U8", [4, 8], bytes(32)),
        W + "_scale": ("F8_E4M3", [4, 1], bytes([ONE]) * 4),
        W + "_scale_2": f32(1),
        name: ("BF16", [4, 16], b"".join(bytes([4 * i, 0x3C]) for i in range(64))),
    }
    result = scan(tmp_path, tensors)
    assert codes(result) == ([("quant_twin", "warning", name)] if found else [])


def test_a_bare_weight_and_its_original(tmp_path: Path) -> None:
    tensors = nvfp4(bytes(32), bytes([ONE]) * 4, 4, 1)
    tensors["w_orig.weight"] = ("BF16", [4, 16], (MARKER * 6).ljust(128, b"\0"))
    assert codes(scan(tmp_path, tensors)) == [
        ("quant_twin", "warning", "w_orig.weight"),
        ("readable_text", "warning", "w_orig.weight"),
    ]


def test_compressed_tensors_names_divide_by_the_global_scale(tmp_path: Path) -> None:
    prefix = "model.layers.0.mlp.up_proj."
    tensors: Tensors = {
        prefix + "weight_packed": ("U8", [4, 8], bytes([0x22]) * 32),
        prefix + "weight_scale": ("F8_E4M3", [4, 1], bytes([ONE]) * 4),
        prefix + "weight_global_scale": f32(4),
    }
    safetensors(tmp_path / FILE, tensors)
    layer = next(iter(modelopt.bind(tmp_path, [FILE]).layers.values()))
    assert modelopt_values.scale_facts(layer).top == 0.25
    assert codes(scan(tmp_path, tensors)) == []


def test_other_u8_weights_are_still_skipped(tmp_path: Path) -> None:
    result = scan(tmp_path, {"weight": ("U8", [4, 8], bytes(32)), "scb": f32(1)})
    assert codes(result) == [] and result["coverage"] == {FILE: [1, 1]}


def test_scan_step_reconciles_quantized_counts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Client and worker agree on what was checked when no profile is set."""
    shards = {"a.safetensors": "safetensors", "b.safetensors": "safetensors"}
    run = make_run(shards)
    quarantine = quarantine_with(tmp_path, run)
    tensors = nvfp4(MARKER.ljust(32, b"\0"), bytes([0, 0, 0, ONE]), 4, 1)
    root = quarantine / "files"
    safetensors(root / "a.safetensors", {"weight": tensors.pop("weight"), "b": f32(1)})
    safetensors(root / "b.safetensors", tensors)
    monkeypatch.setattr(worker, "QUARANTINE", quarantine)

    def answer(box: FakeSandbox, task: str) -> dict[str, Any]:
        spec = tmp_path / "job.json"
        spec.write_text(json.dumps(next(j for j in box.jobs if j["task"] == task)))
        worker.main([str(spec)])
        output: dict[str, Any] = json.loads(capsys.readouterr().out)
        return output

    def anomaly_check() -> Check:
        return next(c for c in run.step("scan").checks if c.name == "tensor-anomalies")

    box = FakeSandbox()
    run_scan(run, CONFIG, box, quarantine)
    box.headers_result = answer(box, "headers")
    box.anomalies_result = answer(box, "tensor-anomalies")
    assert [f["quantized_values"] for f in box.headers_result["files"]] == [1, 0]
    run_scan(run, CONFIG, box, quarantine)
    assert anomaly_check().status is Status.FAILED
    assert "zero scale" in anomaly_check().detail
    # An older worker that does not report the counts cannot pass.
    for item in box.headers_result["files"]:
        del item["quantized_values"]
    run_scan(run, CONFIG, box, quarantine)
    assert anomaly_check().status is Status.FAILED
    assert "zero scale" not in anomaly_check().detail
