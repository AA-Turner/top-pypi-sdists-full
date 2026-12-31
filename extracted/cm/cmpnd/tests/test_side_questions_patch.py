"""Local SideQuestions compiles record an optimization run matching hosted SideQuestions.

Unit tests for evidence helpers run on every DSPy version without requiring the
optional ``dspy-side-questions`` package. End-to-end compile tests run whenever
``dspy-side-questions`` is importable.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import dspy
import pytest

import cmpnd
from cmpnd import _side_questions_evidence, _side_questions_patch, configuration, context
from cmpnd_ingest.bodies import completed_trace_body, trace_start_body

RUN_ID = "op_SIDEQ0000001"


class Recorder:
    """In-memory exporter capturing run starts, streamed iterations, completions, and traces."""

    def __init__(self) -> None:
        self.run_starts: list[dict[str, Any]] = []
        self.run_completes: list[dict[str, Any]] = []
        self.trace_starts: list[dict[str, Any]] = []
        self.traces: list[dict[str, Any]] = []
        self.program_names: list[str | None] = []

    def start(self) -> None:
        pass

    def shutdown(self) -> None:
        pass

    def flush(self, timeout: float = 5.0) -> bool:
        return True

    def export_trace_start(self, trace: Any) -> None:
        self.trace_starts.append(trace_start_body(trace))

    def export_trace(self, trace: Any) -> None:
        name = trace.export_context.program_name
        self.program_names.append(name.name if name is not None else None)
        self.traces.append(completed_trace_body(trace))

    def export_trace_finalize(self, trace: Any) -> None:
        self.traces.append(completed_trace_body(trace))

    def export_span(self, span: Any) -> None:
        pass

    def export_optimization_start(self, trk: Any) -> str:
        self.run_starts.append(trk.to_api_dict())
        return RUN_ID

    def export_optimization_progress(self, trk: Any) -> None:
        pass

    def export_optimization_complete(self, trk: Any) -> None:
        self.run_completes.append(trk.to_api_dict())

    def export_optimization_run(self, trk: Any) -> None:
        self.run_completes.append(trk.to_api_dict())


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch):
    rec = Recorder()
    configuration.configure(api_key="test", endpoint="http://localhost:9999")
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: rec)
    monkeypatch.setattr("cmpnd.exporter.ensure_exporter_started", lambda: rec)
    monkeypatch.setattr("cmpnd.exporter_http.BatchExporter", lambda config, transport=None: rec)
    monkeypatch.setattr("cmpnd.dataset_sync.check_dataset_exists", lambda _hash: True)
    saved_callbacks = list(dspy.settings.callbacks or [])
    try:
        yield rec
    finally:
        cmpnd.de_instrument()
        context.clear_context()
        configuration._config = None
        dspy.settings.configure(callbacks=saved_callbacks)
        from cmpnd import _exporter_pool

        _exporter_pool._reset_for_tests()


class TestEvidenceHelpersWithoutOptionalPackage:
    def test_sample_changed_per_output_caps_overlapping_outputs(self) -> None:
        all_examples = []
        for i in range(40):
            e0 = 1 if i < 20 else 0
            e1 = 1 if i >= 20 else 0
            all_examples.append(
                {
                    "inputs": [{"name": "text", "text": f"item {i}"}],
                    "yes": True,
                    "effect": 1,
                    "outputs": [
                        {"before": 0.0, "after": 1.0, "correct": "True", "effect": e0},
                        {"before": 0.0, "after": 1.0, "correct": "True", "effect": e1},
                    ],
                }
            )
        sampled = _side_questions_evidence._sample_changed_per_output(all_examples, 2)
        c0 = sum(1 for ex in sampled if ex["outputs"][0] is not None)
        c1 = sum(1 for ex in sampled if ex["outputs"][1] is not None)
        assert c0 == 20
        assert c1 == 20

    def test_decisions_patch_normalizes_1d_coef_and_choice_weights(self) -> None:
        @dataclass
        class FakeQuestion:
            name: str
            instructions: str
            kind: str = "noul"
            criteria: Any = None

            @property
            def labels(self) -> list[str]:
                return list(self.criteria) if self.kind == "choice" else []

            @property
            def size(self) -> int:
                return 1 if self.kind == "noul" else len(self.criteria or [])

            def to_side_json(self) -> dict[str, str]:
                return {"name": self.name, "instructions": self.instructions, "true": "", "false": ""}

        @dataclass
        class FakeCombiner:
            kind: str
            coef: list[Any]
            intercept: list[float]
            knots: list[Any]

        class FakeRun:
            path = "self"
            names = ["urgent", "team"]
            originals = {
                "urgent": FakeQuestion("urgent", "Is it urgent?", "noul"),
                "team": FakeQuestion("team", "Which team?", "choice", {"billing": "B", "tech": "T"}),
            }

        event = {
            "run": FakeRun(),
            "kept": [FakeQuestion("crash", "Does it crash?")],
            "chosen": {"urgent": "side_questions", "team": "reanchor_only"},
            "combiners": {"urgent": FakeCombiner("noul", [1.0, 3.0], [-0.5], []), "team": None},
            "configs": {"urgent": {}, "team": {"weights": {"tech": 2.5, "billing": 0.5}}},
        }
        patch = json.loads(_side_questions_evidence.decisions_patch(event))
        # Noul 1D coef becomes 2D for serve's optdisplay.weighQuestions.
        assert patch["side"]["combiners"]["urgent"]["coef"] == [[1.0, 3.0]]
        assert patch["side"]["combiners"]["urgent"]["intercept"] == [-0.5]
        assert patch["side"]["questions"][0]["name"] == "crash"
        # Choice weights serialize in declared label order [billing, tech].
        assert patch["changes"] == [
            {"predictor": "self", "field": "team", "parameter": "weights", "values": [0.5, 2.5]}
        ]

    def test_patch_is_noop_when_package_is_absent(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(_side_questions_patch, "side_questions_class", lambda: None)
        _side_questions_patch._side_questions_patched = False
        _side_questions_patch.patch_side_questions()
        assert not _side_questions_patch._side_questions_patched
        _side_questions_patch.unpatch_side_questions()

    def test_on_split_updates_tracker_datasets_and_hashes_for_search_and_check_splits(self) -> None:
        from cmpnd.optimizers import tracker

        orig_train = [dspy.Example(ticket=f"t{i}", urgent=True).with_inputs("ticket") for i in range(4)]
        orig_val = [dspy.Example(ticket=f"v{i}", urgent=False).with_inputs("ticket") for i in range(6)]
        search_split = orig_val[:3]
        check_split = orig_val[3:]
        other_check = [dspy.Example(ticket=f"c{i}", urgent=True).with_inputs("ticket") for i in range(3)]

        trk = tracker.OptimizationTracker(optimizer_type="side_questions", program_name="triage")
        tracker.enrich_from_program(trk, student=dspy.Predict("ticket -> urgent"), trainset=orig_train, valset=orig_val)
        cb = _side_questions_patch._CmpndSideQuestionsCallback(trk)
        cb.on_split({"trainset": orig_train, "searchset": search_split, "checkset": check_split})

        assert trk.valset_size == len(search_split)
        assert trk._valset == search_split
        assert trk.valset_individual_hash == tracker.OptimizationTracker.compute_valset_hash(search_split)
        payload = trk.to_api_dict()
        assert len(payload["val_example_hashes"]) == len(search_split)
        assert payload["config"]["checkset_size"] == len(check_split)

        # Two runs with identical train/search splits but different checksets carry distinct checkset/dataset hashes.
        trk2 = tracker.OptimizationTracker(optimizer_type="side_questions", program_name="triage")
        tracker.enrich_from_program(
            trk2, student=dspy.Predict("ticket -> urgent"), trainset=orig_train, valset=orig_val
        )
        cb2 = _side_questions_patch._CmpndSideQuestionsCallback(trk2)
        cb2.on_split({"trainset": orig_train, "searchset": search_split, "checkset": other_check})
        assert trk.dataset_hash != trk2.dataset_hash
        assert trk.config["checkset_hash"] != trk2.config["checkset_hash"]

    def test_startup_failure_leaves_optimizer_callbacks_untouched(
        self, recorder: Recorder, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        class FakeSideQuestions:
            def __init__(self) -> None:
                self.gepa_kwargs: dict[str, Any] = {"callbacks": ["existing_gepa_cb"]}
                self.observers: list[Any] = ["existing_observer"]
                self.metric = None
                self.reflection_lm = None

            def compile(
                self, student: Any, *, trainset: Any, teacher: Any = None, valset: Any = None, checkset: Any = None
            ):
                raise AssertionError("compile should not run when start fails")

        def fail_start(trk: Any) -> str:
            raise RuntimeError("server unreachable")

        monkeypatch.setattr(recorder, "export_optimization_start", fail_start)
        monkeypatch.setattr(_side_questions_patch, "side_questions_class", lambda: FakeSideQuestions)

        opt = FakeSideQuestions()
        student = dspy.Predict("ticket -> urgent")
        trainset = [dspy.Example(ticket="a", urgent=True).with_inputs("ticket")]

        with pytest.raises(RuntimeError, match="server unreachable"):
            _side_questions_patch._run_tracked_compile(
                opt,
                student,
                trainset=trainset,
                valset=None,
                run_original=lambda: opt.compile(student, trainset=trainset),
            )

        assert opt.gepa_kwargs == {"callbacks": ["existing_gepa_cb"]}
        assert opt.observers == ["existing_observer"]

    def test_patched_compile_lifecycle_without_optional_package(
        self, recorder: Recorder, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Exercises patch, on_split, phase, cleanup, and de_instrument in CI without dspy-side-questions."""

        class FakeSideQuestions:
            def __init__(self) -> None:
                self.gepa_kwargs: dict[str, Any] = {}
                self.observers: list[Any] = []
                self.metric = None
                self.reflection_lm = None
                self.seen_phases: list[str | None] = []

            def compile(
                self,
                student: Any,
                *,
                trainset: Any,
                teacher: Any = None,
                valset: Any = None,
                checkset: Any = None,
            ) -> Any:
                searchset = list(valset or trainset)[:1]
                check = list(checkset or searchset)
                for obs in self.observers:
                    obs.on_split({"trainset": list(trainset), "searchset": searchset, "checkset": check})
                    with obs.phase("metric"):
                        self.seen_phases.append(context.get_current_optimization_phase())
                    with obs.phase("reflection"):
                        self.seen_phases.append(context.get_current_optimization_phase())
                    with obs.phase("capture"):
                        assert not any(
                            isinstance(cb, cmpnd.CmpndCallback) for cb in (dspy.settings.get("callbacks", []) or [])
                        )
                return student

        monkeypatch.setattr(_side_questions_patch, "side_questions_class", lambda: FakeSideQuestions)
        _side_questions_patch._side_questions_patched = False

        cmpnd.auto_instrument()
        try:
            opt = FakeSideQuestions()
            student = dspy.Predict("ticket -> urgent")
            trainset = [dspy.Example(ticket="t1", urgent=True).with_inputs("ticket")]
            valset = [
                dspy.Example(ticket="v1", urgent=True).with_inputs("ticket"),
                dspy.Example(ticket="v2", urgent=False).with_inputs("ticket"),
            ]
            compiled = opt.compile(student, trainset=trainset, valset=valset)
            assert compiled is student
            assert opt.seen_phases == ["metric", "reflection"]
            assert opt.observers == []
            assert opt.gepa_kwargs == {}
            assert len(recorder.run_starts) == 1
            assert len(recorder.run_completes) == 1
            run = recorder.run_completes[0]
            assert run["optimizer_type"] == "side_questions"
            assert run["status"] == "completed"
            assert run["valset_size"] == 1
            assert len(run["val_example_hashes"]) == 1
        finally:
            _side_questions_patch.unpatch_side_questions()


# --- End-to-end tests with real dspy_side_questions ---


def _import_side_questions():
    return pytest.importorskip("dspy_side_questions")


class _DecisionStubLM(dspy.utils.dummies.DummyLM):
    """DummyLM that returns only the decision fields requested in the current prompt."""

    def __init__(self, answers: dict[str, dict[str, Any]]) -> None:
        from dspy.clients.engines.dummy_engine import AsyncDummyEngine, DummyEngine
        from dspy.lm15 import Message, Response, TextPart, Usage

        super().__init__(answers)

        class _FilteredEngine(DummyEngine):
            def _complete_messages(self, messages):
                full_text = "\n".join(m["content"] for m in messages)
                last = messages[-1]["content"]
                matched = next((v for k, v in self.owner.answers.items() if k in last), {})
                filtered = {field: val for field, val in matched.items() if field in full_text}
                output = self.owner._format_answer_fields(filtered)
                return Response(
                    id=None,
                    model="dummy",
                    message=Message.assistant([TextPart(output or "")]),
                    finish_reason="stop",
                    usage=Usage(input_tokens=10, output_tokens=5, total_tokens=15),
                )

            def dump_state(self) -> dict[str, Any]:
                return {}

            @classmethod
            def load_state(cls, state: dict[str, Any]):
                return cls(None)

        engine = _FilteredEngine(self)
        self._engine_spec = engine
        self._async_engine_spec = AsyncDummyEngine(engine)

    def copy(self, **kwargs):
        return _DecisionStubLM(self.answers)


def _make_local_lm_and_data():
    """Build a deterministic stub LM whose original answers are weak and side question reveals the label."""
    from dspy.experimental import Choice, Noul  # pyright: ignore[reportMissingImports]

    SupportTicket = dspy.make_signature(
        {
            "ticket": (str, dspy.InputField()),
            "urgent": (Noul, dspy.OutputField(desc="Is the ticket urgent?")),
            "team": (
                Choice[("billing", "Billing"), ("tech", "Technical")],
                dspy.OutputField(desc="Which team should handle it?"),
            ),
        },
        instructions="Triage a support ticket.",
        signature_name="SupportTicket",
    )

    examples = []
    responses: dict[str, dict[str, Any]] = {}
    for i in range(24):
        is_urgent = i % 2 == 0
        team = "tech" if is_urgent else "billing"
        text = f"ticket-{i:02d}"
        examples.append(dspy.Example(ticket=text, urgent=is_urgent, team=team).with_inputs("ticket"))
        responses[text] = {
            "urgent": {"noul": 0.65 if is_urgent else 0.58},
            "team": {
                "probabilities": {"billing": 0.6, "tech": 0.4} if is_urgent else {"billing": 0.85, "tech": 0.15},
                "confidence": 0.7,
            },
            "mentions_crash": {"noul": 0.95 if is_urgent else 0.05},
        }
    return SupportTicket, _DecisionStubLM(responses), examples[:12], examples[12:18], examples[18:]


def _joint_metric(example: Any, prediction: Any, trace: Any = None) -> float:
    return 0.5 * float(bool(prediction.urgent) == example.urgent) + 0.5 * float(
        str(prediction.team.value) == example.team
    )


def _fixed_proposer(
    original: Any, current: Any, weights: Any, examples: Any, max_questions: int, task_context: str = ""
):
    return [{"name": "mentions_crash", "instructions": "Does the ticket mention a crash?"}]


class TestLocalSideQuestionsTracking:
    def test_auto_instrument_records_full_side_questions_run_and_evidence(self, recorder: Recorder) -> None:
        sq = _import_side_questions()
        SupportTicket, lm, trainset, searchset, checkset = _make_local_lm_and_data()

        phases_seen: set[str | None] = set()
        proposer_phases: list[str | None] = []

        def tracked_metric(example: Any, pred: Any, trace: Any = None) -> float:
            phases_seen.add(context.get_current_optimization_phase())
            return _joint_metric(example, pred, trace)

        def tracked_proposer(*args: Any, **kwargs: Any):
            proposer_phases.append(context.get_current_optimization_phase())
            return _fixed_proposer(*args, **kwargs)

        cmpnd.auto_instrument()
        program = dspy.Predict(SupportTicket)
        program.set_lm(lm)
        opt = sq.SideQuestions(
            tracked_metric,
            reflection_lm=lm,
            questions_proposer=tracked_proposer,
            max_proposals=1,
            reflection_minibatch_size=6,
            n_folds=2,
            num_threads=1,
        )
        compiled = opt.compile(program, trainset=trainset, valset=searchset, checkset=checkset)

        assert len(recorder.run_starts) == 1
        assert len(recorder.run_completes) == 1
        run = recorder.run_completes[0]
        assert run["optimizer_type"] == "side_questions"
        assert run["status"] == "completed"
        assert getattr(compiled, "_optimization_run_id", None) == RUN_ID
        assert phases_seen == {"metric"}
        assert proposer_phases and set(proposer_phases) == {"reflection"}

        # Returned candidate sits after GEPA's search candidates, with empty val_scores_by_id,
        # @cmpnd/decisions patch, and check-split probe trace IDs.
        cands = run["candidates"]
        assert len(cands) >= 2
        best_idx = run["best_candidate_idx"]
        assert best_idx == len(cands) - 1
        returned = cands[best_idx]
        assert returned["val_scores_by_id"] == {}
        assert "@cmpnd/decisions" in returned["instructions"]
        assert len(returned["validation_trace_ids"]) == len(checkset)

        # Search candidates also carry search-split validation trace IDs for latency & cost.
        assert len(cands[0]["validation_trace_ids"]) == len(searchset)

        # Check iteration carries decision_evidence with outputs, questions, and trace IDs.
        check_iter = run["iterations"][-1]
        assert check_iter["accepted"] is True
        assert check_iter["result_candidate_idx"] == best_idx
        assert check_iter["eval_batch_size"] == len(checkset)
        evidence = check_iter["decision_evidence"]
        assert evidence is not None
        assert evidence["kind"] == "side_questions"
        assert evidence["examples"] == len(checkset)
        assert [o["field"] for o in evidence["outputs"]] == ["urgent", "team"]
        assert evidence["questions"]
        q0 = evidence["questions"][0]
        assert q0["name"] == "mentions_crash"
        assert q0["yes"] + q0["no"] == len(checkset)
        if q0["changed"]["examples"]:
            tid = q0["changed"]["examples"][0].get("trace_id")
            assert tid and UUID(tid)

        # Every recorded trace is attributed to this optimization run and none failed.
        assert recorder.trace_starts
        assert all(row["started_fact"]["optimization_run_id"] == RUN_ID for row in recorder.trace_starts)
        assert all(row["completion_fact"]["status"] == "ok" for row in recorder.traces)

    def test_client_optimize_program_owns_run_without_duplicating_under_auto_instrument(
        self, recorder: Recorder
    ) -> None:
        sq = _import_side_questions()
        SupportTicket, lm, trainset, searchset, checkset = _make_local_lm_and_data()

        class Wrapper(dspy.Module):
            def __init__(self) -> None:
                super().__init__()
                self.decide = dspy.Predict(SupportTicket)

            def forward(self, ticket: str) -> dspy.Prediction:
                return self.decide(ticket=ticket.strip())

        cmpnd.configure(project_tags=["global"], api_key="ct_global", endpoint="http://global.invalid")
        cmpnd.auto_instrument()
        named = cmpnd.Program("support-triage", module=Wrapper(), lm=lm)
        opt = sq.SideQuestions(
            _joint_metric,
            reflection_lm=lm,
            questions_proposer=_fixed_proposer,
            max_proposals=1,
            reflection_minibatch_size=6,
            n_folds=2,
            num_threads=1,
        )

        with cmpnd.Client(project_tags=["client"], api_key="ct_client", endpoint="http://client.invalid") as sdk:
            optimized = sdk.optimize_program(named, opt, trainset=trainset, valset=searchset, checkset=checkset)

        assert len(recorder.run_starts) == 1
        assert len(recorder.run_completes) == 1
        run = recorder.run_completes[0]
        assert run["project_tags"] == ["client"]
        assert run["optimizer_type"] == "side_questions"
        assert run["compiled_program_state"] is not None
        assert optimized.name == "support-triage"
        # InputCapture raised _Captured internally, but capture phase suppressed CmpndCallback
        # so zero failed traces were exported.
        assert all(row["completion_fact"]["status"] == "ok" for row in recorder.traces)

    def test_pruned_unused_questions_and_adjusted_output(self, recorder: Recorder) -> None:
        sq = _import_side_questions()
        SupportTicket, lm, trainset, searchset, checkset = _make_local_lm_and_data()
        for row in lm.answers.values():
            row["irrelevant_noise"] = {"noul": 0.5}

        def proposer_with_noise(*args: Any, **kwargs: Any):
            return [
                {"name": "mentions_crash", "instructions": "Does the ticket mention a crash?"},
                {"name": "irrelevant_noise", "instructions": "Is today a weekday?"},
            ]

        cmpnd.auto_instrument()
        program = dspy.Predict(SupportTicket)
        program.set_lm(lm)
        opt = sq.SideQuestions(
            _joint_metric,
            reflection_lm=lm,
            questions_proposer=proposer_with_noise,
            max_proposals=1,
            reflection_minibatch_size=6,
            n_folds=2,
            num_threads=1,
        )
        opt.compile(program, trainset=trainset, valset=searchset, checkset=checkset)

        run = recorder.run_completes[0]
        returned = run["candidates"][run["best_candidate_idx"]]
        patch = json.loads(returned["instructions"]["@cmpnd/decisions"])
        evidence = run["iterations"][-1]["decision_evidence"]

        assert [q["name"] for q in evidence["questions"]] == ["mentions_crash"]
        assert [q["name"] for q in evidence["unused"]] == ["irrelevant_noise"]
        assert [q["name"] for q in patch["side"]["questions"]] == ["mentions_crash"]

        # team chose adjusted decision weights; urgent chose side questions.
        by_field = {o["field"]: o for o in evidence["outputs"]}
        assert by_field["urgent"]["selected"] == "questions"
        assert by_field["team"]["selected"] == "adjusted"
        assert by_field["team"]["adjusted"]["parameter"] == "weights"
        assert by_field["team"]["adjusted"]["start"] == [1.0, 1.0]
        assert len(by_field["team"]["adjusted"]["fitted"]) == 2
        assert patch["changes"] == [
            {
                "predictor": "self",
                "field": "team",
                "parameter": "weights",
                "values": by_field["team"]["adjusted"]["fitted"],
            }
        ]

        # Changed examples carry trace_ids from the pruned check probe.
        check_tids = set(returned["validation_trace_ids"])
        assert len(check_tids) == len(checkset)
        changed = evidence["questions"][0]["changed"]["examples"]
        assert changed
        for ex in changed:
            assert ex["trace_id"] in check_tids

    def test_failed_compile_records_error_and_restores_optimizer(self, recorder: Recorder) -> None:
        sq = _import_side_questions()
        SupportTicket, lm, trainset, searchset, checkset = _make_local_lm_and_data()

        def failing_metric(example: Any, pred: Any, trace: Any = None) -> float:
            raise RuntimeError("metric boom")

        cmpnd.auto_instrument()
        program = dspy.Predict(SupportTicket)
        program.set_lm(lm)
        opt = sq.SideQuestions(
            failing_metric,
            reflection_lm=lm,
            questions_proposer=_fixed_proposer,
            max_proposals=1,
            reflection_minibatch_size=6,
            n_folds=2,
            num_threads=1,
        )
        prior_observers = list(opt.observers)
        prior_gepa_kwargs = dict(opt.gepa_kwargs)

        with pytest.raises(RuntimeError, match="metric boom"):
            opt.compile(program, trainset=trainset, valset=searchset, checkset=checkset)

        assert opt.observers == prior_observers
        assert opt.gepa_kwargs == prior_gepa_kwargs
        assert len(recorder.run_completes) == 1
        assert recorder.run_completes[0]["status"] == "failed"
        assert "metric boom" in (recorder.run_completes[0].get("error_message") or "")

    def test_de_instrument_restores_compile(self, recorder: Recorder) -> None:
        sq = _import_side_questions()
        original = sq.SideQuestions.compile
        cmpnd.auto_instrument()
        assert sq.SideQuestions.compile is not original
        cmpnd.de_instrument()
        assert sq.SideQuestions.compile is original


def test_a_runs_describer_labels_module_and_bare_model_traces(recorder: Recorder) -> None:
    from cmpnd.optimizers import tracker

    cmpnd.auto_instrument()
    trk = tracker.OptimizationTracker(optimizer_type="made_up", program_name="P")
    trk.start()
    seen: list[str] = []

    def describe(trace_id: str) -> context.TraceDescription:
        seen.append(trace_id)
        return context.TraceDescription(phase="metric", labels={"role": "reader"})

    lm = dspy.utils.dummies.DummyLM([{"answer": "yes"}] * 3)
    restore = tracker.start_trace_attribution(trk, describe_trace=describe)
    try:
        with dspy.context(lm=lm):
            dspy.Predict("question -> answer")(question="q")
            lm("a bare call")
    finally:
        restore()
    with dspy.context(lm=lm):
        dspy.Predict("question -> answer")(question="after the run")

    def labels(trace: dict[str, Any]) -> dict[str, Any]:
        return {k: v for fact in trace["metadata_facts"] for k, v in fact["labels"].get("set", {}).items()}

    module, bare, after = recorder.traces
    assert seen == [module["trace_id"], bare["trace_id"]]
    for trace in (module, bare):
        assert trace["started_fact"]["optimization_run_id"] == RUN_ID
        assert labels(trace)["role"] == "reader"
        assert labels(trace)["cmpnd.optimization.phase"] == "metric"
    assert "role" not in labels(after)


def test_a_bare_model_call_described_as_a_rollout_is_the_programs_own_call(recorder: Recorder) -> None:
    from cmpnd.optimizers import tracker

    cmpnd.auto_instrument()
    trk = tracker.OptimizationTracker(optimizer_type="made_up", program_name="P")
    trk.start()
    restore = tracker.start_trace_attribution(
        trk, describe_trace=lambda trace_id: context.TraceDescription(phase="rollout")
    )
    lm = dspy.utils.dummies.DummyLM([{"answer": "yes"}])
    try:
        with dspy.context(lm=lm):
            lm("a bare call")
    finally:
        restore()

    [trace] = recorder.traces
    [span] = trace["spans"]
    labels = {k: v for fact in trace["metadata_facts"] for k, v in fact["labels"].get("set", {}).items()}
    assert trace["started_fact"]["optimization_run_id"] == RUN_ID
    assert labels["dspy.module_class"] == "DummyLM"
    assert labels["cmpnd.optimization.phase"] == "rollout"
    assert '"optimization.role": "rollout"' in json.dumps(span)
    assert "gepa.phase" not in json.dumps(span)


def test_a_runs_describer_names_the_program_of_module_and_bare_model_traces(recorder: Recorder) -> None:
    from cmpnd.optimizers import tracker

    cmpnd.auto_instrument()
    trk = tracker.OptimizationTracker(optimizer_type="made_up", program_name="P")
    trk.start()
    names = iter(["made-up-reader", "made-up-reader", None, None])
    restore = tracker.start_trace_attribution(
        trk, describe_trace=lambda trace_id: context.TraceDescription(program_name=next(names))
    )
    try:
        lm = dspy.utils.dummies.DummyLM([{"answer": "yes"}] * 4)
        with dspy.context(lm=lm):
            for _ in range(2):
                dspy.Predict("question -> answer")(question="q")
                lm("a bare call")
    finally:
        restore()

    assert recorder.program_names[:2] == ["made-up-reader"] * 2
    assert "made-up-reader" not in recorder.program_names[2:]
    for trace in recorder.traces:
        assert trace["started_fact"]["optimization_run_id"] == RUN_ID
