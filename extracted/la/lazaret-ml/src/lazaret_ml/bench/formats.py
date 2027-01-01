"""Run tiny generated format checks with no external input or model execution."""

from __future__ import annotations

import hashlib
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from lazaret_ml import __version__
from lazaret_ml.bench.files import _gguf
from lazaret_ml.bench.metrics import summarise
from lazaret_ml.formats import onnx_file

# Layouts are fixed here independently from the validator's type registry.
# Each entry is the on-disk ID, values per block and bytes per block.
GGUF = {
    "f32": (0, 1, 4),
    "f16": (1, 1, 2),
    "q4-0": (2, 32, 18),
    "q4-1": (3, 32, 20),
    "q5-0": (6, 32, 22),
    "q5-1": (7, 32, 24),
    "q8-0": (8, 32, 34),
    "q2-k": (10, 256, 84),
    "q3-k": (11, 256, 110),
    "q4-k": (12, 256, 144),
    "q5-k": (13, 256, 176),
    "q6-k": (14, 256, 210),
}
ONNX = {"f32": (1, 4), "f16": (10, 2), "f64": (11, 8), "i32": (6, 4), "i64": (7, 8)}
Recipe = tuple[str, str, str, dict[str, bytes]]


def _onnx(dtype: int, size: int, external: bool, short: bool) -> dict[str, bytes]:
    # A standard Identity graph has one initializer and one typed output.
    tensor: dict[str, Any] = {"dims": [2, 3], "data_type": dtype, "name": "w"}
    files: dict[str, bytes] = {}
    data = bytes(size * 6 - int(short))
    if external:
        files["weights.onnx_data"] = data
        tensor.update(
            data_location=1,
            external_data=[
                {"key": "location", "value": "weights.onnx_data"},
                {"key": "length", "value": str(size * 6)},
            ],
        )
    else:
        tensor["raw_data"] = data
    output = {"elem_type": dtype, "shape": {"dim": [{"dim_value": 2}, {"dim_value": 3}]}}
    graph = {
        "name": "identity",
        "node": [{"op_type": "Identity", "input": ["w"], "output": ["y"]}],
        "initializer": [tensor],
        "output": [{"name": "y", "type": {"tensor_type": output}}],
    }
    files["model.onnx"] = onnx_file.encode(
        "ModelProto",
        {"ir_version": 8, "opset_import": [{"domain": "", "version": 17}], "graph": graph},
    )
    return files


def recipes() -> Iterator[Recipe]:
    for name, (kind, block, width) in GGUF.items():
        for n in (1, 3):
            raw = _gguf([("w", (block, n), kind, bytes(width * n))])
            case = f"gguf-{name}-{n}"
            yield "gguf", case + "-control", "accept", {"model.gguf": raw}
            yield "gguf", case + "-short", "reject", {"model.gguf": raw[:-1]}
    for name, (dtype, size) in ONNX.items():
        for external in (False, True):
            family = "onnx-external" if external else "onnx-inline"
            for short in (False, True):
                case = f"{family}-{name}-" + ("short" if short else "control")
                yield (
                    family,
                    case,
                    "reject" if short else "accept",
                    _onnx(dtype, size, external, short),
                )


def _observe(root: Path, family: str, files: dict[str, bytes]) -> str:
    for name, data in files.items():
        (root / name).write_bytes(data)
    if family == "gguf":
        try:
            from lazaret_ml.formats import gguf_file
        except ModuleNotFoundError as exc:
            if exc.name == "numpy":
                return "unsupported"
            raise
        try:
            gguf_file.parse(root / "model.gguf")
        except gguf_file.GgufError:
            return "reject"
        return "accept"
    try:
        model = onnx_file.parse(root / "model.onnx")
        try:
            report = onnx_file.inspect(
                model, "model.onnx", {name: len(data) for name, data in files.items()}
            )
        finally:
            model.close()
    except onnx_file.OnnxError:
        return "reject"
    return "reject" if report.errors else "accept"


def run() -> dict[str, Any]:
    rows = []
    for family, case, expected, files in recipes():
        try:
            with tempfile.TemporaryDirectory(prefix="lazaret-formats-") as folder:
                observed = _observe(Path(folder), family, files)
        except OSError:
            observed = "error"
        rows.append(
            dict(
                id=case,
                family=family,
                split="development",
                expected=expected,
                observed=observed,
                files={name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
            )
        )
    return {"suite": "formats-v1", "lazaret": __version__, "rows": rows, "summary": summarise(rows)}
