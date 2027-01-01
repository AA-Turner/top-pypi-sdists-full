"""Standalone anomaly checks for kept ONNX models, without a trusted base."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from fakes import FakeSandbox
from lazaret_ml.runs import Status
from lazaret_ml.steps.scan import TENSOR_ANOMALIES, run_scan
from lazaret_ml.worker import anomalies, weightdiff
from lazaret_ml.worker import main as worker
from test_onnx_steps import ONNX_CONFIG, model_proto, place, scanned
from weightfiles import safetensors

onnx = pytest.importorskip("onnx")
helper = onnx.helper
MODEL = "onnx/model.onnx"


@pytest.mark.parametrize("external", [False, True])
def test_pipeline_without_base(
    tmp_path: Path, external: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    proto = model_proto()
    values = np.arange(512, dtype="<f4")
    values[-1] = np.inf
    proto.graph.initializer[0].raw_data = values.tobytes()
    run, q = place(tmp_path, external=external, proto=proto)
    monkeypatch.setattr(weightdiff, "CHUNK_ITEMS", 17)
    box = FakeSandbox()
    run.step("scan").status = Status.PENDING
    run_scan(run, ONNX_CONFIG, box, q)
    status, detail = scanned(run)[TENSOR_ANOMALIES]
    assert status is Status.FAILED
    assert MODEL in detail and "infinity" in detail
    assert TENSOR_ANOMALIES in box.read_only_jobs


def single(weight: Any) -> Any:
    graph = helper.make_graph(
        [helper.make_node("Identity", [weight.name], ["y"])],
        "g",
        [],
        [helper.make_tensor_value_info("y", weight.data_type, list(weight.dims))],
        [weight],
    )
    return helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])


@pytest.mark.parametrize(
    ("kind", "field", "value"),
    [
        (1, "float_data", float("nan")),
        (11, "double_data", float("-inf")),
        (10, "int32_data", 0x7C00),
        (16, "int32_data", 0x7FC0),
    ],
)
def test_typed_fields(tmp_path: Path, kind: int, field: str, value: float | int) -> None:
    weight = onnx.TensorProto(name="w", data_type=kind, dims=[1])
    getattr(weight, field).append(value)
    onnx.save(single(weight), str(tmp_path / "a.onnx"))
    result = anomalies.scan(tmp_path, ["a.onnx"])
    assert result["coverage"] == {"a.onnx": [1, 0]}
    assert len(result["problems"]) == 1


def test_external_data_must_be_kept(tmp_path: Path) -> None:
    _, q = place(tmp_path, external=True)
    result = anomalies.scan(q / "files", [MODEL])
    assert result["ok"] is False and "external" in result["error"]


def test_tensor_attribute_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    proto = model_proto()
    proto.graph.node[0].attribute[0].t.raw_data = np.array([np.nan], dtype="<f4").tobytes()
    _, q = place(tmp_path, proto=proto)
    monkeypatch.setattr(worker, "QUARANTINE", q)
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({"task": TENSOR_ANOMALIES, "files": [MODEL]}))
    worker.main([str(spec)])
    result = json.loads(capsys.readouterr().out)
    assert result["coverage"] == {MODEL: [2, 0]}
    assert "attribute" in result["problems"][0]


def test_separate_exports_and_layer_names(tmp_path: Path) -> None:
    files = ["a.onnx", "b.onnx"]
    for i, path in enumerate(files):
        w = onnx.numpy_helper.from_array(
            np.arange(1024, dtype=np.float32).reshape(32, 32), f"layers.{i}.w"
        )
        onnx.save(single(w), str(tmp_path / path))
    result = anomalies.scan(tmp_path, files)
    assert result["ok"] and not result["warnings"]
    proto = single(w)
    other = proto.graph.initializer.add()
    other.CopyFrom(w)
    other.name = "layers.2.w"
    onnx.save(proto, str(tmp_path / "a.onnx"))
    assert "identical" in anomalies.scan(tmp_path, files)["warnings"][0]


def test_missing_onnx_coverage_fails(tmp_path: Path) -> None:
    run, q = place(tmp_path)
    box = FakeSandbox(
        anomalies_result={
            "task": TENSOR_ANOMALIES,
            "ok": True,
            "coverage": {MODEL: [1, 1]},
            "problems": [],
            "warnings": [],
        }
    )
    run.step("scan").status = Status.PENDING
    run_scan(run, ONNX_CONFIG, box, q)
    assert scanned(run)[TENSOR_ANOMALIES][0] is Status.FAILED


def test_nested_graph_with_repeated_names(tmp_path: Path) -> None:
    def branch(value: float) -> Any:
        return single(helper.make_tensor("weight", 1, [1], [value])).graph

    node = helper.make_node(
        "If", ["condition"], ["out"], then_branch=branch(1.0), else_branch=branch(float("nan"))
    )
    graph = helper.make_graph(
        [node],
        "outer",
        [helper.make_tensor_value_info("condition", 9, [])],
        [helper.make_tensor_value_info("out", 1, [1])],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    onnx.save(model, str(tmp_path / "branch.onnx"))
    result = anomalies.scan(tmp_path, ["branch.onnx"])
    assert result["coverage"] == {"branch.onnx": [2, 0]}
    assert len(result["problems"]) == 1
    assert "else_branch" in result["problems"][0]


@pytest.mark.parametrize("shape,values", [([2], [0]), ([0], [0]), ([1], [65536])])
def test_invalid_half_storage(tmp_path: Path, shape: list[int], values: list[int]) -> None:
    weight = onnx.TensorProto(name="w", data_type=10, dims=shape, int32_data=values)
    onnx.save(single(weight), str(tmp_path / "bad.onnx"))
    assert not anomalies.scan(tmp_path, ["bad.onnx"])["ok"]


def test_mixed_formats(tmp_path: Path) -> None:
    safetensors(tmp_path / "weights.safetensors", {"w": ("F32", [1], bytes(4))})
    for name, array in [
        ("packed", np.arange(4, dtype=np.int8)),
        ("zeros", np.zeros((32, 32), dtype=np.float32)),
    ]:
        onnx.save(single(onnx.numpy_helper.from_array(array, "w")), str(tmp_path / f"{name}.onnx"))
    result = anomalies.scan(tmp_path, ["weights.safetensors", "packed.onnx", "zeros.onnx"])
    assert result["coverage"] == {
        "weights.safetensors": [1, 0],
        "packed.onnx": [0, 1],
        "zeros.onnx": [1, 0],
    }
    assert len(result["warnings"]) == 1
    assert "zeros.onnx" in result["warnings"][0]


def test_left_out_model_never_scanned(tmp_path: Path) -> None:
    run, q = place(tmp_path, external=True)
    for f in run.files:
        f.left_out = True
    run.step("scan").status = Status.PENDING
    box = FakeSandbox()
    run_scan(run, ONNX_CONFIG, box, q)
    assert TENSOR_ANOMALIES not in box.read_only_jobs


def test_duplicate_initializer_cannot_overwrite_another(tmp_path: Path) -> None:
    proto = single(helper.make_tensor("w", 1, [1], [1.0]))
    proto.graph.initializer.add().CopyFrom(helper.make_tensor("w", 1, [1], [float("nan")]))
    onnx.save(proto, str(tmp_path / "duplicates.onnx"))
    result = anomalies.scan(tmp_path, ["duplicates.onnx"])
    assert not result["ok"] and "duplicate initializer" in result["error"]


def test_nonzero_external_offset(tmp_path: Path) -> None:
    _, q = place(tmp_path, external=True)
    root = q / "files"
    data = MODEL + "_data"
    model = onnx.load(str(root / MODEL), load_external_data=False)
    tensor = model.graph.initializer[0]
    next(item for item in tensor.external_data if item.key == "offset").value = "4"
    (root / MODEL).write_bytes(model.SerializeToString())
    (root / data).write_bytes(
        np.array([np.inf], dtype="<f4").tobytes() + (root / data).read_bytes()
    )
    result = anomalies.scan(root, [MODEL], [data])
    assert result["coverage"] == {MODEL: [2, 0]}
    assert not result["problems"]


@pytest.mark.parametrize("size,reason", [(0, "empty"), (2, "unsupported_dtype")])
def test_skip_reason(tmp_path: Path, size: int, reason: str) -> None:
    weight = helper.make_tensor("indices", onnx.TensorProto.INT32, [size], list(range(size)))
    onnx.save(single(weight), str(tmp_path / "a.onnx"))
    result = anomalies.scan(tmp_path, ["a.onnx"])
    assert result["skip_reasons"] == {"a.onnx": {reason: 1}}
