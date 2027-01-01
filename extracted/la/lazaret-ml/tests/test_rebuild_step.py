"""Step 7, the rebuild, with a fake sandbox that runs the real rebuild code."""

import hashlib
import json
import struct
from pathlib import Path
from typing import Any

import pytest

from fakes import COMMIT, FakeSandbox
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import Mode, PinnedFile, RunState, Status, new_run
from lazaret_ml.sandbox.docker import TaskOutput
from lazaret_ml.steps.rebuild import CHECKS, make_plan, run_rebuild, target_name
from lazaret_ml.worker.rebuild import rebuild_one, run_jobs, verify_one
from weightfiles import (
    ONE,
    f32,
    gguf,
    glob,
    num,
    q8_block,
    safetensors,
    simple_checkpoint,
    state_dict,
    storage,
    tensor,
    text,
    torch_zip,
    tup,
)

KINDS = {".bin": "pytorch-pickle", ".safetensors": "safetensors", ".gguf": "gguf", ".json": "data"}


def make_run(tmp_path: Path, files: dict[str, Path | bytes], mode: Mode = Mode.NORMAL) -> RunState:
    run = new_run(parse_model_ref("org/model"), mode, skip=None)
    run.source.commit = COMMIT
    for step in ("download", "scan"):
        run.step(step).status = Status.PASSED
    for rel, content in files.items():
        target = tmp_path / "quarantine" / "files" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        data = content.read_bytes() if isinstance(content, Path) else content
        target.write_bytes(data)
        kind = KINDS[Path(rel).suffix]
        run.files.append(
            PinnedFile(path=rel, size=len(data), blob_id="0" * 40, kind=kind, downloaded=True)
        )
    return run


def rebuild(tmp_path: Path, run: RunState, sandbox: FakeSandbox | None = None) -> RunState:
    run_rebuild(run, sandbox or FakeSandbox(), tmp_path / "quarantine")
    return run


def statuses(run: RunState) -> dict[str, Status]:
    return {c.name: c.status for c in run.step("rebuild").checks}


def details(run: RunState) -> dict[str, str]:
    return {c.name: c.detail for c in run.step("rebuild").checks}


@pytest.mark.parametrize(
    ("path", "kind", "target"),
    [
        ("pytorch_model.bin", "pytorch-pickle", "model.safetensors"),
        (
            "sub/pytorch_model-00001-of-00002.bin",
            "pytorch-pickle",
            "sub/model-00001-of-00002.safetensors",
        ),
        ("consolidated.00.pth", "pytorch-pickle", "consolidated.00.safetensors"),
        ("model.safetensors", "safetensors", "model.safetensors"),
        ("m.Q4_K_M.gguf", "gguf", "m.Q4_K_M.gguf"),
    ],
)
def test_target_names(path: str, kind: str, target: str) -> None:
    assert target_name(path, kind) == target


def test_pickle_checkpoint_is_rebuilt_as_safetensors(tmp_path: Path) -> None:
    checkpoint = simple_checkpoint(tmp_path / "src.bin")
    run = rebuild(
        tmp_path, make_run(tmp_path, {"pytorch_model.bin": checkpoint, "config.json": b"{}"})
    )
    assert run.step("rebuild").status is Status.PASSED, details(run)
    assert [c.name for c in run.step("rebuild").checks] == list(CHECKS)
    assert "1 pickle to safetensors" in details(run)["rebuild"]
    assert "3 tensor(s) in 1 file(s) unchanged" in details(run)["tensors"]
    assert "canonical form" not in details(run)["tensors"]
    [file] = run.rebuilt
    out = tmp_path / "quarantine" / "rebuilt" / "model.safetensors"
    assert file.path == "model.safetensors"
    assert file.source == "pytorch_model.bin"
    assert file.sha256 == hashlib.sha256(out.read_bytes()).hexdigest()
    assert file.tensors == 3


def test_pickles_next_to_safetensors_are_dropped(tmp_path: Path) -> None:
    weights = safetensors(tmp_path / "s.safetensors", {"w": ("F32", [2], f32(1, 2))})
    files: dict[str, Path | bytes] = {
        "model.safetensors": weights,
        "pytorch_model.bin": simple_checkpoint(tmp_path / "src.bin"),
        "pytorch_model.bin.index.json": b"{}",
    }
    run = rebuild(tmp_path, make_run(tmp_path, files))
    assert run.step("rebuild").status is Status.PASSED, details(run)
    assert [f.path for f in run.rebuilt] == ["model.safetensors"]
    assert set(run.dropped) == {"pytorch_model.bin", "pytorch_model.bin.index.json"}


def test_sharded_pickles_get_a_new_index(tmp_path: Path) -> None:
    shard = simple_checkpoint(tmp_path / "a.bin")
    files: dict[str, Path | bytes] = {
        "pytorch_model-00001-of-00002.bin": shard,
        "pytorch_model-00002-of-00002.bin": shard,
        "pytorch_model.bin.index.json": b"{}",
    }
    run = make_run(tmp_path, files)
    plan = make_plan(run)
    assert [j["target"] for j in plan.jobs] == [
        "model-00001-of-00002.safetensors",
        "model-00002-of-00002.safetensors",
    ]
    assert plan.indexes == {"model.safetensors.index.json": "."}
    assert plan.dropped == {
        "pytorch_model.bin.index.json": "replaced by model.safetensors.index.json"
    }


def test_index_is_written_for_converted_shards(tmp_path: Path) -> None:
    files: dict[str, Path | bytes] = {
        "pytorch_model-00001-of-00001.bin": simple_checkpoint(tmp_path / "a.bin"),
        "pytorch_model.bin.index.json": b"{}",
    }
    run = rebuild(tmp_path, make_run(tmp_path, files))
    assert run.step("rebuild").status is Status.PASSED, details(run)
    index = json.loads((tmp_path / "quarantine/rebuilt/model.safetensors.index.json").read_text())
    assert index["weight_map"] == {
        "b": "model-00001-of-00001.safetensors",
        "w": "model-00001-of-00001.safetensors",
        "w_t": "model-00001-of-00001.safetensors",
    }
    assert index["metadata"]["total_size"] == 4 + 24 + 24
    assert [f.path for f in run.rebuilt][-1] == "model.safetensors.index.json"


def test_malicious_pickle_fails_the_rebuild(tmp_path: Path) -> None:
    evil = b"\x80\x02" + glob("os", "system") + tup(text("echo pwned")) + b"R."
    run = rebuild(
        tmp_path, make_run(tmp_path, {"pytorch_model.bin": torch_zip(tmp_path / "e.bin", evil, {})})
    )
    assert statuses(run)["rebuild"] is Status.FAILED
    assert "os.system, which is not allowed" in details(run)["rebuild"]
    assert run.rebuilt == []


def test_changed_tensor_after_the_rebuild_fails(tmp_path: Path) -> None:
    def tamper(quarantine: Path) -> None:
        path = quarantine / "rebuilt" / "model.safetensors"
        data = bytearray(path.read_bytes())
        data[-1] ^= 0xFF
        path.write_bytes(bytes(data))

    run = make_run(tmp_path, {"pytorch_model.bin": simple_checkpoint(tmp_path / "a.bin")})
    rebuild(tmp_path, run, FakeSandbox(after_rebuild=tamper))
    assert statuses(run)["tensors"] is Status.FAILED
    assert "1 tensor(s) changed" in details(run)["tensors"]
    assert run.rebuilt == []


def test_unplanned_file_in_rebuilt_fails(tmp_path: Path) -> None:
    def plant(quarantine: Path) -> None:
        (quarantine / "rebuilt" / "extra.bin").write_bytes(b"x")

    run = make_run(tmp_path, {"pytorch_model.bin": simple_checkpoint(tmp_path / "a.bin")})
    rebuild(tmp_path, run, FakeSandbox(after_rebuild=plant))
    assert statuses(run)["rebuild"] is Status.FAILED
    assert "extra.bin" in details(run)["rebuild"]


def test_hidden_gguf_data_is_cleared_and_warned_about(tmp_path: Path) -> None:
    blocks = q8_block(ONE, bytes(range(32))) + q8_block(0, b"hidden payload in a zero block!!")
    source = gguf(tmp_path / "m.gguf", [("q", (64,), 8, blocks)], trailing=b"more")
    run = rebuild(tmp_path, make_run(tmp_path, {"m.gguf": source}))
    assert statuses(run)["tensors"] is Status.PASSED
    # The bytes under the zero scale changed, so "unchanged" is said of values only.
    assert details(run)["tensors"].endswith(
        "; the 1 GGUF file(s) compared in canonical form (hidden bytes cleared, see "
        "canonical), not byte for byte"
    )
    assert statuses(run)["canonical"] is Status.WARNING
    detail = details(run)["canonical"]
    assert "1 block(s) held data under a zero scale" in detail
    assert "4 byte(s) after the last tensor" in detail
    assert b"hidden payload" not in (tmp_path / "quarantine/rebuilt/m.gguf").read_bytes()


def test_clean_gguf_passes(tmp_path: Path) -> None:
    source = gguf(tmp_path / "m.gguf", [("a", (2,), 0, f32(1, 2))])
    run = rebuild(tmp_path, make_run(tmp_path, {"m.gguf": source}))
    assert run.step("rebuild").status is Status.PASSED, details(run)
    assert run.rebuilt[0].format == "gguf"


def test_bad_verify_result_fails(tmp_path: Path) -> None:
    run = make_run(tmp_path, {"pytorch_model.bin": simple_checkpoint(tmp_path / "a.bin")})
    rebuild(tmp_path, run, FakeSandbox(verify_result={"ok": True, "files": []}))
    assert statuses(run)["rebuild"] is Status.FAILED
    assert "verify result is malformed" in details(run)["rebuild"]


def test_not_run_after_a_failed_scan(tmp_path: Path) -> None:
    run = make_run(tmp_path, {"pytorch_model.bin": simple_checkpoint(tmp_path / "a.bin")})
    run.step("scan").status = Status.FAILED
    rebuild(tmp_path, run)
    assert set(statuses(run).values()) == {Status.FAILED}
    assert details(run)["rebuild"] == "not run: scan step is failed"


def test_setup_failure_fails_every_check(tmp_path: Path) -> None:
    run = make_run(tmp_path, {"pytorch_model.bin": simple_checkpoint(tmp_path / "a.bin")})
    rebuild(tmp_path, run, FakeSandbox(setup_error="docker is not running"))
    assert set(statuses(run).values()) == {Status.FAILED}
    assert details(run)["sandbox"] == "setup: docker is not running"


def test_skipped_in_testing_mode(tmp_path: Path) -> None:
    run = new_run(parse_model_ref("org/model"), Mode.TESTING, skip=["rebuild"])
    rebuild(tmp_path, run)
    assert run.step("rebuild").status is Status.SKIPPED
    assert "check rebuild" not in " ".join(run.promotion_blockers())
    assert "step rebuild is skipped" in run.promotion_blockers()


def test_rebuild_container_writes_and_verify_container_reads_only(tmp_path: Path) -> None:
    sandbox = FakeSandbox()
    run = make_run(tmp_path, {"pytorch_model.bin": simple_checkpoint(tmp_path / "a.bin")})
    rebuild(tmp_path, run, sandbox)
    assert [j["task"] for j in sandbox.jobs] == [
        "selftest",
        "hash-sources",
        "rebuild",
        "verify-rebuilt",
    ]
    # Every container has quarantine read-only; the rebuild may write rebuilt/ alone.
    assert sandbox.read_only_jobs == ["selftest", "hash-sources", "rebuild", "verify-rebuilt"]
    assert sandbox.writable_jobs == {"selftest": "rebuilt", "rebuild": "rebuilt"}
    assert sandbox.jobs[0]["writable"] == "rebuilt"


def test_a_rebuild_that_vouches_for_changed_tensors_fails(tmp_path: Path) -> None:
    """The rebuild writes other weights and reports their hashes as the sources'."""
    run = make_run(tmp_path, {"pytorch_model.bin": simple_checkpoint(tmp_path / "a.bin")})
    other = tmp_path / "other"
    (other / "files").mkdir(parents=True)
    pickled = state_dict(
        [
            ("w", tensor(storage("FloatStorage", "0", 6), 0, (2, 3), (3, 1))),
            ("w_t", tensor(storage("FloatStorage", "0", 6), 0, (3, 2), (1, 3))),
            ("b", tensor(storage("HalfStorage", "1", 4), 1, (2,), (1,))),
        ]
    )
    half = struct.pack("<4e", 1.0, 2.0, 3.0, 4.0)
    # The same checkpoint with one weight changed.
    torch_zip(
        other / "files" / "pytorch_model.bin", pickled, {"0": f32(1, 2, 3, 4, 5, 7), "1": half}
    )

    class Lying(FakeSandbox):
        def run_task(
            self,
            job: dict[str, Any],
            quarantine: Path,
            egress: bool,
            read_only: bool = False,
            writable: str | None = None,
        ) -> TaskOutput:
            if job["task"] != "rebuild":
                return super().run_task(job, quarantine, egress, read_only, writable)
            out = quarantine / "rebuilt"
            result = run_jobs(job["jobs"], lambda j: rebuild_one(other / "files", out, j))
            return TaskOutput({"task": "rebuild", **result})

    rebuild(tmp_path, run, Lying())
    assert statuses(run)["tensors"] is Status.FAILED
    detail = details(run)["tensors"]
    assert "the rebuild reported other tensor hashes than the sources" in detail
    assert "2 tensor(s) changed" in detail  # w and w_t share the changed storage
    assert run.rebuilt == []


def test_sources_that_cannot_be_hashed_fail_before_the_rebuild(tmp_path: Path) -> None:
    run = make_run(tmp_path, {"pytorch_model.bin": simple_checkpoint(tmp_path / "a.bin")})
    sandbox = FakeSandbox(hash_result={"ok": False, "files": []})
    rebuild(tmp_path, run, sandbox)
    assert statuses(run)["rebuild"] is Status.FAILED
    assert "rebuild" not in [j["task"] for j in sandbox.jobs]


# -- metadata -----------------------------------------------------------------------------


def test_unknown_safetensors_metadata_is_dropped_and_warned_about(tmp_path: Path) -> None:
    payload = "x" * 100_000
    source = safetensors(
        tmp_path / "s.safetensors",
        {"w": ("F32", [2], f32(1, 2))},
        metadata={"format": "pt", "config": payload, "note": "hi"},
    )
    run = rebuild(tmp_path, make_run(tmp_path, {"model.safetensors": source}))
    assert statuses(run)["tensors"] is Status.PASSED
    assert statuses(run)["canonical"] is Status.WARNING
    assert "2 unknown metadata key(s) dropped: config, note" in details(run)["canonical"]
    out = (tmp_path / "quarantine/rebuilt/model.safetensors").read_bytes()
    header = json.loads(out[8 : 8 + int.from_bytes(out[:8], "little")])
    assert header["__metadata__"] == {"format": "pt"}


def test_short_metadata_notes_are_dropped_with_a_note(tmp_path: Path) -> None:
    source = safetensors(
        tmp_path / "s.safetensors",
        {"w": ("F32", [2], f32(1, 2))},
        metadata={"format": "pt", "training": "3 epochs\nlr 1e-4", "source": "https://a.invalid"},
    )
    run = rebuild(tmp_path, make_run(tmp_path, {"model.safetensors": source}))
    assert run.step("rebuild").status is Status.PASSED, details(run)
    assert "2 metadata note(s) dropped: training, source" in details(run)["canonical"]
    out = (tmp_path / "quarantine/rebuilt/model.safetensors").read_bytes()
    assert b"epochs" not in out


@pytest.mark.parametrize("value", ["x" * 5000, "a\u200bb", "a\x00b"])
def test_long_or_unreadable_metadata_needs_sign_off(tmp_path: Path, value: str) -> None:
    source = safetensors(
        tmp_path / "s.safetensors", {"w": ("F32", [2], f32(1, 2))}, metadata={"note": value}
    )
    run = rebuild(tmp_path, make_run(tmp_path, {"model.safetensors": source}))
    assert statuses(run)["canonical"] is Status.WARNING
    assert "1 unknown metadata key(s) dropped: note" in details(run)["canonical"]


@pytest.mark.parametrize(("size", "status"), [(10, Status.PASSED), (5000, Status.WARNING)])
def test_training_state_is_left_out_of_the_rebuild(
    tmp_path: Path, size: int, status: Status
) -> None:
    weight = tensor(storage("FloatStorage", "0", 2), 0, (2,), (1,))
    state = state_dict([("w", weight), ("optimizer", text("x" * size)), ("step", num(1000))])
    source = torch_zip(tmp_path / "a.bin", state, {"0": f32(1, 2)})
    run = rebuild(tmp_path, make_run(tmp_path, {"pytorch_model.bin": source}))
    assert statuses(run)["tensors"] is Status.PASSED, details(run)
    assert statuses(run)["canonical"] is status
    assert "training state left out: optimizer, step" in details(run)["canonical"]
    assert "1 tensor(s) in 1 file(s)" in details(run)["tensors"]


def test_odd_format_value_is_dropped(tmp_path: Path) -> None:
    source = safetensors(
        tmp_path / "s.safetensors", {"w": ("F32", [2], f32(1, 2))}, metadata={"format": "evil"}
    )
    run = rebuild(tmp_path, make_run(tmp_path, {"model.safetensors": source}))
    assert "1 unknown metadata key(s) dropped: format" in details(run)["canonical"]


def test_standard_safetensors_metadata_passes(tmp_path: Path) -> None:
    source = safetensors(tmp_path / "s.safetensors", {"w": ("F32", [2], f32(1, 2))})
    run = rebuild(tmp_path, make_run(tmp_path, {"model.safetensors": source}))
    assert run.step("rebuild").status is Status.PASSED, details(run)


def test_unknown_gguf_metadata_is_dropped_and_warned_about(tmp_path: Path) -> None:
    strings = {
        "general.name": "m",
        "llama.rope.scaling.type": "linear",
        "tokenizer.chat_template": "{{ x }}" * 20_000,
        "zz.hidden": "payload" * 1000,
        "general.description": "d" * 70_000,
    }
    source = gguf(tmp_path / "m.gguf", [("a", (2,), 0, f32(1, 2))], strings=strings)
    run = rebuild(tmp_path, make_run(tmp_path, {"m.gguf": source}))
    assert statuses(run)["tensors"] is Status.PASSED
    assert statuses(run)["canonical"] is Status.WARNING
    assert (
        "2 unknown metadata key(s) dropped: zz.hidden, general.description"
        in (details(run)["canonical"])
    )
    out = (tmp_path / "quarantine/rebuilt/m.gguf").read_bytes()
    assert b"payload" not in out
    assert b"llama.rope.scaling.type" in out
    assert b"tokenizer.chat_template" in out


def test_verify_refuses_a_rebuilt_file_with_unknown_metadata(tmp_path: Path) -> None:
    out = tmp_path / "rebuilt"
    safetensors(out / "m.safetensors", {"w": ("F32", [2], f32(1, 2))}, metadata={"x": "y"})
    result = verify_one(out, {"target": "m.safetensors"})
    assert result["ok"] is False
    assert "1 metadata key(s) a rebuild leaves out" in result["problems"]


def test_nan_payloads_are_cleared_and_warned_about(tmp_path: Path) -> None:
    values = (0x7E01).to_bytes(2, "little") + (0x3C00).to_bytes(2, "little")
    source = gguf(tmp_path / "m.gguf", [("h", (2,), 1, values)])
    run = rebuild(tmp_path, make_run(tmp_path, {"m.gguf": source}))
    assert statuses(run)["canonical"] is Status.WARNING
    assert "1 NaN value(s) carried a payload, cleared" in details(run)["canonical"]


def test_leftover_quants_under_a_zero_sub_scale_are_a_note(tmp_path: Path) -> None:
    block = bytearray(b"\x5a" * 210)
    block[192:208] = bytes([0] + [1] * 15)
    block[208:210] = (0x3C00).to_bytes(2, "little")
    source = gguf(tmp_path / "m.gguf", [("q", (256,), 14, bytes(block))])
    run = rebuild(tmp_path, make_run(tmp_path, {"m.gguf": source}))
    assert statuses(run)["canonical"] is Status.PASSED, details(run)
    assert (
        "1 block(s) had leftover quants under a zero sub-scale, cleared"
        in (details(run)["canonical"])
    )


def test_an_onnx_graph_that_changed_in_the_rebuild_fails() -> None:
    from lazaret_ml.runs import Status
    from lazaret_ml.steps.rebuild import _tensors_outcome

    tensors = {"w": ["FLOAT", [4], "a" * 64]}

    def results(source: str | None, rebuilt: str | None, read_back: str | None) -> Any:
        before = {"m.onnx": {"ok": True, "tensors": tensors, "structure": source}}
        reported = {"m.onnx": {"ok": True, "tensors": tensors, "structure": rebuilt}}
        after = {"m.onnx": {"ok": True, "tensors": tensors, "structure": read_back}}
        return _tensors_outcome(before, after, reported)

    assert results("g", "g", "g").status is Status.PASSED
    for case in (("g", "g", "h"), ("g", "h", "h"), ("g", "g", None), (None, None, None)):
        outcome = results(*case)
        assert outcome.status is Status.FAILED, case
        assert "the graph differs from the source's" in outcome.detail
