import json
from pathlib import Path

import pytest

from lazaret_ml.bench import formats


def test_formats_agree_with_expected_labels() -> None:
    result = formats.run()
    assert len(result["rows"]) == 68
    stats = result["summary"]["development"]["families"]
    for family, total in [("gguf", 48), ("onnx-inline", 10), ("onnx-external", 10)]:
        assert stats[family]["tp"] == stats[family]["tn"] == total // 2
    artifacts = {json.dumps(row["files"], sort_keys=True) for row in result["rows"]}
    assert len(artifacts) == 68


def test_reference_checker_accepts_onnx_controls(tmp_path: Path) -> None:
    onnx = pytest.importorskip("onnx")
    checked = 0
    for family, _, expected, files in formats.recipes():
        if not family.startswith("onnx") or expected != "accept":
            continue
        for name, data in files.items():
            (tmp_path / name).write_bytes(data)
        onnx.checker.check_model(str(tmp_path / "model.onnx"))
        checked += 1
    assert checked == 10
