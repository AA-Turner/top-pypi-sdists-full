"""ModelOpt linear weight validation in the read-only worker."""

import json
import struct
from pathlib import Path

import pytest

from fakes import CONFIG, FakeSandbox
from lazaret_ml.formats import modelopt
from lazaret_ml.runs import Status
from lazaret_ml.steps.scan import run_scan
from lazaret_ml.worker import anomalies, modelopt_values
from lazaret_ml.worker import main as worker
from test_scan import make_run, quarantine_with
from weightfiles import safetensors

ONE = struct.pack("<f", 1)
W = "model.layers.2.mlp.up_proj.weight"
WEIGHTS = {"a.safetensors": "safetensors", "b.safetensors": "safetensors"}


@pytest.mark.parametrize("profile", ["nvfp4", "fp8"])
def test_worker_scan_across_shards(
    profile: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run = make_run(WEIGHTS)
    q = quarantine_with(tmp_path, run)
    root = q / "files"
    if profile == "nvfp4":
        safetensors(root / "a.safetensors", {W: ("U8", [2, 16], bytes(32))})
        safetensors(
            root / "b.safetensors",
            {W + "_scale": ("F8_E4M3", [2, 2], b"8888"), W + "_scale_2": ("F32", [], ONE)},
        )
    else:
        safetensors(root / "a.safetensors", {W: ("F8_E4M3", [2, 16], bytes(32))})
        safetensors(root / "b.safetensors", {W + "_scale": ("F32", [1], ONE)})
    config = CONFIG.model_copy(
        update={"scan": CONFIG.scan.model_copy(update={"modelopt": profile})}
    )
    sandbox = FakeSandbox()
    run_scan(run, config, sandbox, q)
    assert next(c for c in run.step("scan").checks if c.name == "headers").status is Status.FAILED
    job = next(j for j in sandbox.jobs if j["task"] == "headers")
    monkeypatch.setattr(worker, "QUARANTINE", q)
    spec = tmp_path / "job.json"
    spec.write_text(json.dumps(job))
    worker.main([str(spec)])
    result = json.loads(capsys.readouterr().out)
    assert result["ok"] and result["layers"] == 1
    sandbox.headers_result = result
    run_scan(run, config, sandbox, q)
    assert next(c for c in run.step("scan").checks if c.name == "headers").status is Status.PASSED

    def status() -> Status:
        return next(c for c in run.step("scan").checks if c.name == "tensor-anomalies").status

    assert status() is Status.PASSED
    task = next(j for j in sandbox.jobs if j["task"] == "tensor-anomalies")
    assert task["modelopt"] == profile
    spec.write_text(json.dumps(task))
    worker.main([str(spec)])
    values = json.loads(capsys.readouterr().out)
    assert values["coverage"]["a.safetensors"] == [1, 0]
    if profile == "nvfp4":
        assert values["skip_reasons"] == {"b.safetensors": {"block_scale": 1}}
    values["coverage"]["a.safetensors"] = [0, 1]
    sandbox.anomalies_result = values
    run_scan(run, config, sandbox, q)
    assert status() is Status.FAILED
    result["layers"] += 1
    run_scan(run, config, sandbox, q)
    assert next(c for c in run.step("scan").checks if c.name == "headers").status is Status.FAILED
    spec.write_text(json.dumps(job))
    safetensors(root / "b.safetensors", {W + "_scale": ("F32", [], bytes(4))})
    worker.main([str(spec)])
    result = json.loads(capsys.readouterr().out)
    assert not result["ok"] and "ModelOpt" in result["index_errors"][0]


@pytest.mark.parametrize("raw", [0x7F, 0x80, 0xFF])
def test_invalid_block_scale(raw: int, tmp_path: Path) -> None:
    safetensors(
        tmp_path / "a.safetensors",
        {
            W: ("U8", [1, 8], bytes(8)),
            W + "_scale": ("F8_E4M3", [1, 1], bytes([raw])),
            W + "_scale_2": ("F32", [], ONE),
        },
    )
    with pytest.raises(ValueError, match="block scales"):
        modelopt.validate(tmp_path, ["a.safetensors"], "nvfp4")


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1.0, 0.0])
def test_invalid_scalar(value: float, tmp_path: Path) -> None:
    safetensors(
        tmp_path / "a.safetensors",
        {W: ("F8_E4M3", [1, 8], bytes(8)), W + "_scale": ("F32", [], struct.pack("<f", value))},
    )
    with pytest.raises(ValueError, match="FP8"):
        modelopt.validate(tmp_path, ["a.safetensors"], "fp8")


def test_invalid_optional_input_scale(tmp_path: Path) -> None:
    safetensors(
        tmp_path / "a.safetensors",
        {
            W: ("F8_E4M3", [1, 2], bytes(2)),
            W + "_scale": ("F32", [], ONE),
            W.removesuffix("weight") + "input_scale": ("F32", [], bytes(4)),
        },
    )
    with pytest.raises(ValueError, match="input scale"):
        modelopt.validate(tmp_path, ["a.safetensors"], "fp8")


def test_duplicate_and_unmatched(tmp_path: Path) -> None:
    for name in WEIGHTS:
        safetensors(
            tmp_path / name, {W: ("F8_E4M3", [1, 2], bytes(2)), W + "_scale": ("F32", [], ONE)}
        )
    with pytest.raises(ValueError, match="duplicate"):
        modelopt.validate(tmp_path, list(WEIGHTS), "fp8")
    safetensors(tmp_path / "b.safetensors", {"other.weight_scale": ("F32", [], ONE)})
    with pytest.raises(ValueError, match="unmatched"):
        modelopt.validate(tmp_path, list(WEIGHTS), "fp8")


@pytest.mark.parametrize("profile", ["nvfp4", "fp8"])
def test_rebuild_preserves_weights_and_scales(tmp_path: Path, profile: str) -> None:
    from lazaret_ml.formats.tensors import read_safetensors
    from lazaret_ml.worker.rebuild import rebuild_one

    name = "model.safetensors"
    source = tmp_path / "files"
    target = tmp_path / "rebuilt"
    source.mkdir()
    if profile == "nvfp4":
        safetensors(
            source / name,
            {
                W: ("U8", [1, 8], bytes(range(8))),
                W + "_scale": ("F8_E4M3", [1, 1], b"8"),
                W + "_scale_2": ("F32", [], ONE),
            },
        )
    else:
        safetensors(
            source / name, {W: ("F8_E4M3", [1, 8], bytes(range(8))), W + "_scale": ("F32", [], ONE)}
        )
    job = {"kind": "safetensors", "source": name, "target": name}
    result = rebuild_one(source, target, job)
    assert result["ok"], result
    assert modelopt.validate(target, [name], profile) == 1
    assert list(read_safetensors(source / name)[1]) == list(read_safetensors(target / name)[1])


def test_nvfp4_blocks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(modelopt_values, "BLOCKS", 1)
    packed = bytes.fromhex("10 32 54 76 98 ba dc fe")
    safetensors(tmp_path / "a.safetensors", {W: ("U8", [1, 16], packed * 2)})
    safetensors(
        tmp_path / "b.safetensors",
        {
            W + "_scale": ("F8_E4M3", [1, 2], bytes([0x30, 0x40])),
            W + "_scale_2": ("F32", [], struct.pack("<f", 2)),
        },
    )
    layer = next(iter(modelopt.layers(tmp_path, list(WEIGHTS), "nvfp4").values()))
    expected = [0, 0.5, 1, 1.5, 2, 3, 4, 6, 0, -0.5, -1, -1.5, -2, -3, -4, -6]
    assert [c.tolist() for c in modelopt_values.chunks(layer)] == [
        expected,
        [4 * x for x in expected],
    ]
    with layer.scale.path.open("r+b") as stream:
        stream.truncate(layer.scale.start + 1)
    with pytest.raises(OSError, match="incomplete"):
        list(modelopt_values.chunks(layer))


def test_fp8_values(tmp_path: Path) -> None:
    name = "a.safetensors"
    codes = bytes([0, 128, 1, 7, 8, 56, 184, 126, 254])
    safetensors(
        tmp_path / name,
        {W: ("F8_E4M3", [1, len(codes)], codes), W + "_scale": ("F32", [], struct.pack("<f", 0.5))},
    )
    layer = next(iter(modelopt.layers(tmp_path, [name], "fp8").values()))
    assert next(modelopt_values.chunks(layer)).tolist() == [
        0,
        0,
        1 / 1024,
        7 / 1024,
        1 / 128,
        0.5,
        -0.5,
        224,
        -224,
    ]


@pytest.mark.parametrize(("code", "factor"), [(127, 1.0), (255, 1.0), (126, 1e38)])
def test_nonfinite_tail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: int, factor: float
) -> None:
    monkeypatch.setattr(modelopt_values, "BLOCKS", 1)
    name = "a.safetensors"
    safetensors(
        tmp_path / name,
        {
            W: ("F8_E4M3", [1, 17], bytes(16) + bytes([code])),
            W + "_scale": ("F32", [], struct.pack("<f", factor)),
        },
    )
    result = anomalies.scan(tmp_path, [name], profile="fp8")
    assert "NaN or infinity" in result["problems"][0]


# Zero scales are refused since the corpus sample nvfp4-zero-scale-smuggling.
@pytest.mark.parametrize(("last", "message"), [(0, "zero scale"), (56, "peak magnitude")])
def test_nvfp4_scale_changes_finding(tmp_path: Path, last: int, message: str) -> None:
    name = "a.safetensors"
    safetensors(
        tmp_path / name,
        {
            W: ("U8", [1, 2048], bytes(2047) + bytes([7])),
            W + "_scale": ("F8_E4M3", [1, 256], bytes([56]) * 255 + bytes([last])),
            W + "_scale_2": ("F32", [], ONE),
        },
    )
    plain = anomalies.scan(tmp_path, [name])
    assert plain["coverage"][name] == [2, 1]
    assert any(message in line for line in plain["problems"] + plain["warnings"])
    selected = anomalies.scan(tmp_path, [name], profile="nvfp4")
    assert selected["ok"] is (last != 0)
    if last:
        assert selected == plain


def test_layer_comparison_includes_scale(tmp_path: Path) -> None:
    files = []
    for i, factor in enumerate([1, 1, 2, 3, 128]):
        name = f"{i}.safetensors"
        files.append(name)
        key = W.replace(".2.", f".{i}.")
        safetensors(
            tmp_path / name,
            {
                key: ("F8_E4M3", [32, 32], bytes([56, 184]) * 512),
                key + "_scale": ("F32", [], struct.pack("<f", factor)),
            },
        )
    warnings = anomalies.scan(tmp_path, files, profile="fp8")["warnings"]
    assert len(warnings) == 2
    assert "identical" in warnings[0] and "1.safetensors" in warnings[0]
    assert "above layer median" in warnings[1] and "4.safetensors" in warnings[1]


def test_equivalent_encodings(tmp_path: Path) -> None:
    name = "a.safetensors"
    other = W.replace(".2.", ".3.")
    safetensors(
        tmp_path / name,
        {
            W: ("F8_E4M3", [32, 32], bytes([0, 56]) * 512),
            W + "_scale": ("F32", [], ONE),
            other: ("F8_E4M3", [32, 32], bytes([128, 48]) * 512),
            other + "_scale": ("F32", [], struct.pack("<f", 2)),
        },
    )
    result = anomalies.scan(tmp_path, [name], profile="fp8")
    assert "identical" in result["warnings"][0]
