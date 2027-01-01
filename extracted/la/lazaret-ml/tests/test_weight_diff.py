"""Step 5: the weight diff, with synthetic safetensors files and a fake sandbox."""

import hashlib
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from fakes import COMMIT, CONFIG, INFO, FakeHub, FakeSandbox, git_blob, trust_bases
from lazaret_ml.config import Secrets
from lazaret_ml.hub.client import HubError, RepoFile
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import Check, PinnedFile, Reason, RunState, Status, new_run
from lazaret_ml.steps.weight_diff import (
    _inherited,
    changes,
    edits,
    lineage,
    role,
    run_weight_diff,
)
from lazaret_ml.tensor_findings import PEAK_LIMIT, TensorFinding
from lazaret_ml.worker import weightdiff
from weightfiles import safetensors

BASE = "base-org/base"
BASE_COMMIT = "b" * 40
RNG = np.random.default_rng(7)
# Most tests check what the diff detects, so they keep its findings as warnings.
WARN = CONFIG.model_copy(
    update={"weight_diff": CONFIG.weight_diff.model_copy(update={"warnings": True})}
)


def f32(values: np.ndarray[Any, Any]) -> bytes:
    return values.astype("<f4").tobytes()


def bf16(values: np.ndarray[Any, Any]) -> bytes:
    bits: np.ndarray[Any, np.dtype[np.uint32]] = values.astype("<f4").view("<u4") >> 16
    return bits.astype("<u2").tobytes()


def layers(
    count: int = 6, edit: dict[int, float] | None = None, seed: int = 1
) -> dict[str, np.ndarray[Any, Any]]:
    """A small model: an embedding and `count` layers of two matrices each."""
    rng = np.random.default_rng(seed)
    found = {"model.embed_tokens.weight": rng.normal(size=(16, 8))}
    for i in range(count):
        found[f"model.layers.{i}.mlp.down_proj.weight"] = rng.normal(size=(8, 8))
        found[f"model.layers.{i}.self_attn.q_proj.weight"] = rng.normal(size=(8, 8))
    return found


def tuned(
    base: dict[str, np.ndarray[Any, Any]], scale: float = 0.01, edit: dict[str, float] | None = None
) -> dict[str, np.ndarray[Any, Any]]:
    """The base plus small noise everywhere, and large changes to the named tensors."""
    out = {}
    for name, value in base.items():
        change = (edit or {}).get(name, scale)
        out[name] = value + RNG.normal(size=value.shape) * change * np.abs(value).mean()
    return out


def write(path: Path, tensors: dict[str, np.ndarray[Any, Any]], encode: Any = f32) -> bytes:
    dtype = "F32" if encode is f32 else "BF16"
    safetensors(path, {n: (dtype, list(v.shape), encode(v)) for n, v in tensors.items()})
    return path.read_bytes()


# -- the worker side --------------------------------------------------------------------


def test_compare_measures_change_and_cosine(tmp_path: Path) -> None:
    base = layers()
    write(tmp_path / "b" / "m.safetensors", base)
    write(tmp_path / "c" / "m.safetensors", base)
    result = weightdiff.compare(
        tmp_path / "c", ["m.safetensors"], tmp_path / "b", ["m.safetensors"]
    )
    assert result["candidate_count"] == result["base_count"] == 13
    assert all(v[0] == 0 and v[1] == pytest.approx(1) for v in result["tensors"].values())


def test_compare_reads_bf16_against_f32_in_chunks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(weightdiff, "CHUNK_ITEMS", 5)
    base = layers()
    write(tmp_path / "b" / "m.safetensors", base)
    write(tmp_path / "c" / "m.safetensors", base, bf16)
    result = weightdiff.compare(
        tmp_path / "c", ["m.safetensors"], tmp_path / "b", ["m.safetensors"]
    )
    for rel, cos, ndim, _share in result["tensors"].values():
        assert ndim == 2
        assert rel < 0.01  # bfloat16 rounding only
        assert cos > 0.9999


def test_compare_lists_what_does_not_line_up(tmp_path: Path) -> None:
    base = {"a": np.ones((2, 2)), "b": np.ones((2, 2)), "gone": np.ones(3)}
    ours = {
        "a": np.ones((2, 2)),
        "b": np.ones((3, 2)),
        "new": np.ones(3),
        "nan": np.full(2, np.nan),
    }
    base["nan"] = np.ones(2)
    write(tmp_path / "b" / "m.safetensors", base)
    write(tmp_path / "c" / "m.safetensors", ours)
    safetensors(tmp_path / "c" / "q.safetensors", {"qweight": ("I32", [2], b"\0" * 8)})
    result = weightdiff.compare(
        tmp_path / "c", ["m.safetensors", "q.safetensors"], tmp_path / "b", ["m.safetensors"]
    )
    assert result["shape_differs"] == {"b": [[3, 2], [2, 2]]}
    assert result["only_candidate"] == ["new", "qweight"]
    assert result["only_base"] == ["gone"]
    assert result["not_float"] == ["qweight"]
    assert result["tensors"]["nan"] == [None, None, 1, None]
    assert result["nonfinite"] == ["nan"]
    assert result["zero_norm"] == []


def test_an_all_zero_base_tensor_is_not_called_nan(tmp_path: Path) -> None:
    """A bias that starts at zero and is trained has no relative change; that is not a
    NaN, and must not be reported as one."""
    base = {"bias": np.zeros(4), "w": np.ones((2, 2))}
    ours = {"bias": np.ones(4), "w": np.ones((2, 2))}
    write(tmp_path / "b" / "m.safetensors", base)
    write(tmp_path / "c" / "m.safetensors", ours)
    result = weightdiff.compare(
        tmp_path / "c", ["m.safetensors"], tmp_path / "b", ["m.safetensors"]
    )
    assert result["nonfinite"] == [] and result["zero_norm"] == ["bias"]
    found = changes(result)
    assert "NaN" not in found.detail
    assert "all-zero tensor(s) on one side" in found.detail


def test_coverage_is_counted_in_bytes_too(tmp_path: Path) -> None:
    """Most tensors match, but the one holding most of the bytes does not: that is not a
    model derived from the base."""
    base = layers()
    ours = dict(base)
    big = np.ones((400, 8))
    base["model.embed_tokens.weight"] = big
    ours["model.embed.weight"] = big
    del ours["model.embed_tokens.weight"]
    write(tmp_path / "b" / "m.safetensors", base)
    write(tmp_path / "c" / "m.safetensors", ours)
    result = weightdiff.compare(
        tmp_path / "c", ["m.safetensors"], tmp_path / "b", ["m.safetensors"]
    )
    assert len(result["tensors"]) == 12 and result["candidate_count"] == 13
    assert result["compared_bytes"] < result["candidate_bytes"] / 2
    assert lineage(result, BASE).status is Status.WARNING
    assert "of its bytes" in lineage(result, BASE).detail


def test_a_dtype_change_is_never_called_identical(tmp_path: Path) -> None:
    values = {"w": np.full((2, 2), 0.5)}  # exact in bfloat16 too
    write(tmp_path / "b" / "m.safetensors", values)
    write(tmp_path / "c" / "m.safetensors", values, bf16)
    result = weightdiff.compare(
        tmp_path / "c", ["m.safetensors"], tmp_path / "b", ["m.safetensors"]
    )
    assert result["dtype_differs"] == {"w": ["BF16", "F32"]}
    assert result["tensors"]["w"][0] == 0
    found = changes(result)
    assert found.status is Status.PASSED
    assert "identical" not in found.detail
    assert "1 tensor(s) with another dtype" in found.detail


def test_other_dtypes_are_compared_byte_for_byte(tmp_path: Path) -> None:
    for side, data in (("b", b"\1" * 8), ("c", b"\1" * 8)):
        safetensors(
            tmp_path / side / "q.safetensors", {"q": ("I32", [2], data), "z": ("I8", [2], b"\0\0")}
        )
    same = weightdiff.compare(tmp_path / "c", ["q.safetensors"], tmp_path / "b", ["q.safetensors"])
    assert same["other_same"] == ["q", "z"] and same["compared_bytes"] == same["candidate_bytes"]
    safetensors(
        tmp_path / "c" / "q.safetensors", {"q": ("I32", [2], b"\2" * 8), "z": ("I8", [2], b"\0\0")}
    )
    changed = weightdiff.compare(
        tmp_path / "c", ["q.safetensors"], tmp_path / "b", ["q.safetensors"]
    )
    assert changed["other_changed"] == ["q"]
    found = changes({**changed, "tensors": {"w": [0.01, 0.99, 2, None]}})
    assert found.status is Status.WARNING
    assert "dtype not compared as values changed bytes: q" in found.detail


def test_a_result_from_an_older_worker_still_reads() -> None:
    from lazaret_ml.steps.weight_diff import _parse

    old = result_for({"w": [0.0, 1.0, 2, None]}) | {"ok": True}
    parsed, error = _parse(old, None)
    assert error is None and changes(parsed).detail == "all 1 tensors identical to the base"
    half: dict[str, Any] = old | {"nonfinite": []}  # some new fields without the rest: malformed
    assert _parse(half, None)[1] == "the diff result is malformed"


# -- judging the numbers ----------------------------------------------------------------


def result_for(tensors: dict[str, list[Any]], **extra: Any) -> dict[str, Any]:
    return {
        "tensors": tensors,
        "shape_differs": {},
        "only_candidate": [],
        "only_base": [],
        "not_float": [],
        "candidate_count": len(tensors),
        "base_count": len(tensors),
        **extra,
    }


def per_layer(rels: list[float], cos: float = 0.99) -> dict[str, list[Any]]:
    return {f"model.layers.{i}.mlp.down_proj.weight": [r, cos, 2, 0.05] for i, r in enumerate(rels)}


def test_lineage() -> None:
    assert lineage(result_for(per_layer([0.01] * 6)), BASE).status is Status.PASSED
    unrelated = lineage(result_for(per_layer([1.4] * 6, cos=0.01)), BASE)
    assert unrelated.status is Status.WARNING
    assert unrelated.detail.startswith(f"not derived from the named base {BASE}")
    far = lineage(result_for(per_layer([0.5] * 6, cos=0.7)), BASE)
    assert far.detail.startswith("far from the named base")
    few = lineage(result_for(per_layer([0.01] * 2), candidate_count=10), BASE)
    assert few.detail.startswith("not derived")


def test_one_layer_that_stands_out_is_a_warning() -> None:
    found = changes(result_for(per_layer([0.010, 0.012, 0.011, 0.2, 0.009, 0.010])))
    assert found.status is Status.WARNING
    assert "model.layers.3.mlp.down_proj.weight (0.2000, 19x the median)" in found.detail


def test_norm_vectors_are_not_outliers() -> None:
    # A real instruct tune moves the first layer's norm 17x the median of the other layers.
    norms = {
        f"model.layers.{i}.input_layernorm.weight": [r, 0.99, 1, None]
        for i, r in enumerate([0.32, 0.02, 0.02, 0.02, 0.02])
    }
    assert changes(result_for({**per_layer([0.01] * 6), **norms})).status is Status.PASSED


def test_the_only_changed_layer_is_a_warning() -> None:
    found = changes(result_for(per_layer([0, 0, 0, 0.001, 0, 0])))
    assert found.status is Status.WARNING
    assert "the only layer changed" in found.detail


def test_an_even_fine_tune_passes() -> None:
    found = changes(result_for(per_layer([0.010, 0.012, 0.011, 0.013, 0.009, 0.010])))
    assert found.status is Status.PASSED
    assert "no layer stands out" in found.detail
    assert changes(result_for(per_layer([0.0] * 6))).detail == "all 6 tensors identical to the base"


def test_identity_needs_the_whole_base() -> None:
    """Two matching tensors of thirteen used to read "identical to the base"."""
    partial = result_for(
        per_layer([0.0] * 2), only_base=[f"b{n}" for n in range(11)], base_count=13
    )
    found = changes(partial)
    assert found.status is Status.WARNING
    assert "11 tensor(s) of the base not in the model" in found.detail
    # The same two tensors, the base's other tensors only differing in shape: not identity.
    reshaped = result_for(per_layer([0.0] * 2), shape_differs={"x": [[2], [3]]}, base_count=3)
    assert "identical" not in changes(reshaped).detail
    found = lineage(partial, BASE)
    assert found.status is Status.WARNING
    assert "100% of the model's tensors; 15% of the base's tensors" in found.detail


def test_added_tensors_shapes_and_nan_are_warnings() -> None:
    vocab = {"model.embed_tokens.weight": [[32002, 8], [32000, 8]]}
    assert changes(result_for(per_layer([0.01] * 6), shape_differs=vocab)).status is Status.PASSED
    other = {"model.layers.0.mlp.up_proj.weight": [[16, 8], [8, 8]]}
    assert "changed shape" in changes(result_for({}, shape_differs=other)).detail
    assert "not in the base: extra" in changes(result_for({}, only_candidate=["extra"])).detail
    nan = edits(result_for({"x": [None, None, 2, None]}))
    assert nan.status is Status.WARNING and "NaN or infinite" in nan.detail


def test_top_share_tells_a_rank_one_edit_from_noise(tmp_path: Path) -> None:
    rng = np.random.default_rng(3)
    base = rng.normal(size=(64, 48))
    noisy = base + rng.normal(size=base.shape) * 0.05
    rank_one = base + 0.5 * np.outer(rng.normal(size=64), rng.normal(size=48)) / 48
    for name, values in (("b", base), ("n", noisy), ("r", rank_one)):
        write(tmp_path / name / "m.safetensors", {"w": values})
    entry = {n: weightdiff.index(tmp_path / n, ["m.safetensors"])["w"] for n in "bnr"}
    noise_share = weightdiff.top_share(entry["n"], entry["b"])
    edit_share = weightdiff.top_share(entry["r"], entry["b"])
    assert noise_share is not None and noise_share < 0.1
    assert edit_share is not None and edit_share > 0.99


def test_a_change_in_one_direction_is_a_warning() -> None:
    tensors = per_layer([0.07] * 6)
    tensors["model.layers.3.mlp.down_proj.weight"][3] = 0.45
    found = edits(result_for(tensors))
    assert found.status is Status.WARNING
    assert "concentrated in one direction" in found.detail
    assert "model.layers.3.mlp.down_proj.weight (45% in one direction, median 5%)" in found.detail


def test_role_takes_out_the_layer_number() -> None:
    assert role("model.layers.12.mlp.down_proj.weight") == "model.layers.#.mlp.down_proj.weight"


@pytest.mark.parametrize("shares", [[0.5, 0.05], [0.5] * 5])
def test_absolute_matrix_concentration_warns_without_peer_outlier(shares: list[float]) -> None:
    tensors = per_layer([0.07] * len(shares))
    for metrics, share in zip(tensors.values(), shares, strict=True):
        metrics[3] = share
    found = edits(result_for(tensors))
    assert found.status is Status.WARNING
    assert "50% concentration threshold" in found.detail


def test_absolute_matrix_concentration_ignores_unchanged_and_below_threshold() -> None:
    tensors = per_layer([0, 0.07])
    first, second = tensors.values()
    first[3] = 0.8
    second[3] = 0.49
    assert edits(result_for(tensors)).status is Status.PASSED


# -- the step ---------------------------------------------------------------------------


def lfs(path: str, data: bytes) -> RepoFile:
    return RepoFile(
        path=path, size=len(data), blob_id=git_blob(data), sha256=hashlib.sha256(data).hexdigest()
    )


def setup(
    tmp_path: Path,
    candidate: dict[str, np.ndarray[Any, Any]],
    base: dict[str, np.ndarray[Any, Any]] | None,
    base_models: tuple[str, ...] = (BASE,),
    extra: list[str] = (),  # type: ignore[assignment]
) -> tuple[RunState, FakeHub, FakeSandbox]:
    quarantine = tmp_path / "q"
    data = write(quarantine / "files" / "model.safetensors", candidate)
    run = new_run(parse_model_ref("org/model"))
    run.source.commit = COMMIT
    run.source.base_models = list(base_models)
    trust_bases(run)
    run.files = [
        PinnedFile(
            path="model.safetensors",
            size=len(data),
            blob_id=git_blob(data),
            sha256=hashlib.sha256(data).hexdigest(),
            kind="safetensors",
            downloaded=True,
        ),
        *[
            PinnedFile(path=p, size=1, blob_id="0" * 40, kind="config", downloaded=True)
            for p in extra
        ],
    ]
    hub = FakeHub()
    sandbox = FakeSandbox()
    if base is not None:
        base_data = write(tmp_path / "base.safetensors", base)
        hub.others[BASE] = replace(
            INFO,
            repo_id=BASE,
            commit=BASE_COMMIT,
            files=(lfs("model.safetensors", base_data), lfs("onnx/model.safetensors", b"x")),
        )
        sandbox.base_contents = {"model.safetensors": base_data}
    return run, hub, sandbox


def diff(
    tmp_path: Path, run: RunState, hub: FakeHub, sandbox: FakeSandbox, config: Any = WARN
) -> dict[str, tuple[Status, str]]:
    run_weight_diff(run, config, Secrets(), hub, sandbox, tmp_path / "q")
    return {c.name: (c.status, c.detail) for c in run.step("weight-diff").checks}


def test_a_fine_tune_of_its_base_passes(tmp_path: Path) -> None:
    base = layers()
    run, hub, sandbox = setup(tmp_path, tuned(base), base)
    found = diff(tmp_path, run, hub, sandbox)
    assert run.step("weight-diff").status is Status.PASSED, found
    assert found["base"] == (Status.PASSED, f"{BASE} @ {BASE_COMMIT}: 1 file(s), 0.0 GB")
    assert found["lineage"][1].startswith(f"close to the named base {BASE}: ")
    assert (
        "(100% of the model's tensors, 100% of its bytes; 100% of the base's tensors, "
        "100% of the base's bytes)"
    ) in found["lineage"][1]
    assert "no layer stands out" in found["changes"][1]
    assert not (tmp_path / "q" / "base").exists()  # the base is deleted afterwards
    download = next(j for j in sandbox.jobs if j["task"] == "download")
    assert download["dest"] == "base"
    assert [f["path"] for f in download["files"]] == ["model.safetensors"]  # top level only
    assert "weight-diff" in sandbox.read_only_jobs


@pytest.mark.parametrize("storage", ["inline", "external", "typed"])
def test_onnx_lineage(tmp_path: Path, storage: str) -> None:
    onnx = pytest.importorskip("onnx")
    values = np.arange(16, dtype=np.float32).reshape(4, 4)
    run, hub, sandbox = setup(tmp_path, {"w": values}, {"w": values})
    root = tmp_path / "q" / "files"
    run.files.clear()
    (root / "model.safetensors").unlink()
    helper = onnx.helper
    weight = onnx.numpy_helper.from_array(values, "w")
    if storage == "typed":
        weight = helper.make_tensor("w", 1, [4, 4], values.ravel())
    graph = helper.make_graph(
        [helper.make_node("Identity", ["w"], ["out"])],
        "g",
        [],
        [helper.make_tensor_value_info("out", 1, [4, 4])],
        [weight],
    )
    proto = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    onnx.save_model(
        proto,
        str(root / "model.onnx"),
        save_as_external_data=storage == "external",
        location="model.onnx_data",
        size_threshold=0,
    )
    for path in root.iterdir():
        run.files.append(
            PinnedFile(
                path=path.name,
                size=path.stat().st_size,
                blob_id="0" * 40,
                kind="onnx" if path.suffix == ".onnx" else "onnx-data",
                downloaded=True,
            )
        )
    found = diff(tmp_path, run, hub, sandbox)
    assert found["onnx"][0] is Status.PASSED
    assert found["lineage"][0] is Status.PASSED, found
    assert "100% of its bytes" in found["lineage"][1]
    assert "model.onnx" in found["changes"][1]
    assert "weight-diff" in sandbox.read_only_jobs
    assert not (root.parent / "base").exists()


def test_onnx_missing_external_data_and_unsupported_weights(tmp_path: Path) -> None:
    onnx = pytest.importorskip("onnx")
    from lazaret_ml.formats.tensors import TensorError

    root = tmp_path / "files"
    root.mkdir()
    weight = onnx.numpy_helper.from_array(np.ones((2, 2), dtype=np.int8), "q")
    graph = onnx.helper.make_graph(
        [onnx.helper.make_node("Identity", ["q"], ["out"])],
        "g",
        [],
        [onnx.helper.make_tensor_value_info("out", 3, [2, 2])],
        [weight],
    )
    proto = onnx.helper.make_model(graph, opset_imports=[onnx.helper.make_opsetid("", 17)])
    onnx.save_model(
        proto,
        str(root / "q.onnx"),
        save_as_external_data=True,
        location="q.onnx_data",
        size_threshold=0,
    )
    with pytest.raises(TensorError, match="not part of the model"):
        weightdiff.compare(root, [], root, [], ["q.onnx"])
    item = weightdiff.compare(root, [], root, [], ["q.onnx"], ["q.onnx_data"])["variants"]["q.onnx"]
    assert item["omitted"] == 1
    assert changes(item).status is lineage(item, BASE).status is Status.WARNING


def test_onnx_outlier_is_not_hidden_by_safetensors(tmp_path: Path) -> None:
    onnx = pytest.importorskip("onnx")
    values = np.ones((4, 4), dtype=np.float32)
    run, hub, sandbox = setup(tmp_path, {"w": values}, {"w": values})
    for name, data in (("same.onnx", values), ("changed.onnx", -values)):
        graph = onnx.helper.make_graph(
            [onnx.helper.make_node("Identity", ["w"], ["out"])],
            "g",
            [],
            [onnx.helper.make_tensor_value_info("out", 1, [4, 4])],
            [onnx.numpy_helper.from_array(data, "w")],
        )
        proto = onnx.helper.make_model(graph, opset_imports=[onnx.helper.make_opsetid("", 17)])
        path = tmp_path / "q" / "files" / name
        path.write_bytes(proto.SerializeToString())
        run.files.append(
            PinnedFile(
                path=name, size=path.stat().st_size, blob_id="0" * 40, kind="onnx", downloaded=True
            )
        )
    found = diff(tmp_path, run, hub, sandbox)
    assert found["lineage"][0] is Status.WARNING
    assert "changed.onnx" in found["lineage"][1]
    assert "same.onnx" not in found["lineage"][1]
    sandbox.weight_diff_result = {"ok": True, "variants": {}}
    assert diff(tmp_path, run, hub, sandbox)["diff"][0] is Status.FAILED


def test_a_planted_rank_one_edit_is_a_warning(tmp_path: Path) -> None:
    base = {f"model.layers.{i}.mlp.down_proj.weight": RNG.normal(size=(128, 96)) for i in range(6)}
    candidate = tuned(base, scale=0.07)
    rng = np.random.default_rng(5)
    edit = np.outer(rng.normal(size=128), rng.normal(size=96))
    target = base["model.layers.2.mlp.down_proj.weight"]
    candidate["model.layers.2.mlp.down_proj.weight"] += (
        edit * 0.05 * np.linalg.norm(target) / np.linalg.norm(edit)
    )
    run, hub, sandbox = setup(tmp_path, candidate, base)
    found = diff(tmp_path, run, hub, sandbox)
    assert found["edits"][0] is Status.WARNING, found
    assert "model.layers.2.mlp.down_proj.weight" in found["edits"][1]
    assert "concentrated in one direction" in found["edits"][1]
    # It stays a warning when the rest of the diff is notes.
    run, hub, sandbox = setup(tmp_path / "notes", candidate, base)
    found = diff(tmp_path / "notes", run, hub, sandbox, CONFIG)
    assert found["edits"][0] is Status.WARNING, found
    assert run.step("weight-diff").status is Status.WARNING


def test_a_single_layer_edit_cannot_pass_without_sign_off(tmp_path: Path) -> None:
    # One rank-one edit on one matrix, every other tensor byte-identical to the base. No
    # peers change, so neither _outliers nor _concentrated can fire; only the absolute
    # concentration rule in edits() catches it, and it must gate the step even in notes mode.
    base = layers()
    candidate = {name: value.copy() for name, value in base.items()}
    target = candidate["model.layers.2.mlp.down_proj.weight"]
    rng = np.random.default_rng(11)
    edit = np.outer(rng.normal(size=target.shape[0]), rng.normal(size=target.shape[1]))
    target += edit * 0.5 * np.linalg.norm(target) / np.linalg.norm(edit)
    run, hub, sandbox = setup(tmp_path, candidate, base, (BASE,))
    found = diff(tmp_path, run, hub, sandbox, CONFIG)
    assert found["edits"][0] is Status.WARNING, found
    assert "50% concentration threshold" in found["edits"][1]
    assert run.step("weight-diff").status is Status.WARNING


def test_a_model_that_names_the_wrong_base_is_a_warning(tmp_path: Path) -> None:
    run, hub, sandbox = setup(tmp_path, layers(seed=2), layers(seed=1))
    found = diff(tmp_path, run, hub, sandbox)
    assert found["lineage"][0] is Status.WARNING
    assert found["lineage"][1].startswith(f"not derived from the named base {BASE}")


def test_wrong_base_stays_a_warning_in_notes_mode(tmp_path: Path) -> None:
    # lineage is not ordinary tuning, so it stays a warning that needs sign-off even when
    # the rest of the diff only informs (notes mode, weight_diff.warnings off). Without
    # lineage in SUSPICIOUS it would be demoted to a note and the model would pass quietly.
    run, hub, sandbox = setup(tmp_path, layers(seed=2), layers(seed=1))
    found = diff(tmp_path, run, hub, sandbox, CONFIG)
    assert found["lineage"][0] is Status.WARNING, found
    assert found["lineage"][1].startswith(f"not derived from the named base {BASE}")
    assert run.step("weight-diff").status is Status.WARNING


def test_an_edited_layer_is_a_warning(tmp_path: Path) -> None:
    base = layers()
    run, hub, sandbox = setup(
        tmp_path, tuned(base, edit={"model.layers.2.mlp.down_proj.weight": 0.5}), base
    )
    found = diff(tmp_path, run, hub, sandbox)
    assert found["lineage"][0] is Status.PASSED
    assert found["changes"][0] is Status.WARNING
    assert "model.layers.2.mlp.down_proj.weight" in found["changes"][1]


@pytest.mark.parametrize(
    ("base_models", "extra", "reason"),
    [
        ((), [], "the model card names no base model"),
        ((BASE, "other/base"), [], "names 2 base models"),
        (("org/model",), [], "names the model itself"),
        ((BASE,), ["adapter_config.json"], "a PEFT adapter"),
    ],
)
def test_not_applicable_is_a_warning(
    tmp_path: Path, base_models: tuple[str, ...], extra: list[str], reason: str
) -> None:
    run, hub, sandbox = setup(tmp_path, layers(), None, base_models, extra)
    found = diff(tmp_path, run, hub, sandbox)
    assert list(found) == ["base"]
    status, detail = found["base"]
    assert status is Status.WARNING
    assert detail.startswith("not applicable: ") and reason in detail
    assert detail.endswith("; needs sign-off")
    assert run.step("weight-diff").checks[0].routine is True
    assert run.promotion_blockers(1, ["a@b.c"])[-1].startswith("1 warning(s) need sign-off")


def test_pre_quantised_weights_are_not_applicable(tmp_path: Path) -> None:
    run, hub, sandbox = setup(tmp_path, layers(), layers())
    (tmp_path / "q" / "files" / "config.json").write_text(
        '{"quantization_config": {"quant_method": "awq"}}'
    )
    assert diff(tmp_path, run, hub, sandbox)["base"][1].startswith(
        "not applicable: pre-quantised safetensors weights (awq)"
    )


def test_missing_or_large_base(tmp_path: Path) -> None:
    run, hub, sandbox = setup(tmp_path, layers(), None)
    hub.others[BASE] = HubError("not_found", "no such model")
    assert "is not on the Hub" in diff(tmp_path, run, hub, sandbox)["base"][1]
    hub.others[BASE] = HubError("unavailable", "timeout")
    assert diff(tmp_path, run, hub, sandbox)["base"] == (
        Status.FAILED,
        f"cannot read the base {BASE}: timeout",
    )
    data = WARN.model_dump(mode="json")
    data["weight_diff"] = {"max_base_gb": 0.000001, "warnings": True}
    run, hub, sandbox = setup(tmp_path / "big", layers(), layers())
    run_weight_diff(
        run, type(CONFIG).model_validate(data), Secrets(), hub, sandbox, tmp_path / "big" / "q"
    )
    assert "over weight_diff.max_base_gb" in run.step("weight-diff").checks[0].detail


def test_a_base_that_does_not_match_its_pin_fails(tmp_path: Path) -> None:
    base = layers()
    run, hub, sandbox = setup(tmp_path, tuned(base), base)
    sandbox.base_contents = {"model.safetensors": b"something else"}
    found = diff(tmp_path, run, hub, sandbox)
    assert found["download"][0] is Status.FAILED
    assert (
        "sha256 does not match the Hub" in found["download"][1]
        or "bytes, expected" in found["download"][1]
    )
    assert found["lineage"] == (Status.FAILED, "not run: the base was not downloaded")
    assert not (tmp_path / "q" / "base").exists()


def test_a_failed_diff_fails(tmp_path: Path) -> None:
    base = layers()
    run, hub, sandbox = setup(tmp_path, tuned(base), base)
    sandbox.weight_diff_result = {"task": "weight-diff", "ok": False, "error": "bad header"}
    found = diff(tmp_path, run, hub, sandbox)
    assert found["diff"] == (Status.FAILED, "the diff failed: bad header")
    assert run.step("weight-diff").status is Status.FAILED


def test_an_untrusted_base_is_not_diffed(tmp_path: Path) -> None:
    run, hub, sandbox = setup(tmp_path, layers(), layers())
    trust_bases(run, trusted=False)
    found = diff(tmp_path, run, hub, sandbox)
    assert list(found) == ["base"]
    assert found["base"] == (
        Status.WARNING,
        f"not applicable: the named base {BASE} is not trusted in the test; needs sign-off",
    )
    assert not [c for c in hub.calls if c[0] == "model_info"]


def test_a_base_not_pinned_at_resolve_is_not_diffed(tmp_path: Path) -> None:
    run, hub, sandbox = setup(tmp_path, layers(), layers())
    run.source.bases = []
    assert "not pinned at resolve" in diff(tmp_path, run, hub, sandbox)["base"][1]


def test_the_base_is_read_at_its_pinned_commit(tmp_path: Path) -> None:
    run, hub, sandbox = setup(tmp_path, layers(), layers())
    trust_bases(run, commit="c" * 40)
    diff(tmp_path, run, hub, sandbox)
    assert ("model_info", BASE, "c" * 40) in hub.calls
    assert ("model_info", BASE, "main") not in hub.calls


def both_sides(tmp_path: Path, ours: Any, base: Any, ours_encode: Any = f32) -> dict[str, Any]:
    write(tmp_path / "b" / "m.safetensors", base)
    write(tmp_path / "c" / "m.safetensors", ours, ours_encode)
    return weightdiff.compare(tmp_path / "c", ["m.safetensors"], tmp_path / "b", ["m.safetensors"])


def test_a_small_model_missing_the_bases_largest_tensor_is_not_its_lineage(
    tmp_path: Path,
) -> None:
    # Every tensor of the candidate matches, but the base holds a large embedding the
    # candidate lacks: most of the base's bytes were never compared.
    base = layers()
    base["model.embed_tokens.weight"] = RNG.normal(size=(4000, 8))
    ours = {n: v for n, v in base.items() if n != "model.embed_tokens.weight"}
    result = both_sides(tmp_path, ours, base)
    assert result["compared_bytes"] == result["candidate_bytes"]
    assert result["compared_base_bytes"] < result["base_bytes"] / 10
    found = lineage(result, BASE)
    assert found.status is Status.WARNING, found.detail
    assert "of the base's bytes" in found.detail


def test_high_byte_coverage_with_low_count_coverage_is_not_lineage(tmp_path: Path) -> None:
    base = {"big": RNG.normal(size=(400, 8))}
    ours = dict(base) | {f"extra.{i}": RNG.normal(size=(2, 2)) for i in range(20)}
    result = both_sides(tmp_path, ours, base)
    assert result["compared_bytes"] / result["candidate_bytes"] > 0.9
    assert lineage(result, BASE).status is Status.WARNING


def test_coverage_is_counted_on_each_side_in_its_own_dtype(tmp_path: Path) -> None:
    # bfloat16 against float32: the candidate's bytes are half the base's, and each side
    # is still fully compared.
    base = layers()
    result = both_sides(tmp_path, tuned(base), base, bf16)
    assert result["compared_bytes"] == result["candidate_bytes"]
    assert result["compared_base_bytes"] == result["base_bytes"] == 2 * result["candidate_bytes"]
    assert lineage(result, BASE).status is Status.PASSED


def test_other_dtypes_count_as_compared_only_when_equal(tmp_path: Path) -> None:
    def pair(ours: bytes) -> dict[str, Any]:
        safetensors(tmp_path / "b" / "q.safetensors", {"q": ("I32", [2], b"\1" * 8)})
        safetensors(tmp_path / "c" / "q.safetensors", {"q": ("I32", [2], ours)})
        return weightdiff.compare(
            tmp_path / "c", ["q.safetensors"], tmp_path / "b", ["q.safetensors"]
        )

    same = pair(b"\1" * 8)
    assert same["compared_bytes"] == same["compared_base_bytes"] == 8
    changed = pair(b"\2" * 8)
    assert changed["compared_bytes"] == changed["compared_base_bytes"] == 0


def test_nonfinite_tensors_do_not_count_as_compared(tmp_path: Path) -> None:
    base = layers()
    ours = tuned(base)
    ours["model.embed_tokens.weight"] = np.full((16, 8), np.nan)
    result = both_sides(tmp_path, ours, base)
    embed = 16 * 8 * 4
    assert result["compared_bytes"] == result["candidate_bytes"] - embed
    assert result["compared_base_bytes"] == result["base_bytes"] - embed


def degenerate(**counts: int) -> dict[str, Any]:
    result: dict[str, Any] = {
        "tensors": {},
        "shape_differs": {},
        "only_candidate": [],
        "only_base": [],
        "not_float": [],
        "candidate_count": 0,
        "base_count": 0,
        "candidate_bytes": 0,
        "base_bytes": 0,
        "compared_bytes": 0,
        "compared_base_bytes": 0,
    }
    result.update(counts)
    return result


@pytest.mark.parametrize(
    "counts",
    [{}, {"candidate_count": 3, "candidate_bytes": 12}, {"base_count": 3, "base_bytes": 12}],
)
def test_empty_comparisons_are_never_lineage(counts: dict[str, int]) -> None:
    found = lineage(degenerate(**counts), BASE)
    assert found.status is Status.WARNING


def test_an_identical_model_and_a_fine_tune_match_the_base(tmp_path: Path) -> None:
    base = layers()
    for ours in (base, tuned(base)):
        result = both_sides(tmp_path, ours, base)
        found = lineage(result, BASE)
        assert found.status is Status.PASSED, found.detail
        assert "100% of the base's bytes" in found.detail
        # Similarity is evidence, not a record of how the model was trained.
        assert found.detail.startswith(f"close to the named base {BASE}: ")
        assert "not proof of how it was trained" in found.detail


def test_a_chatglm_layout_base_is_compared_under_the_hf_glm_names(tmp_path: Path) -> None:
    # zai-org/glm-4-9b-chat keeps q, k and v fused; its -hf conversion splits them.
    rng = np.random.default_rng(5)
    q, kv, hidden, ffn = 8, 2, 8, 6
    qkv_w = rng.standard_normal((q + 2 * kv, hidden)).astype(np.float32)
    qkv_b = rng.standard_normal(q + 2 * kv).astype(np.float32)
    dense = rng.standard_normal((hidden, q)).astype(np.float32)
    up = rng.standard_normal((2 * ffn, hidden)).astype(np.float32)
    embed = rng.standard_normal((5, hidden)).astype(np.float32)
    old = {
        "transformer.embedding.word_embeddings.weight": embed,
        "transformer.encoder.layers.0.self_attention.query_key_value.weight": qkv_w,
        "transformer.encoder.layers.0.self_attention.query_key_value.bias": qkv_b,
        "transformer.encoder.layers.0.self_attention.dense.weight": dense,
        "transformer.encoder.layers.0.mlp.dense_h_to_4h.weight": up,
        "transformer.rotary_pos_emb.inv_freq": np.ones(4, dtype=np.float32),
    }
    new = {
        "model.embed_tokens.weight": embed,
        "model.layers.0.self_attn.q_proj.weight": qkv_w[:q],
        "model.layers.0.self_attn.k_proj.weight": qkv_w[q : q + kv],
        "model.layers.0.self_attn.v_proj.weight": qkv_w[q + kv :] + 1,  # changed
        "model.layers.0.self_attn.q_proj.bias": qkv_b[:q],
        "model.layers.0.self_attn.k_proj.bias": qkv_b[q : q + kv],
        "model.layers.0.self_attn.v_proj.bias": qkv_b[q + kv :],
        "model.layers.0.self_attn.o_proj.weight": dense,
        "model.layers.0.mlp.gate_up_proj.weight": up,
    }
    write(tmp_path / "b" / "m.safetensors", old)
    write(tmp_path / "c" / "m.safetensors", new)
    result = weightdiff.compare(
        tmp_path / "c", ["m.safetensors"], tmp_path / "b", ["m.safetensors"]
    )
    assert result["only_candidate"] == []
    assert result["only_base"] == ["transformer.rotary_pos_emb.inv_freq"]
    changed = {n for n, v in result["tensors"].items() if v[0]}
    assert changed == {"model.layers.0.self_attn.v_proj.weight"}
    assert len(result["tensors"]) == 9


def test_a_chatglm_candidate_against_a_chatglm_base_keeps_its_names(tmp_path: Path) -> None:
    w = np.ones((4, 4), dtype=np.float32)
    old = {"transformer.encoder.layers.0.mlp.dense_4h_to_h.weight": w}
    write(tmp_path / "b" / "m.safetensors", old)
    write(tmp_path / "c" / "m.safetensors", old)
    result = weightdiff.compare(
        tmp_path / "c", ["m.safetensors"], tmp_path / "b", ["m.safetensors"]
    )
    assert list(result["tensors"]) == ["transformer.encoder.layers.0.mlp.dense_4h_to_h.weight"]


# -- peaks the base already has ----------------------------------------------------------


def test_bert_layernorm_is_compared_across_old_and_new_names(tmp_path: Path) -> None:
    new = {
        "bert.embeddings.LayerNorm.weight": np.ones(4),
        "bert.encoder.layer.0.output.LayerNorm.bias": np.full(4, 2.0),
        "bert.encoder.layer.0.output.dense.weight": np.ones((4, 4)),
        "cls.predictions.transform.LayerNorm.weight": np.ones(4),
    }
    old = {
        n.replace("LayerNorm.weight", "LayerNorm.gamma").replace(
            "LayerNorm.bias", "LayerNorm.beta"
        ): v
        for n, v in new.items()
    }
    for i, (ours, base) in enumerate([(new, old), (old, new), (old, old)]):
        result = both_sides(tmp_path / str(i), ours, base)
        assert set(result["tensors"]) == set(ours)
        assert not result["only_candidate"] and not result["only_base"]
        assert all(v[0] == 0 for v in result["tensors"].values())


def test_a_bert_layernorm_under_both_names_is_reported(tmp_path: Path) -> None:
    weight, gamma = "bert.embeddings.LayerNorm.weight", "bert.embeddings.LayerNorm.gamma"
    both = {weight: np.ones(4), gamma: np.ones(4)}
    assert both_sides(tmp_path / "a", both, {gamma: np.ones(4)})["only_candidate"] == [weight]
    assert both_sides(tmp_path / "b", {weight: np.ones(4)}, both)["only_base"] == [gamma]


def peak_ratio(values: np.ndarray[Any, Any]) -> float:
    as_f32 = values.astype("<f4").astype(np.float64)
    return float(np.abs(as_f32).max() / np.sqrt(np.mean(as_f32 * as_f32)))


def with_outlier(values: np.ndarray[Any, Any], at: tuple[int, int], value: float) -> Any:
    out = values.copy()
    out[at] = value
    return out


def flag_peaks(run: RunState, model: dict[str, np.ndarray[Any, Any]], names: list[str]) -> None:
    """The scan step as it would have finished: a tensor warning per named tensor."""
    found = [
        TensorFinding(
            path="model.safetensors",
            tensor=name,
            code="peak_rms",
            severity="warning",
            observed=peak_ratio(model[name]),
            threshold=float(PEAK_LIMIT),
        )
        for name in names
    ]
    lines = [f.message() for f in found]
    scan = run.step("scan")
    scan.checks = [
        Check(
            name="tensor-anomalies",
            status=Status.WARNING,
            detail="13 tensor(s) checked, 0 skipped, " + "; ".join(lines),
            items=lines,
            tensor_findings=found,
            findings=[f"id-{i}" for i in range(len(found))],
            reason=Reason.FINDING,
        )
    ]
    scan.finish()


def peaked_models(
    inherited: bool,
) -> tuple[dict[str, np.ndarray[Any, Any]], dict[str, np.ndarray[Any, Any]]]:
    rng = np.random.default_rng(11)
    base = layers()
    big = rng.normal(size=(80, 80))
    base["model.layers.2.self_attn.q_proj.weight"] = (
        with_outlier(big, (17, 5), 114.0) if inherited else big
    )
    base["model.layers.3.self_attn.q_proj.weight"] = rng.normal(size=(80, 80))
    candidate = tuned(base)
    name = "model.layers.2.self_attn.q_proj.weight"
    candidate[name] = with_outlier(candidate[name], (17, 5), 116.0)
    return base, candidate


def test_a_peak_the_base_already_has_becomes_a_note(tmp_path: Path) -> None:
    base, candidate = peaked_models(inherited=True)
    run, hub, sandbox = setup(tmp_path, candidate, base)
    name = "model.layers.2.self_attn.q_proj.weight"
    flag_peaks(run, candidate, [name])
    assert peak_ratio(base[name]) >= 0.9 * PEAK_LIMIT
    found = diff(tmp_path, run, hub, sandbox)
    job = next(j for j in sandbox.jobs if j["task"] == "weight-diff")
    assert job["peaks"] == [name]
    check = run.step("scan").checks[0]
    assert check.status is Status.PASSED, check.detail
    assert check.inherited == ["id-0"]
    assert check.findings == [] and check.tensor_findings == []
    assert (
        check.detail == f"13 tensor(s) checked, 0 skipped; 1 peak(s) inherited from {BASE} (notes)"
    )
    assert run.step("scan").status is Status.PASSED
    assert found["inherited"][0] is Status.PASSED
    assert "at the same element" in found["inherited"][1]


def test_a_peak_only_the_fine_tune_has_stays_a_warning(tmp_path: Path) -> None:
    base, candidate = peaked_models(inherited=False)
    run, hub, sandbox = setup(tmp_path, candidate, base)
    flag_peaks(run, candidate, ["model.layers.2.self_attn.q_proj.weight"])
    found = diff(tmp_path, run, hub, sandbox)
    check = run.step("scan").checks[0]
    assert check.status is Status.WARNING
    assert check.inherited == [] and check.findings == ["id-0"]
    assert "inherited" not in found


def test_only_the_inherited_peak_is_taken_out(tmp_path: Path) -> None:
    base, candidate = peaked_models(inherited=True)
    planted = "model.layers.3.self_attn.q_proj.weight"
    candidate[planted] = with_outlier(candidate[planted], (40, 2), 120.0)
    run, hub, sandbox = setup(tmp_path, candidate, base)
    flag_peaks(run, candidate, ["model.layers.2.self_attn.q_proj.weight", planted])
    diff(tmp_path, run, hub, sandbox)
    check = run.step("scan").checks[0]
    assert check.status is Status.WARNING
    assert check.inherited == ["id-0"] and check.findings == ["id-1"]
    assert [f.tensor for f in check.tensor_findings] == [planted]
    assert check.detail.endswith(f"; 1 peak(s) inherited from {BASE} (notes)")
    assert planted in check.detail


@pytest.mark.parametrize(
    ("pair", "observed", "inherited"),
    [
        ([65.5, 4613, 63.7, 4613], 65.5, True),  # the Qwen2.5-0.5B-Instruct case
        ([65.5, 4613, 63.7, 4614], 65.5, False),  # the base peaks elsewhere
        ([65.5, 4613, 57.0, 4613], 65.5, False),  # the base is well under the limit
        ([90.0, 4613, 64.0, 4613], 90.0, False),  # the fine-tune grew it too much
        ([65.5, 4613, 63.7, 4613], 70.0, False),  # not the tensor the scan measured
        (["65.5", 4613, 63.7, 4613], 65.5, False),
        ([65.5, 4613, 63.7], 65.5, False),
    ],
)
def test_what_counts_as_inherited(pair: Any, observed: float, inherited: bool) -> None:
    assert (_inherited(pair, observed) is not None) is inherited


def test_a_failed_lineage_inherits_nothing(tmp_path: Path) -> None:
    base, _ = peaked_models(inherited=True)
    unrelated = {n: np.random.default_rng(3).normal(size=v.shape) for n, v in base.items()}
    name = "model.layers.2.self_attn.q_proj.weight"
    unrelated[name] = with_outlier(unrelated[name], (17, 5), 116.0)
    run, hub, sandbox = setup(tmp_path, unrelated, base)
    flag_peaks(run, unrelated, [name])
    found = diff(tmp_path, run, hub, sandbox)
    assert found["lineage"][0] is Status.WARNING
    assert run.step("scan").checks[0].status is Status.WARNING


# -- findings are notes by default ----------------------------------------------------------


def test_by_default_what_the_diff_finds_is_a_note(tmp_path: Path) -> None:
    base = layers()
    edited = tuned(base, edit={"model.layers.3.mlp.down_proj.weight": 2.0})
    run, hub, sandbox = setup(tmp_path, edited, base)
    found = diff(tmp_path, run, hub, sandbox, CONFIG)
    assert found["changes"][0] is Status.PASSED
    assert found["changes"][1].startswith("note: ")
    assert "model.layers.3.mlp.down_proj.weight" in found["changes"][1]
    assert run.step("weight-diff").status is Status.PASSED
    assert not [c for c in run.step("weight-diff").checks if c.status is Status.WARNING]


def test_by_default_no_named_base_is_a_note(tmp_path: Path) -> None:
    run, hub, sandbox = setup(tmp_path, layers(), None, base_models=())
    found = diff(tmp_path, run, hub, sandbox, CONFIG)
    assert found["base"][0] is Status.PASSED
    assert found["base"][1].startswith("note: not applicable")
    assert run.promotion_blockers() == [] or not any(
        "weight-diff" in b for b in run.promotion_blockers()
    )


def test_a_diff_that_cannot_run_still_fails(tmp_path: Path) -> None:
    base = layers()
    run, hub, sandbox = setup(tmp_path, tuned(base), base)
    sandbox.base_contents = {"model.safetensors": b"something else"}
    found = diff(tmp_path, run, hub, sandbox, CONFIG)
    assert found["download"][0] is Status.FAILED
    assert run.step("weight-diff").status is Status.FAILED


def test_inherited_peaks_still_need_lineage_when_findings_are_notes(tmp_path: Path) -> None:
    base, _ = peaked_models(inherited=True)
    unrelated = {n: np.random.default_rng(3).normal(size=v.shape) for n, v in base.items()}
    name = "model.layers.2.self_attn.q_proj.weight"
    unrelated[name] = with_outlier(unrelated[name], (17, 5), 116.0)
    run, hub, sandbox = setup(tmp_path, unrelated, base)
    flag_peaks(run, unrelated, [name])
    found = diff(tmp_path, run, hub, sandbox, CONFIG)
    # A model that does not come from its named base stays a warning, not a note, even when
    # the rest of the diff only informs: lineage is in SUSPICIOUS.
    assert found["lineage"][0] is Status.WARNING
    assert found["lineage"][1].startswith("not derived")
    assert run.step("scan").checks[0].status is Status.WARNING


def test_a_note_does_not_ask_for_sign_off(tmp_path: Path) -> None:
    run, hub, sandbox = setup(tmp_path, layers(), None, base_models=())
    found = diff(tmp_path, run, hub, sandbox, CONFIG)
    assert "sign-off" not in found["base"][1]
    warned = diff(tmp_path / "w", *setup(tmp_path / "w", layers(), None, base_models=()))
    assert warned["base"][1].endswith("; needs sign-off")


def test_a_heavily_retrained_model_still_inherits_a_peak_at_the_same_element(
    tmp_path: Path,
) -> None:
    base, _ = peaked_models(inherited=True)
    retrained = tuned(base, scale=1.1)
    name = "model.layers.2.self_attn.q_proj.weight"
    retrained[name] = with_outlier(tuned(base)[name], (17, 5), 116.0)
    run, hub, sandbox = setup(tmp_path, retrained, base)
    flag_peaks(run, retrained, [name])
    found = diff(tmp_path, run, hub, sandbox, CONFIG)
    # A borderline lineage (a heavy retrain, median cosine ~0.73) also needs sign-off now,
    # rather than being demoted to a note; the inherited-peak scan still passes.
    assert found["lineage"][0] is Status.WARNING
    assert found["lineage"][1].startswith("far from"), found["lineage"][1]
    assert run.step("scan").checks[0].status is Status.PASSED
    assert "at the same element" in found["inherited"][1]


def test_computed_buffers_on_one_side_are_not_reported(tmp_path: Path) -> None:
    base = layers()
    candidate = tuned(base)
    base["model.layers.0.self_attn.rotary_emb.inv_freq"] = np.arange(8.0)
    candidate["transformer.rotary_pos_emb.inv_freq"] = np.arange(8.0)
    run, hub, sandbox = setup(tmp_path, candidate, base)
    found = diff(tmp_path, run, hub, sandbox, WARN)
    assert "inv_freq" not in found["changes"][1]
    assert "not in the base" not in found["changes"][1]
    assert "not in the model" not in found["changes"][1]
