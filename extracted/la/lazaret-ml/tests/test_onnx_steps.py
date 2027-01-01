"""ONNX through the pipeline: kept when allowed, checked by the scan, rebuilt, promoted."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from fakes import CONFIG, INFO, NOW, FakeHub, FakeSandbox, file
from lazaret_ml.config import Config, Secrets
from lazaret_ml.formats import onnx_file
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import Mode, PinnedFile, RunState, Status, new_run
from lazaret_ml.sandbox.docker import ProgramOutput
from lazaret_ml.steps.promote import promoted_files
from lazaret_ml.steps.rebuild import ONNX_DATA, run_rebuild
from lazaret_ml.steps.resolve import run_resolve
from lazaret_ml.steps.scan import _Activity, _headers, run_scan
from lazaret_ml.steps.weight_diff import run_weight_diff
from test_resolve import GPT2_FILES

onnx = pytest.importorskip("onnx")
np = pytest.importorskip("numpy")
helper = onnx.helper
numpy_helper = onnx.numpy_helper

ONNX_CONFIG: Config = CONFIG.model_copy(
    update={
        "policy": CONFIG.policy.model_copy(
            update={"allowed_formats": [*CONFIG.policy.allowed_formats, "onnx"]}
        )
    }
)
COMMIT = "c" * 40


def resolve(files: list[str], config: Config) -> RunState:
    run = new_run(parse_model_ref("org/model"), Mode.NORMAL)
    info = replace(INFO, files=tuple(file(p) for p in files))
    run_resolve(run, config, Secrets(), FakeHub(info=info), now=NOW)
    return run


def formats(run: RunState) -> tuple[Status, str]:
    check = next(c for c in run.step("resolve").checks if c.name == "formats")
    return check.status, check.detail


def onnx_models(*patterns: str) -> Config:
    policy = ONNX_CONFIG.policy.model_copy(update={"onnx_models": list(patterns)})
    return ONNX_CONFIG.model_copy(update={"policy": policy})


def test_onnx_is_left_out_unless_allowed() -> None:
    run = resolve(GPT2_FILES, CONFIG)
    assert "onnx/decoder_model.onnx" in run.excluded_files
    kept = resolve(GPT2_FILES, onnx_models("decoder_*.onnx"))
    status, detail = formats(kept)
    assert status is Status.PASSED
    assert detail.startswith("3 onnx, 1 safetensors;"), detail
    by_path = {f.path: f for f in kept.files}
    assert by_path["onnx/decoder_model.onnx"].kind == "onnx"
    assert not by_path["onnx/decoder_model.onnx"].left_out
    assert "onnx/decoder_model.onnx" not in kept.excluded_files
    # Other files in the onnx/ folder are still another runtime's copy.
    assert "onnx/tokenizer.json" in kept.excluded_files
    assert "tf_model.h5" in kept.excluded_files


def test_external_data_is_kept_with_its_model() -> None:
    files = ["config.json", "model.onnx", "model.onnx_data", "w.onnx", "w.onnx.data"]
    run = resolve(files, onnx_models("*"))
    status, detail = formats(run)
    assert status is Status.PASSED
    assert detail == "2 onnx"
    kinds = {f.path: f.kind for f in run.files}
    assert kinds["model.onnx_data"] == kinds["w.onnx.data"] == "onnx-data"
    assert run.excluded_files == []


def test_only_the_chosen_onnx_models_are_kept() -> None:
    # A Hub repo with one model in many precisions: by default only model.onnx is kept.
    files = [
        "config.json",
        "onnx/model.onnx",
        "onnx/model.onnx_data",
        "onnx/model_fp16.onnx",
        "onnx/model_fp16.onnx_data",
        "onnx/model_q4.onnx",
    ]
    run = resolve(files, ONNX_CONFIG)
    status, detail = formats(run)
    assert status is Status.PASSED
    assert detail.startswith("1 onnx;"), detail
    by_path = {f.path: f for f in run.files}
    assert by_path["onnx/model.onnx"].kind == "onnx" and not by_path["onnx/model.onnx"].left_out
    assert by_path["onnx/model.onnx_data"].kind == "onnx-data"
    for name in ("onnx/model_fp16.onnx", "onnx/model_fp16.onnx_data", "onnx/model_q4.onnx"):
        assert by_path[name].left_out, name
        assert name in run.excluded_files

    fp16 = resolve(files, onnx_models("model_fp16.onnx"))
    kept = {f.path for f in fp16.files if not f.left_out and f.kind.startswith("onnx")}
    assert kept == {"onnx/model_fp16.onnx", "onnx/model_fp16.onnx_data"}


def test_only_onnx_without_permission_still_fails() -> None:
    run = resolve(["config.json", "model.onnx"], CONFIG)
    assert formats(run)[0] is Status.FAILED


# A small model on disk, in quarantine files/.


def model_proto(external: bool = False) -> Any:
    weight = numpy_helper.from_array(np.arange(512, dtype=np.float32), "w")
    bias = numpy_helper.from_array(np.ones(1, dtype=np.float32), "b")
    nodes = [
        helper.make_node("Constant", [], ["b2"], value=bias),
        helper.make_node("Add", ["x", "w"], ["h"], doc_string="adds the weights"),
        helper.make_node("Mul", ["h", "b2"], ["y"]),
    ]
    graph = helper.make_graph(
        nodes,
        "g",
        [helper.make_tensor_value_info("x", onnx.TensorProto.FLOAT, [512])],
        [helper.make_tensor_value_info("y", onnx.TensorProto.FLOAT, [512])],
        [weight],
        doc_string="a graph",
    )
    return helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])


def place(
    tmp_path: Path,
    external: bool = False,
    hidden: int = 0,
    proto: Any = None,
) -> tuple[RunState, Path]:
    quarantine = tmp_path / "quarantine"
    files = quarantine / "files" / "onnx"
    files.mkdir(parents=True)
    proto = proto or model_proto()
    if external:
        onnx.save_model(
            proto,
            str(files / "model.onnx"),
            save_as_external_data=True,
            location="model.onnx_data",
            size_threshold=1024,
        )
        if hidden:
            with (files / "model.onnx_data").open("ab") as handle:
                handle.write(b"\x7f" * hidden)
    else:
        onnx.save_model(proto, str(files / "model.onnx"))
    run = new_run(parse_model_ref("org/model"), Mode.NORMAL)
    run.source.commit = COMMIT
    for step in ("download", "scan"):
        run.step(step).status = Status.PASSED
    for path in sorted(p for p in files.iterdir()):
        kind = "onnx" if path.suffix == ".onnx" else "onnx-data"
        rel = f"onnx/{path.name}"
        run.files.append(
            PinnedFile(
                path=rel, size=path.stat().st_size, blob_id="0" * 40, kind=kind, downloaded=True
            )
        )
    return run, quarantine


def scan_check(run: RunState, quarantine: Path) -> tuple[Status, str, dict[str, set[str]]]:
    covered: dict[str, set[str]] = {f.path: set() for f in run.files}
    outcome = _headers(run.files, FakeSandbox(), quarantine, _Activity(), covered, set())
    return outcome.status, outcome.detail, covered


def test_scan_checks_models_and_their_data(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path, external=True)
    status, detail, covered = scan_check(run, quarantine)
    assert status is Status.PASSED, detail
    assert detail == "1 ONNX model(s), 2 tensors, valid"
    assert covered == {"onnx/model.onnx": {"headers"}, "onnx/model.onnx_data": {"headers"}}


def test_scan_warns_on_hidden_bytes_and_stray_data(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path, external=True, hidden=64)
    stray = quarantine / "files" / "onnx" / "stray.onnx_data"
    stray.write_bytes(b"\0" * 8)
    run.files.append(
        PinnedFile(
            path="onnx/stray.onnx_data", size=8, blob_id="0" * 40, kind="onnx-data", downloaded=True
        )
    )
    status, detail, covered = scan_check(run, quarantine)
    assert status is Status.WARNING
    assert "64 byte(s) no tensor uses" in detail
    assert "onnx/stray.onnx_data: external data no model reads" in detail
    assert covered["onnx/stray.onnx_data"] == {"headers"}


def test_scan_fails_a_custom_op(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path)
    path = quarantine / "files" / "onnx" / "model.onnx"
    proto = onnx.load(str(path))
    proto.graph.node[1].domain = "evil.ops"
    proto.opset_import.add(domain="evil.ops", version=1)
    path.write_bytes(proto.SerializeToString())
    run.files[0].size = path.stat().st_size
    status, detail, _ = scan_check(run, quarantine)
    assert status is Status.FAILED
    assert "custom op domain 'evil.ops'" in detail


def rebuilt(run: RunState) -> dict[str, Status]:
    return {c.name: c.status for c in run.step("rebuild").checks}


def details(run: RunState) -> dict[str, str]:
    return {c.name: c.detail for c in run.step("rebuild").checks}


def test_rebuild_inline_model(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path)
    run_rebuild(run, FakeSandbox(), quarantine)
    assert set(rebuilt(run).values()) == {Status.PASSED}, details(run)
    assert "1 ONNX" in details(run)["rebuild"]
    assert "2 doc string(s) dropped" in details(run)["canonical"]
    [record] = run.rebuilt
    assert (record.path, record.format, record.tensors) == ("onnx/model.onnx", "onnx", 2)
    out = onnx.load(str(quarantine / "rebuilt" / "onnx" / "model.onnx"))
    assert out.graph.doc_string == "" and out.graph.node[0].doc_string == ""
    onnx.checker.check_model(out)


def test_rebuild_repacks_external_data_and_clears_hidden_bytes(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path, external=True, hidden=64)
    run_rebuild(run, FakeSandbox(), quarantine)
    statuses = rebuilt(run)
    assert statuses["tensors"] is Status.PASSED, details(run)
    assert statuses["canonical"] is Status.WARNING
    assert "64 external data byte(s) no tensor used, cleared" in details(run)["canonical"]
    assert [(r.path, r.format) for r in run.rebuilt] == [
        ("onnx/model.onnx", "onnx"),
        ("onnx/model.onnx_data", "onnx-data"),
    ]
    data = quarantine / "rebuilt" / "onnx" / "model.onnx_data"
    assert data.stat().st_size == 512 * 4
    assert run.dropped == {"onnx/model.onnx_data": ONNX_DATA}
    # The promoted set is the rebuilt pair, never the originals.
    assert promoted_files(run) == [
        ("onnx/model.onnx", "rebuilt/onnx/model.onnx"),
        ("onnx/model.onnx_data", "rebuilt/onnx/model.onnx_data"),
    ]
    loaded = onnx.load(str(quarantine / "rebuilt" / "onnx" / "model.onnx"))
    weights = numpy_helper.to_array(loaded.graph.initializer[0], str(data.parent))
    assert (weights == np.arange(512, dtype=np.float32)).all()


def test_rebuilt_model_runs_in_onnxruntime(tmp_path: Path) -> None:
    ort = pytest.importorskip("onnxruntime")
    run, quarantine = place(tmp_path, external=True)
    run_rebuild(run, FakeSandbox(), quarantine)
    path = quarantine / "rebuilt" / "onnx" / "model.onnx"
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    [out] = session.run(None, {"x": np.zeros(512, dtype=np.float32)})
    assert out[:4].tolist() == [0.0, 1.0, 2.0, 3.0]


def test_unread_data_file_is_dropped_not_promoted(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path)
    stray = quarantine / "files" / "onnx" / "stray.onnx_data"
    stray.write_bytes(b"\0" * 8)
    run.files.append(
        PinnedFile(
            path="onnx/stray.onnx_data", size=8, blob_id="0" * 40, kind="onnx-data", downloaded=True
        )
    )
    run_rebuild(run, FakeSandbox(), quarantine)
    assert rebuilt(run)["rebuild"] is Status.PASSED, details(run)
    assert "onnx/stray.onnx_data" in run.dropped
    assert [p for p, _ in promoted_files(run)] == ["onnx/model.onnx"]


def test_tampered_rebuild_fails(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path, external=True)

    def tamper(q: Path) -> None:
        data = q / "rebuilt" / "onnx" / "model.onnx_data"
        raw = bytearray(data.read_bytes())
        raw[0] ^= 1
        data.write_bytes(bytes(raw))

    run_rebuild(run, FakeSandbox(after_rebuild=tamper), quarantine)
    assert rebuilt(run)["tensors"] is Status.FAILED
    assert "1 tensor(s) changed" in details(run)["tensors"]
    assert run.rebuilt == []


def test_extra_file_in_rebuilt_folder_fails(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path)

    def plant(q: Path) -> None:
        (q / "rebuilt" / "onnx" / "model.onnx_data").write_bytes(b"x")

    run_rebuild(run, FakeSandbox(after_rebuild=plant), quarantine)
    assert rebuilt(run)["rebuild"] is Status.FAILED
    assert "rebuilt/ holds files nobody planned: onnx/model.onnx_data" in details(run)["rebuild"]


def test_weight_diff_warns_about_onnx(tmp_path: Path) -> None:
    run, quarantine = place(tmp_path)
    config = ONNX_CONFIG.model_copy(
        update={"weight_diff": ONNX_CONFIG.weight_diff.model_copy(update={"warnings": True})}
    )
    run_weight_diff(run, config, Secrets(), FakeHub(), FakeSandbox(), quarantine)
    checks = {c.name: c for c in run.step("weight-diff").checks}
    assert checks["onnx"].status is Status.WARNING
    assert "not compared with the base" in checks["onnx"].detail


def test_validate_rejects_paths_outside_the_folder(tmp_path: Path) -> None:
    with pytest.raises(onnx_file.OnnxError, match="leaves its folder"):
        onnx_file.validate(tmp_path, ["../x.onnx"])


def one_node(op: str, dtype: int = onnx.TensorProto.FLOAT) -> Any:
    graph = helper.make_graph(
        [helper.make_node(op, ["x"], ["y"])],
        "g",
        [helper.make_tensor_value_info("x", dtype, [2])],
        [helper.make_tensor_value_info("y", dtype, [2])],
    )
    return helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])


def test_rebuilt_models_are_load_tested(tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    run, quarantine = place(tmp_path, external=True)
    sandbox = FakeSandbox()
    run_rebuild(run, sandbox, quarantine)
    assert rebuilt(run)["load"] is Status.PASSED, details(run)
    assert details(run)["load"].startswith("1 model(s) loaded and ran once in onnxruntime ")
    # The rebuilt model is run beside the original, and computes the same outputs.
    assert details(run)["load"].endswith("; outputs equal to the original's for 1")
    [job] = [j for j in sandbox.jobs if j["task"] == "onnx-load"]
    assert job["files"] == ["onnx/model.onnx"]
    assert job["sources"] == {"onnx/model.onnx": "onnx/model.onnx"}
    assert "onnx-load" in sandbox.read_only_jobs
    assert "load (" in details(run)["activity"]


def test_model_onnxruntime_cannot_load_fails(tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    # Relu exists, so the parser passes it, but not for strings: onnxruntime refuses it.
    run, quarantine = place(tmp_path, proto=one_node("Relu", onnx.TensorProto.STRING))
    run_rebuild(run, FakeSandbox(), quarantine)
    assert rebuilt(run)["load"] is Status.FAILED, details(run)
    assert "1 model(s) did not load in onnxruntime" in details(run)["load"]
    assert "Type Error" in details(run)["load"]
    assert run.step("rebuild").status is Status.FAILED


def test_model_that_cannot_be_run_is_a_warning(tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    run, quarantine = place(tmp_path, proto=one_node("Identity", onnx.TensorProto.STRING))
    run_rebuild(run, FakeSandbox(), quarantine)
    assert rebuilt(run)["load"] is Status.WARNING, details(run)
    assert "type tensor(string), not made up" in details(run)["load"]
    assert "not run, as their inputs cannot be made up" in details(run)["load"]
    assert details(run)["load"].endswith("needs sign-off")
    load = next(c for c in run.step("rebuild").checks if c.name == "load")
    assert load.routine is True  # the test could not apply, nothing suspicious found


def _result(**item: Any) -> dict[str, Any]:
    base = {"path": "onnx/model.onnx", "loaded": True, "ran": True, "error": "", "run_error": ""}
    return {"task": "onnx-load", "version": "1", "ok": True, "files": [{**base, **item}]}


def test_a_rebuilt_model_that_computes_something_else_fails() -> None:
    from lazaret_ml.steps.rebuild import _load_outcome

    result = _result(matches=False, difference="output 0: values differ, by up to 0.5")
    outcome = _load_outcome(result, None, ["onnx/model.onnx"])
    assert outcome.status is Status.FAILED
    assert outcome.detail == (
        "the rebuilt model computes something else than the original: "
        "onnx/model.onnx: output 0: values differ, by up to 0.5"
    )


def test_a_failed_run_is_a_finding_not_routine() -> None:
    from lazaret_ml.steps.rebuild import _load_outcome

    outcome = _load_outcome(
        _result(ran=False, run_error="RuntimeError: boom"), None, ["onnx/model.onnx"]
    )
    assert outcome.status is Status.WARNING and outcome.routine is False
    assert (
        "a run with inputs of zeros failed: onnx/model.onnx: RuntimeError: boom" in outcome.detail
    )


def test_compare_outputs() -> None:
    from lazaret_ml.worker.onnxload import compare_outputs

    a = np.array([1.0, np.nan], dtype="float32")
    assert compare_outputs([a], [a.copy()]) == (True, "")
    assert compare_outputs([a], [a, a])[0] is False
    assert compare_outputs([a], [a.astype("float64")]) == (
        False,
        "output 0: float32[2] vs float64[2]",
    )
    b = np.array([1.5, np.nan], dtype="float32")
    assert compare_outputs([a], [b]) == (False, "output 0: values differ, by up to 0.5")
    assert compare_outputs([np.array([1])], [np.array([2])]) == (False, "output 0: values differ")


def test_the_original_is_run_on_the_same_inputs(tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    from lazaret_ml.worker.onnxload import load

    for folder, value in (("rebuilt", 1.0), ("files", 2.0)):
        constant = helper.make_node("Constant", [], ["c"], value_float=value)
        add = helper.make_node("Add", ["x", "c"], ["y"])
        graph = helper.make_graph(
            [constant, add],
            "g",
            [helper.make_tensor_value_info("x", onnx.TensorProto.FLOAT, [2])],
            [helper.make_tensor_value_info("y", onnx.TensorProto.FLOAT, [2])],
        )
        model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
        (tmp_path / folder).mkdir()
        onnx.save(model, str(tmp_path / folder / "m.onnx"))
    found = load(tmp_path / "rebuilt", ["m.onnx"], tmp_path / "files", {"m.onnx": "m.onnx"})
    [item] = found["files"]
    assert item["ran"] is True and item["matches"] is False
    assert item["difference"] == "output 0: values differ, by up to 1"
    same = load(tmp_path / "rebuilt", ["m.onnx"], tmp_path / "rebuilt", {"m.onnx": "m.onnx"})
    assert same["files"][0]["matches"] is True


@pytest.mark.parametrize(
    ("result", "error"),
    [
        (None, "load test did not finish: crashed"),
        ({"task": "onnx-load", "ok": False, "error": "no module"}, "load test did not finish"),
        ({"task": "onnx-load", "ok": True, "files": []}, "load test result is malformed"),
    ],
)
def test_broken_load_result_fails(tmp_path: Path, result: Any, error: str) -> None:
    from lazaret_ml.steps.rebuild import _load_outcome

    outcome = _load_outcome(result, "crashed" if result is None else None, ["onnx/model.onnx"])
    assert outcome.status is Status.FAILED
    assert outcome.detail.startswith(error)


def test_no_onnx_means_nothing_to_load(tmp_path: Path) -> None:
    from lazaret_ml.steps.rebuild import Plan, _load

    assert _load(Plan(), FakeSandbox(), tmp_path, _Activity()).detail == "no ONNX models"


@pytest.mark.parametrize(
    ("value", "name", "size"),
    [
        (3, "", 3),
        (None, "input_ids", 1),
        ("batch", "x", 1),
        ("past_sequence_length", "x", 0),
        (None, "past_key_values.0.key", 0),
        (-1, "x", 1),
    ],
)
def test_symbolic_dimensions(value: object, name: str, size: int) -> None:
    from lazaret_ml.worker.onnxload import dimension

    assert dimension(value, name) == size


def test_attention_mask_is_ones() -> None:
    from types import SimpleNamespace

    from lazaret_ml.worker.onnxload import synthetic_inputs

    inputs = [
        SimpleNamespace(name="input_ids", type="tensor(int64)", shape=["batch", "seq"]),
        SimpleNamespace(name="attention_mask", type="tensor(int64)", shape=["batch", "total"]),
    ]
    feeds, reason = synthetic_inputs(inputs)
    assert feeds is not None and reason == ""
    assert feeds["input_ids"].tolist() == [[0]]
    assert feeds["attention_mask"].tolist() == [[1]]


def test_headers_keeps_every_warning_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from lazaret_ml.steps import scan as scan_module
    from lazaret_ml.steps.download import _Outcome, listed

    lines = [f"onnx/m{n}.onnx: uses contrib ops" for n in range(8)]
    warned = _Outcome(Status.WARNING, listed(lines), items=lines)
    monkeypatch.setattr(scan_module, "_safetensors", lambda *a: None)
    monkeypatch.setattr(scan_module, "_onnx", lambda *a: warned)
    outcome = _headers([], FakeSandbox(), tmp_path, _Activity(), {}, set())
    assert outcome.status is Status.WARNING
    assert outcome.check("headers").items == lines


# ModelAudit's own words for the two gaps it has on real ONNX models (SmolLM2's ONNX copies):
# a model over its 512 MiB whole-file read limit, and one the onnx checker refuses.
SIZE_CHECKS = [
    {
        "name": "Raw Detector Analysis Coverage",
        "status": "failed",
        "details": {
            "findings": [
                {"coverage_gap": "raw_detector_budget_exceeded", "detector": "raw_file_read"},
                {
                    "coverage_gap": "structured_text_unavailable",
                    "detector": "network_communication",
                },
            ]
        },
    },
    {
        "name": "ONNX Schema Validation",
        "status": "failed",
        "details": {"reason": "file_backed_structure_not_full_model_proto"},
    },
]
SCHEMA_CHECKS = [
    {
        "name": "ONNX Schema Validation",
        "status": "failed",
        "details": {"exception": "<redacted>", "exception_type": "ValidationError"},
    }
]


def audit(checks: list[dict[str, Any]], reasons: list[str]) -> ProgramOutput:
    where = "/quarantine/files/onnx/model.onnx"
    report = {
        "assets": [{"path": where, "type": "onnx"}],
        "issues": [],
        "checks": [{**c, "location": where} for c in checks],
        "has_errors": False,
        "incomplete_coverage": True,
        "file_metadata": {
            where: {
                "analysis_incomplete": True,
                "scan_outcome": "inconclusive",
                "scan_outcome_reasons": reasons,
            }
        },
    }
    return ProgramOutput(0, json.dumps(report), "")


def runtime_op_model() -> Any:
    """A model as onnxruntime's exporters write it: SimplifiedLayerNormalization in the
    standard domain, which only onnxruntime defines."""
    scale = numpy_helper.from_array(np.ones(4, dtype=np.float32), "scale")
    graph = helper.make_graph(
        [helper.make_node("SimplifiedLayerNormalization", ["x", "scale"], ["y"])],
        "g",
        [helper.make_tensor_value_info("x", onnx.TensorProto.FLOAT, [1, 4])],
        [helper.make_tensor_value_info("y", onnx.TensorProto.FLOAT, [1, 4])],
        [scale],
    )
    return helper.make_model(graph, opset_imports=[helper.make_opsetid("", 14)])


def scan_onnx(
    tmp_path: Path, output: ProgramOutput, proto: Any = None, external: bool = False
) -> RunState:
    run, quarantine = place(tmp_path, proto=proto, external=external)
    run.step("scan").status = Status.PENDING
    run_scan(run, ONNX_CONFIG, FakeSandbox(programs={"modelaudit": output}), quarantine)
    return run


def scanned(run: RunState) -> dict[str, tuple[Status, str]]:
    return {c.name: (c.status, c.detail) for c in run.step("scan").checks}


def test_modelaudit_size_gap_on_a_kept_model_is_a_warning(tmp_path: Path) -> None:
    reasons = ["onnx_raw_detection_analysis_incomplete", "onnx_schema_validation_failed"]
    run = scan_onnx(tmp_path, audit(SIZE_CHECKS, reasons))
    checks = scanned(run)
    assert checks["modelaudit"][0] is Status.WARNING, checks
    assert "over its whole-file read limit" in checks["modelaudit"][1]
    assert checks["coverage"][0] is Status.PASSED, checks
    assert run.step("scan").status is Status.WARNING


def test_modelaudit_schema_gap_explained_by_runtime_ops_is_a_warning(tmp_path: Path) -> None:
    run = scan_onnx(
        tmp_path, audit(SCHEMA_CHECKS, ["onnx_schema_validation_failed"]), runtime_op_model()
    )
    checks = scanned(run)
    assert checks["headers"][0] is Status.WARNING
    assert "SimplifiedLayerNormalization" in checks["headers"][1]
    assert checks["modelaudit"][0] is Status.WARNING, checks
    assert "the onnx checker refuses ops only onnxruntime defines" in checks["modelaudit"][1]
    assert checks["coverage"][0] is Status.PASSED, checks


def test_modelaudit_schema_gap_without_runtime_ops_fails(tmp_path: Path) -> None:
    # Lazaret's parser found nothing the checker should refuse: the gap is unexplained.
    run = scan_onnx(tmp_path, audit(SCHEMA_CHECKS, ["onnx_schema_validation_failed"]))
    checks = scanned(run)
    assert checks["modelaudit"][0] is Status.FAILED
    assert "onnx/model.onnx: scan incomplete" in checks["modelaudit"][1]
    assert checks["coverage"][0] is Status.FAILED


# What the pinned ModelAudit reports for every model with external data.
EXTERNAL_CHECKS = [
    {
        "name": "ONNX Schema Validation",
        "status": "failed",
        "details": {
            "schema_validation_reason": "onnx_schema_validation_failed",
            "checker_available": True,
            "external_data_present": True,
        },
    }
]


def test_modelaudit_external_data_gap_is_a_note(tmp_path: Path) -> None:
    output = audit(EXTERNAL_CHECKS, ["onnx_schema_validation_failed"])
    checks = scanned(scan_onnx(tmp_path, output, external=True))
    assert checks["modelaudit"][0] is Status.PASSED, checks
    assert "nothing found; 1 note(s)" in checks["modelaudit"][1]
    assert checks["coverage"][0] is Status.PASSED, checks


def test_modelaudit_size_gap_with_external_data_is_still_a_warning(tmp_path: Path) -> None:
    reasons = ["onnx_raw_detection_analysis_incomplete", "onnx_schema_validation_failed"]
    output = audit([SIZE_CHECKS[0], *EXTERNAL_CHECKS], reasons)
    checks = scanned(scan_onnx(tmp_path, output, external=True))
    assert checks["modelaudit"][0] is Status.WARNING, checks


def test_modelaudit_external_data_gap_needs_external_data(tmp_path: Path) -> None:
    output = audit(EXTERNAL_CHECKS, ["onnx_schema_validation_failed"])
    checks = scanned(scan_onnx(tmp_path, output))
    assert checks["modelaudit"][0] is Status.FAILED
    assert checks["coverage"][0] is Status.FAILED


@pytest.mark.parametrize(
    ("checks", "reasons"),
    [
        # Another raw detector gap than the size one.
        (
            [
                {
                    "name": "Raw Detector Analysis Coverage",
                    "status": "failed",
                    "details": {"findings": [{"coverage_gap": "timeout"}]},
                }
            ],
            ["onnx_raw_detection_analysis_incomplete"],
        ),
        # A reason ModelAudit gives without a check that explains it.
        ([], ["onnx_schema_validation_failed"]),
        # Any other reason.
        (SIZE_CHECKS, ["onnx_raw_detection_analysis_incomplete", "onnx_structure_incomplete"]),
        # A schema failure that is not the checker refusing an op.
        (
            [
                {
                    "name": "ONNX Schema Validation",
                    "status": "failed",
                    "details": {"exception_type": "MemoryError"},
                }
            ],
            ["onnx_schema_validation_failed"],
        ),
    ],
)
def test_other_modelaudit_gaps_still_fail(
    tmp_path: Path, checks: list[dict[str, Any]], reasons: list[str]
) -> None:
    run = scan_onnx(tmp_path, audit(checks, reasons), runtime_op_model())
    assert scanned(run)["modelaudit"][0] is Status.FAILED
    assert scanned(run)["coverage"][0] is Status.FAILED


def test_a_long_folder_name_does_not_hide_why_onnxruntime_refused(tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    # Long enough that the full path used up the old 300-character limit on its own.
    deep = tmp_path / ("x" * 60) / ("y" * 60) / ("z" * 40)
    deep.mkdir(parents=True)
    run, quarantine = place(deep, proto=one_node("Relu", onnx.TensorProto.STRING))
    run_rebuild(run, FakeSandbox(), quarantine)
    load = details(run)["load"]
    assert rebuilt(run)["load"] is Status.FAILED, load
    assert "Type Error" in load
    assert "x" * 60 not in load  # the folder is not in the report


def test_onnxruntime_errors_stay_bounded_and_keep_their_reason() -> None:
    from lazaret_ml.worker.onnxload import MAX_ERROR, described, error_code

    where = Path("/very") / ("long" * 100) / "model.onnx"
    exc = RuntimeError(
        f"[ONNXRuntimeError] : 10 : INVALID_GRAPH : Load model from {where} failed:"
        + " padding" * 80
        + " Type Error: Type 'tensor(string)' of input parameter (x) of operator (Relu)"
    )
    text = described(exc, {where: "onnx/model.onnx"})
    assert len(text) <= MAX_ERROR
    assert text.startswith("RuntimeError: [ONNXRuntimeError] : 10 : INVALID_GRAPH")
    assert "of operator (Relu)" in text
    assert error_code(exc) == "INVALID_GRAPH"
    assert error_code(ValueError("x")) == "ValueError"
    # A path with nothing to shorten is still bounded.
    assert len(described(RuntimeError("a" * 5000), {})) <= MAX_ERROR
