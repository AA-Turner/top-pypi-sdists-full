"""A GGUF copy that is not the same weights as the safetensors beside it."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from lazaret_ml.worker import anomalies, divergence
from test_weight_diff import write
from test_weight_diff_gguf import base_model, write_gguf
from weightfiles import gguf, q8_block, safetensors

ST, GG = "model.safetensors", "model.gguf"
DOWN = "model.layers.0.mlp.down_proj.weight"
Model = dict[str, np.ndarray[Any, Any]]


def copies(root: Path, ours: Model, theirs: Model, **options: Any) -> list[dict[str, Any]]:
    write(root / ST, ours)
    write_gguf(root / GG, theirs, **options)
    result = anomalies.scan(root, [ST, GG])
    assert result["ok"], result
    return [f for f in result["tensor_findings"] if f["code"] == "divergence"]


@pytest.mark.parametrize("arch", ["llama", "qwen2"])
def test_a_conversion_of_the_same_weights_is_clean(tmp_path: Path, arch: str) -> None:
    model = base_model()
    assert copies(tmp_path, model, model, arch=arch) == []


def test_rescaled_weights_are_clean(tmp_path: Path) -> None:
    """What the official Qwen GGUFs do: scale columns, by up to several times."""
    model = base_model()
    scale = np.random.default_rng(4).uniform(0.4, 2.5, size=model[DOWN].shape[1])
    assert copies(tmp_path, model, {**model, DOWN: model[DOWN] * scale}) == []


def test_one_replaced_block_is_a_warning(tmp_path: Path) -> None:
    """format-divergence"""
    model = base_model()
    doctored = model[DOWN].copy()
    doctored.reshape(-1)[256:512] = np.random.default_rng(5).normal(size=256)
    found = copies(tmp_path, model, {**model, DOWN: doctored})
    assert [(f["path"], f["tensor"], f["severity"]) for f in found] == [
        (GG, "blk.0.ffn_down.weight", "warning")
    ]
    assert found[0]["peer"] == {"path": ST, "tensor": DOWN}
    assert found[0]["observed"] < 0.3


def test_a_stale_copy_reports_its_worst_tensors(tmp_path: Path) -> None:
    found = copies(tmp_path, base_model(seed=3), base_model(seed=8))
    assert len(found) == divergence.SHOWN


@pytest.mark.parametrize(("same", "count"), [(True, 0), (False, 1)])
def test_an_unmapped_name_matches_itself(tmp_path: Path, same: bool, count: int) -> None:
    values = np.arange(1, 33, dtype=np.float32)
    quants = bytes(range(1, 33)) if same else b"LAZARET-BENCH-PAYLOAD".ljust(32, b"\0")
    safetensors(tmp_path / ST, {"w": ("F32", [32], (-values if not same else values).tobytes())})
    gguf(tmp_path / GG, [("w", (32,), 8, q8_block(0x3C00, quants))])
    assert len(divergence.compare(tmp_path, [ST, GG])) == count


def test_other_shapes_and_folders_are_not_compared(tmp_path: Path) -> None:
    safetensors(tmp_path / ST, {"w": ("F32", [2, 2], bytes(16))})
    block = q8_block(0x3C00, bytes(range(1, 33)))
    gguf(tmp_path / GG, [("w", (32,), 8, block)])
    assert divergence.compare(tmp_path, [ST, GG]) == []
    assert divergence.compare(tmp_path, [GG]) == []


def test_split_files_are_one_model() -> None:
    names = [f"m-0000{i}-of-00002.gguf" for i in (2, 1)]
    assert divergence._models([*names, "other.gguf"]) == [sorted(names), ["other.gguf"]]


def test_quiet_windows_are_not_compared(tmp_path: Path) -> None:
    """Rounding decides the direction of a run far below the rest of the tensor."""
    model = base_model()
    ours, theirs = model[DOWN].copy(), model[DOWN].copy()
    noise = np.random.default_rng(6).normal(size=(2, 256)) * 1e-4
    ours.reshape(-1)[:256], theirs.reshape(-1)[:256] = noise
    assert copies(tmp_path, {**model, DOWN: ours}, {**model, DOWN: theirs}) == []
    # Quiet on one side only is a difference.
    theirs.reshape(-1)[:256] = model[DOWN].reshape(-1)[:256]
    assert len(copies(tmp_path, {**model, DOWN: ours}, {**model, DOWN: theirs})) == 1
