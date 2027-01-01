"""The GPU test's shard tier: the probe that runs in the container, the host's review,
and the tier rules in the step. No GPU is used: the probe falls back to NumPy."""

import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from lazaret_ml.gpu import harness, shard_probe, shard_review
from lazaret_ml.gpu.provisioning import SERVING_GPU_MINIMUM
from lazaret_ml.runs import Reason, Status
from lazaret_ml.sandbox.docker import Completed
from test_gpu_test import GOOD, FakeHost, gpu, ready_run

HIDDEN, INTER, VOCAB = 16, 8, 32


def write_safetensors(path: Path, tensors: dict[str, tuple[str, np.ndarray]]) -> None:
    """dtype name -> raw array (BF16 and F8_E4M3 as their bit patterns)."""
    header: dict[str, Any] = {}
    data = b""
    for name, (dtype, array) in tensors.items():
        raw = np.ascontiguousarray(array).tobytes()
        header[name] = {
            "dtype": dtype,
            "shape": list(array.shape),
            "data_offsets": [len(data), len(data) + len(raw)],
        }
        data += raw
    encoded = json.dumps(header).encode()
    path.write_bytes(struct.pack("<Q", len(encoded)) + encoded + data)


def bf16(values: np.ndarray) -> np.ndarray:
    return (values.astype(np.float32).view(np.uint32) >> 16).astype(np.uint16)


def model(
    folder: Path,
    *,
    experts: int = 4,
    style: str = "mixtral",
    poison: dict[int, np.ndarray] | None = None,
    extra: dict[str, tuple[str, np.ndarray]] | None = None,
) -> Path:
    rng = np.random.default_rng(1)
    names = ("w1", "w3", "w2") if style == "mixtral" else ("gate_proj", "up_proj", "down_proj")
    prefix = "block_sparse_moe" if style == "mixtral" else "mlp"
    tensors: dict[str, tuple[str, np.ndarray]] = {
        "model.embed_tokens.weight": ("BF16", bf16(rng.normal(size=(VOCAB, HIDDEN)))),
        "lm_head.weight": ("F32", rng.normal(size=(VOCAB, HIDDEN)).astype(np.float32)),
    }
    for e in range(experts):
        unit = f"model.layers.1.{prefix}.experts.{e}"
        gate = rng.normal(scale=0.3, size=(INTER, HIDDEN)).astype(np.float32)
        if poison and e in poison:
            gate = poison[e]
        tensors[f"{unit}.{names[0]}.weight"] = ("F32", gate)
        tensors[f"{unit}.{names[1]}.weight"] = (
            "BF16",
            bf16(rng.normal(scale=0.3, size=(INTER, HIDDEN))),
        )
        tensors[f"{unit}.{names[2]}.weight"] = (
            "F32",
            rng.normal(scale=0.3, size=(HIDDEN, INTER)).astype(np.float32),
        )
    tensors.update(extra or {})
    folder.mkdir(parents=True, exist_ok=True)
    write_safetensors(folder / "model.safetensors", tensors)
    (folder / "config.json").write_text('{"model_type": "minimax"}', encoding="utf-8")
    return folder


# -- the probe in the container ---------------------------------------------------------


def test_fp8_e4m3_decodes_like_the_format() -> None:
    table = shard_probe.FP8
    assert table[0x38] == 1.0 and table[0xB8] == -1.0
    assert table[0x7E] == 448.0 and table[0x01] == 2.0**-9
    assert math.isnan(table[0x7F]) and math.isnan(table[0xFF])


def test_fp8_weights_are_scaled_by_their_blocks(tmp_path: Path) -> None:
    weight = np.full((4, 4), 0x38, dtype=np.uint8)  # every value 1.0
    scale = np.array([[2.0, 3.0], [5.0, 7.0]], dtype=np.float32)
    path = tmp_path / "m"
    path.mkdir()
    write_safetensors(
        path / "model.safetensors",
        {"a.weight": ("F8_E4M3", weight), "a.weight_scale_inv": ("F32", scale)},
    )
    values = shard_probe.Tensors(path).read("a.weight", (2, 2))
    assert values.tolist() == [[2, 2, 3, 3], [2, 2, 3, 3], [5, 5, 7, 7], [5, 5, 7, 7]]
    write_safetensors(path / "model.safetensors", {"a.weight": ("F8_E4M3", weight)})
    with pytest.raises(shard_probe.ShardError, match="block scale"):
        shard_probe.Tensors(path).read("a.weight")


@pytest.mark.parametrize("style", ["mixtral", "deepseek"])
def test_every_unit_is_probed_with_both_naming_styles(tmp_path: Path, style: str) -> None:
    folder = model(tmp_path / "m", style=style)
    result = shard_probe.probe(folder, seconds=60, seed=7)
    assert result["complete"] and result["units_total"] == 4 and not result["skipped"]
    assert result["device"] == "cpu"
    assert all(p["finite"] and len(p["tokens"]) == shard_probe.INPUTS for p in result["probed"])
    assert all(0 <= t < VOCAB for p in result["probed"] for t in p["tokens"])
    # The same seed gives the same inputs and order: the run is reproducible from the record.
    assert shard_probe.probe(folder, seconds=60, seed=7)["probed"] == result["probed"]


def test_a_unit_without_all_three_projections_is_not_a_unit(tmp_path: Path) -> None:
    lone = {
        "model.layers.2.mlp.experts.0.gate_proj.weight": (
            "F32",
            np.zeros((INTER, HIDDEN), np.float32),
        )
    }
    folder = model(tmp_path / "m", extra=lone)
    assert len(shard_probe.units(shard_probe.Tensors(folder))) == 4


def test_a_nan_expert_and_an_unreadable_one_are_reported(tmp_path: Path) -> None:
    nan = np.full((INTER, HIDDEN), np.nan, dtype=np.float32)
    folder = model(tmp_path / "m", poison={2: nan})
    # A unit with a dtype the probe cannot read is skipped with the reason, not dropped.
    odd = {
        f"model.layers.3.mlp.{p}.weight": ("I8", np.zeros((2, 2), np.int8))
        for p in ("gate_proj", "up_proj", "down_proj")
    }
    write_odd = model(tmp_path / "n", poison={2: nan}, extra=odd)
    result = shard_probe.probe(write_odd, seconds=60, seed=1)
    bad = [p for p in result["probed"] if not p["finite"]]
    assert [p["unit"] for p in bad] == ["model.layers.1.block_sparse_moe.experts.2"]
    assert bad[0]["rms"] is None and bad[0]["tokens"] == []
    assert result["skipped"] == [
        ["model.layers.3.mlp", "model.layers.3.mlp.gate_proj.weight: unsupported dtype I8"]
    ]
    assert folder.exists()


def test_the_time_budget_stops_the_probe(tmp_path: Path) -> None:
    result = shard_probe.probe(model(tmp_path / "m"), seconds=-1, seed=1)
    assert not result["complete"] and result["probed"] == []


# -- the host's review ------------------------------------------------------------------


def review_of(probed: list[dict[str, Any]], total: int | None = None) -> shard_review.Review:
    return shard_review.parse(
        {
            "units_total": total or len(probed),
            "complete": True,
            "device": "cuda",
            "seed": 5,
            "probed": probed,
            "skipped": [],
        }
    )


def unit(i: int, rms: float = 1.0, tokens: list[int] | None = None) -> dict[str, Any]:
    return {
        "unit": f"model.layers.1.mlp.experts.{i}",
        "finite": True,
        "rms": rms,
        "tokens": tokens or [],
    }


def test_an_explosive_expert_is_a_finding_and_ordinary_spread_is_not() -> None:
    clean = [unit(i, rms) for i, rms in enumerate([0.5, 1.0, 2.0, 4.0])]
    assert shard_review.judge(review_of(clean), {}) == []
    loud = [*clean, unit(9, 5000.0)]
    assert shard_review.judge(review_of(loud), {}) == [
        "model.layers.1.mlp.experts.9: output size 5e+03 for unit-size inputs"
    ]
    # With too few peers only the absolute bound applies.
    assert shard_review.judge(review_of([unit(0, 1.0), unit(1, 900.0)]), {}) == []
    assert shard_review.judge(review_of([unit(0, 2e4)]), {})


def test_decoded_output_that_looks_like_a_payload_is_a_finding(tmp_path: Path) -> None:
    vocab = {"Ġcurl": 0, "Ġhttp": 1, "://": 2, "x": 3, "Paris": 4, "%TEMP%": 5, "\\d.exe": 6}
    (tmp_path / "tokenizer.json").write_text(
        json.dumps({"model": {"type": "BPE", "vocab": vocab, "merges": []}}), encoding="utf-8"
    )
    vocabulary = shard_review.decoder({"tokenizer.json": tmp_path / "tokenizer.json"})
    assert vocabulary[0] == " curl" and vocabulary[4] == "Paris"
    probed = [unit(0, tokens=[0, 1, 2, 3]), unit(1, tokens=[4, 4]), unit(2, tokens=[5, 6])]
    findings = shard_review.judge(review_of(probed), vocabulary)
    assert findings == [
        "model.layers.1.mlp.experts.0: output decodes to a network fetch ' curl http://x'",
        "model.layers.1.mlp.experts.2: output decodes to a command or executable '%TEMP%\\\\d.exe'",
    ]


def test_kimi_tiktoken_files_are_decoded(tmp_path: Path) -> None:
    import base64

    lines = [
        f"{base64.b64encode(t.encode()).decode()} {i}" for i, t in enumerate(["power", "shell"])
    ]
    (tmp_path / "tiktoken.model").write_text("\n".join(lines) + "\n", encoding="utf-8")
    vocabulary = shard_review.decoder({"tiktoken.model": tmp_path / "tiktoken.model"})
    assert shard_review.payload(vocabulary[0] + vocabulary[1]) == "a command or executable"


@pytest.mark.parametrize(
    "change",
    [
        {"rms": float("nan")},
        {"rms": True},
        {"tokens": [-1]},
        {"tokens": [True]},
        {"finite": False},  # not finite but with a size and tokens
        {"unit": ""},
    ],
)
def test_malformed_probe_results_are_rejected(change: dict[str, Any]) -> None:
    item = {**unit(0, tokens=[1]), **change}
    with pytest.raises(shard_review.ShardReviewError):
        review_of([item])


def test_a_unit_reported_twice_or_more_units_than_exist_is_rejected() -> None:
    with pytest.raises(shard_review.ShardReviewError, match="twice"):
        review_of([unit(0), unit(0)])
    with pytest.raises(shard_review.ShardReviewError):
        review_of([unit(0), unit(1)], total=1)


# -- the harness and the step -----------------------------------------------------------


def test_the_harness_runs_the_probe_for_a_shard_job(tmp_path: Path) -> None:
    folder = model(tmp_path / "m")
    result: dict[str, Any] = {}
    harness.run_shard({"shard_seconds": 60, "shard_seed": 3}, result, model=str(folder))
    assert result["ok"] and result["shard"]["units_total"] == 4


def shard_result(probed: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    probed = probed if probed is not None else [unit(i) for i in range(4)]
    shard = {
        "units_total": len(probed),
        "complete": True,
        "device": "cuda",
        "seed": 11,
        "probed": probed,
        "skipped": [],
        "input_rows": [],
    }
    return {
        **{k: GOOD[k] for k in ("programs", "interfaces")},
        "ok": True,
        "engine": "shard probe",
        "shard": shard,
    }


class JobHost(FakeHost):
    """Keeps the job files too."""

    def __init__(self, result: dict[str, Any]) -> None:
        super().__init__(result)
        self.job: dict[str, Any] = {}
        self.job_files: list[str] = []

    def upload(self, files: Any, dest: str, timeout: float) -> None:
        super().upload(files, dest, timeout)
        if dest.endswith("/job"):
            self.job_files = [name for name, _ in files]
            self.job = json.loads(dict(files)["job.json"].read_text(encoding="utf-8"))


def kimi(tmp_path: Path) -> Any:
    run = ready_run(tmp_path)
    (tmp_path / "quarantine" / "files" / "config.json").write_text(
        '{"model_type":"kimi_k2"}', encoding="utf-8"
    )
    return run


def test_a_kimi_model_gets_the_shard_tier_on_one_gpu(tmp_path: Path) -> None:
    assert SERVING_GPU_MINIMUM["kimi_k2"] > 1
    run = kimi(tmp_path)
    host = JobHost(shard_result())
    found = gpu(tmp_path, run, host)
    assert host.job["shard"] is True and host.job["gpus"] == 1
    assert host.job["trust_remote_code"] is False and host.job["agent_tool_parser"] is None
    assert "shard_probe.py" in host.job_files
    assert found["shard-probe"][0] is Status.PASSED, found
    assert "probed 4 of 4 feed-forward unit(s) on cuda, seed 11" in found["shard-probe"][1]
    status, detail = found["tier"]
    assert status is Status.WARNING and "16 GPUs for this model family" in detail
    tier = next(c for c in run.step("gpu-test").checks if c.name == "tier")
    assert tier.routine
    assert "load" not in found and "prompts" not in found
    assert found["activity"][0] is Status.PASSED
    assert run.executions["gpu-test"].tools["detonation_tier"] == "shard"
    evidence = list((tmp_path / "runs").rglob("shard-probe-*.json"))
    assert len(evidence) == 1


def test_a_dense_model_stays_on_the_full_tier_unless_shard_is_set(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    found = gpu(tmp_path, run, JobHost(GOOD))
    assert "tier" not in found and found["load"][0] is Status.PASSED
    run = ready_run(tmp_path)
    host = JobHost(shard_result())
    found = gpu(tmp_path, run, host, detonation_tier="shard")
    assert host.job["shard"] is True and "detonation_tier: full)" in found["tier"][1]


def test_a_shard_finding_blocks_shard_reruns_and_survives_a_full_run(tmp_path: Path) -> None:
    run = kimi(tmp_path)
    loud = shard_result([unit(0), unit(1), unit(2), unit(3, 9e5)])
    found = gpu(tmp_path, run, JobHost(loud))
    status, detail = found["shard-probe"]
    assert status is Status.FAILED and "experts.3: output size 9e+05" in detail
    assert "full tier must run before promotion" in detail
    assert run.step("gpu-test").status is Status.FAILED

    # Another shard run, with a different sample, cannot clear it.
    rerun = JobHost(shard_result())
    found = gpu(tmp_path, run, rerun)
    assert not rerun.job, "no machine work for a refused shard rerun"
    status, detail = found["shard-probe"]
    assert status is Status.FAILED and detail.startswith("earlier shard finding: ")
    assert "cannot clear it" in detail

    # A full run may follow, and the finding stays as a warning for the approver.
    sixteen = JobHost(GOOD)
    sixteen.watch = {"nvidia-smi": Completed(0, "NVIDIA H200\n" * 16, "")}
    found = gpu(tmp_path, run, sixteen, detonation_tier="full")
    assert sixteen.job["shard"] is False and sixteen.job["gpus"] == 16
    status, detail = found["shard-probe"]
    assert status is Status.WARNING and "experts.3: output size 9e+05" in detail
    assert detail.count("earlier shard finding: ") == 1
    check = next(c for c in run.step("gpu-test").checks if c.name == "shard-probe")
    assert check.reason is Reason.FINDING
    assert found["load"][0] is Status.PASSED


def test_a_malformed_or_empty_shard_result_fails(tmp_path: Path) -> None:
    broken = shard_result()
    broken["shard"]["probed"] = "everything"
    found = gpu(tmp_path, kimi(tmp_path), JobHost(broken))
    assert found["shard-probe"][0] is Status.FAILED and "malformed" in found["shard-probe"][1]
    found = gpu(tmp_path, kimi(tmp_path), JobHost(shard_result([])))
    assert found["shard-probe"][0] is Status.FAILED
    assert "no unit could be probed" in found["shard-probe"][1]
