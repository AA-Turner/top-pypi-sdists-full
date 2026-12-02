"""A ReAnchor compile records one optimization run, the way a GEPA compile does.

Every compile here is real: ``dspy.experimental.ReAnchor`` calibrates a program
whose model is a ``DummyLM`` with a fixed probability per input. The fixed
answers set up each outcome ReAnchor can reach: a fitted setting, nothing kept,
and a gain the fold check refuses.
"""

from __future__ import annotations

import json
from typing import Any
from unittest import mock

import dspy
import pytest
from dspy.utils import dummies

import cmpnd
from cmpnd import _reanchor_patch, configuration, context
from cmpnd_ingest.bodies import completed_trace_body, trace_start_body

experimental = pytest.importorskip("dspy.experimental")
if not hasattr(experimental, "ReAnchor"):
    pytest.skip("this DSPy has no ReAnchor", allow_module_level=True)

ReAnchor = experimental.ReAnchor
Noul = experimental.Noul
Score = experimental.Score
Choice = experimental.Choice

RUN_ID = "op_REANCHOR0001"


class Triage(dspy.Signature):
    """Decide whether a ticket is urgent."""

    ticket: str = dspy.InputField()
    urgent: Noul = dspy.OutputField(desc="True when the ticket is urgent.")


Severity = Score["minor", "major", "critical"]
Team = Choice[("billing", "Payments and invoices"), ("tech", "Product bugs")]


class Grade(dspy.Signature):
    """Grade a ticket's severity."""

    ticket: str = dspy.InputField()
    severity: Severity = dspy.OutputField(desc="How severe the ticket is.")


class Route(dspy.Signature):
    """Route a ticket to a team."""

    ticket: str = dspy.InputField()
    team: Team = dspy.OutputField(desc="The team that owns the ticket.")


class GradeAndRoute(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.grade = dspy.Predict(Grade)
        self.route = dspy.Predict(Route)

    def forward(self, ticket: str) -> dspy.Prediction:
        graded = self.grade(ticket=ticket)
        routed = self.route(ticket=ticket)
        return dspy.Prediction(severity=graded.severity, team=routed.team)


class Recorder:
    """The exporter both the global path and a client's pool resolve to.

    Each optimization record is kept as the payload it would send, taken when it
    is sent, so a later change to the tracker cannot rewrite what a test reads.
    """

    def __init__(self) -> None:
        self.run_starts: list[dict[str, Any]] = []
        self.run_completes: list[dict[str, Any]] = []
        self.run_trackers: list[Any] = []
        self.trace_starts: list[dict[str, Any]] = []
        self.traces: list[dict[str, Any]] = []

    def start(self) -> None:
        pass

    def shutdown(self) -> None:
        pass

    def flush(self, timeout: float = 5.0) -> bool:
        return True

    def export_trace_start(self, trace: Any) -> None:
        self.trace_starts.append(trace_start_body(trace))

    def export_trace(self, trace: Any) -> None:
        self.traces.append(completed_trace_body(trace))

    def export_trace_finalize(self, trace: Any) -> None:
        self.traces.append(completed_trace_body(trace))

    def export_span(self, span: Any) -> None:
        pass

    def export_optimization_start(self, trk: Any) -> str:
        self.run_trackers.append(trk)
        self.run_starts.append(trk.to_api_dict())
        return RUN_ID

    def export_optimization_progress(self, trk: Any) -> None:
        pass

    def export_optimization_complete(self, trk: Any) -> None:
        self.run_completes.append(trk.to_api_dict())

    def export_optimization_run(self, trk: Any) -> None:
        self.run_completes.append(trk.to_api_dict())


@pytest.fixture
def recorder(monkeypatch):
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


def _tickets(rows: list[tuple[float, bool]], prefix: str) -> tuple[dummies.DummyLM, list[dspy.Example]]:
    """A model that answers P(urgent) per ticket, and the labelled tickets."""
    names = [f"{prefix}-ticket-{i:02d}." for i in range(len(rows))]
    lm = dummies.DummyLM({name: {"urgent": {"noul": p}} for name, (p, _) in zip(names, rows, strict=True)})
    examples = [
        dspy.Example(ticket=name, urgent=label).with_inputs("ticket")
        for name, (_, label) in zip(names, rows, strict=True)
    ]
    return lm, examples


def _urgent_metric(example: Any, prediction: Any, trace: Any = None) -> float:
    return float(bool(prediction.urgent) == example.urgent)


# Six tickets the model rates 0.9 but nobody calls urgent: a threshold above 0.9 fixes
# them all, and every fold holds some of them, so the fold check passes.
FITTED_ROWS = [
    (0.95, True),
    (0.95, True),
    (0.9, False),
    (0.9, False),
    (0.2, False),
    (0.3, False),
    (0.95, True),
    (0.9, False),
    (0.9, False),
    (0.2, False),
    (0.9, False),
    (0.9, False),
]

# Every label agrees with the default threshold of 0.5, so nothing can score better.
SEPARABLE_ROWS = [(0.95, True), (0.9, True), (0.2, False), (0.3, False), (0.85, True), (0.1, False)]

# One ticket alone gains from a higher threshold. A fold without it learns nothing, and
# the fold that holds it learns nothing from the others, so the fold check refuses.
ONE_FOLD_ROWS = [
    (0.95, True),
    (0.95, True),
    (0.9, False),
    (0.2, False),
    (0.3, False),
    (0.95, True),
    (0.1, False),
    (0.98, True),
    (0.2, False),
    (0.97, True),
]


def _calibrate(rows, prefix, *, valset_rows=None, **reanchor_kwargs):
    lm, trainset = _tickets(rows, prefix)
    valset = None
    if valset_rows is not None:
        val_lm, valset = _tickets(valset_rows, prefix + "-val")
        lm.answers.update(val_lm.answers)
    optimizer = ReAnchor(metric=_urgent_metric, num_threads=2, require_cache=False, **reanchor_kwargs)
    with dspy.context(lm=lm):
        calibrated = optimizer.compile(dspy.Predict(Triage), trainset=trainset, valset=valset)
    return optimizer, calibrated, trainset


class TestFittedSetting:
    def test_one_completed_run_with_two_candidates(self, recorder):
        cmpnd.auto_instrument()
        optimizer, calibrated, _ = _calibrate(FITTED_ROWS, "fitted")

        assert len(recorder.run_starts) == 1
        assert recorder.run_starts[0]["status"] == "running"
        assert recorder.run_starts[0]["optimizer_type"] == "reanchor"
        assert len(recorder.run_completes) == 1
        run = recorder.run_completes[0]
        assert run["optimizer_type"] == "reanchor"
        assert run["status"] == "completed"

        report = optimizer.report
        seed, fitted = run["candidates"]
        assert seed["candidate_idx"] == 0 and seed["parent_indices"] == []
        assert fitted["candidate_idx"] == 1 and fitted["parent_indices"] == [0]
        assert seed["val_aggregate_score"] == report["train_score_before"]
        assert fitted["val_aggregate_score"] == report["train_score"]
        assert seed["instructions"] == fitted["instructions"] == {"self": Triage.instructions}
        assert run["best_candidate_idx"] == 1
        assert run["best_score"] == report["train_score"]
        assert calibrated.fields["urgent"]["threshold"] > 0.9

    def test_the_fitted_setting_is_one_kept_iteration(self, recorder):
        cmpnd.auto_instrument()
        optimizer, calibrated, trainset = _calibrate(FITTED_ROWS, "iteration")

        (iteration,) = recorder.run_completes[0]["iterations"]
        row = optimizer.report["fitted"][0]
        assert iteration["components_updated"] == ["self.urgent"]
        assert json.loads(iteration["parent_instructions"]["self.urgent"]) == {}
        assert json.loads(iteration["proposed_instructions"]["self.urgent"]) == calibrated.fields["urgent"]
        assert iteration["accepted"] is True
        assert iteration["rejection_reason"] == ""
        # Serve reads an iteration as GEPA writes one: the parent's mean in
        # `eval_mean_score`, and the subsample scores as sums over the batch, which it
        # divides by `eval_batch_size` for the proposal's mean.
        assert iteration["eval_mean_score"] == row["train_score_original"]
        assert iteration["subsample_score_before"] == pytest.approx(row["train_score_original"] * len(trainset))
        assert iteration["subsample_score_after"] == pytest.approx(row["train_score"] * len(trainset))
        assert iteration["subsample_score_after"] / iteration["eval_batch_size"] == pytest.approx(row["train_score"])
        assert iteration["eval_batch_size"] == len(trainset)

    def test_a_valset_scores_the_candidates(self, recorder):
        cmpnd.auto_instrument()
        optimizer, _, _ = _calibrate(FITTED_ROWS, "valset", valset_rows=[(0.9, False), (0.95, True), (0.2, False)])

        seed, fitted = recorder.run_completes[0]["candidates"]
        assert seed["val_aggregate_score"] == optimizer.report["val_score_before"]
        assert fitted["val_aggregate_score"] == optimizer.report["val_score"]

    def test_config_holds_the_optimizer_arguments_and_never_a_log_dir(self, recorder, tmp_path):
        cmpnd.auto_instrument()
        _calibrate(FITTED_ROWS, "config", log_dir=tmp_path)

        config = recorder.run_completes[0]["config"]
        assert config["num_threads"] == 2
        assert config["require_cache"] is False
        # The tracker reads `log_dir` as a GEPA checkpoint to resume, so it must never
        # see ReAnchor's report directory under that key.
        assert "log_dir" not in config

    def test_the_download_rebuilds_the_calibrated_program(self, recorder):
        cmpnd.auto_instrument()
        _, calibrated, trainset = _calibrate(FITTED_ROWS, "download")

        state = recorder.run_completes[0]["compiled_program_state"]
        rebuilt = dspy.Predict(Triage)
        rebuilt.load_state(json.loads(json.dumps(state)))
        assert rebuilt.fields == calibrated.fields
        lm, _ = _tickets(FITTED_ROWS, "download")
        with dspy.context(lm=lm):
            for example in trainset:
                assert bool(rebuilt(ticket=example.ticket).urgent) == bool(calibrated(ticket=example.ticket).urgent)


class TestNothingKept:
    def test_the_original_stays_best_and_the_iteration_is_skipped(self, recorder):
        cmpnd.auto_instrument()
        optimizer, calibrated, _ = _calibrate(SEPARABLE_ROWS, "separable")

        run = recorder.run_completes[0]
        assert run["status"] == "completed"
        assert run["best_candidate_idx"] == 0
        (iteration,) = run["iterations"]
        assert iteration["accepted"] is False
        assert iteration["rejection_reason"] == optimizer.report["fitted"][0]["skipped"]
        assert json.loads(iteration["proposed_instructions"]["self.urgent"]) == {}
        assert "urgent" not in calibrated.fields
        assert "urgent" not in (run["compiled_program_state"].get("fields") or {})


class TestFoldCheckRefusal:
    def test_the_iteration_says_the_fold_check_refused(self, recorder):
        cmpnd.auto_instrument()
        optimizer, _, _ = _calibrate(ONE_FOLD_ROWS, "onefold")

        row = optimizer.report["fitted"][0]
        assert row["fold_check"]["failed"] == 1
        (iteration,) = recorder.run_completes[0]["iterations"]
        assert iteration["accepted"] is False
        assert "fold check" in iteration["rejection_reason"]


def _grade_and_route() -> Any:
    """Calibrate a program with a Score and a Choice output, one predictor each."""
    names = [f"two-ticket-{i:02d}." for i in range(10)]
    severities, teams, examples = {}, {}, []
    for i, name in enumerate(names):
        critical = i % 3 == 0
        billing = i % 2 == 0
        severities[name] = {
            "severity": {
                "probabilities": {"0": 0.2, "1": 0.5, "2": 0.3} if critical else {"0": 0.5, "1": 0.4, "2": 0.1},
                "confidence": 0.5,
            }
        }
        teams[name] = {
            "team": {
                "probabilities": {"billing": 0.45, "tech": 0.55} if billing else {"billing": 0.2, "tech": 0.8},
                "confidence": 0.5,
            }
        }
        examples.append(
            dspy.Example(ticket=name, level=2 if critical else 0, team="billing" if billing else "tech").with_inputs(
                "ticket"
            )
        )

    def metric(example: Any, prediction: Any, trace: Any = None) -> float:
        return (float(prediction.severity.level == example.level) + float(prediction.team.value == example.team)) / 2

    # Each predictor answers on its own model, with only its own field: DSPy 3.5's
    # adapter refuses an answer that carries another predictor's field.
    program = GradeAndRoute()
    program.grade.lm = dummies.DummyLM(severities)
    program.route.lm = dummies.DummyLM(teams)
    optimizer = ReAnchor(metric=metric, num_threads=2, require_cache=False)
    return optimizer.compile(program, trainset=examples)


class TestTwoPredictors:
    def test_a_score_and_a_choice_give_one_iteration_each(self, recorder):
        cmpnd.auto_instrument()
        _grade_and_route()

        run = recorder.run_completes[0]
        assert {tuple(it["components_updated"]) for it in run["iterations"]} == {("grade.severity",), ("route.team",)}
        assert run["candidates"][0]["instructions"] == {"grade": Grade.instructions, "route": Route.instructions}


def _evidence(run: dict[str, Any], key: str) -> dict[str, Any]:
    (iteration,) = [it for it in run["iterations"] if it["components_updated"] == [key]]
    return iteration["decision_evidence"]


def _setting(run: dict[str, Any], key: str, side: str) -> dict[str, Any]:
    (iteration,) = [it for it in run["iterations"] if it["components_updated"] == [key]]
    return json.loads(iteration[f"{side}_instructions"][key])


class TestDecisionEvidence:
    """Each iteration states the calls ReAnchor fitted its output on, binned for the run's report."""

    def test_a_noul_counts_its_calls_under_the_start_and_the_fitted_threshold(self, recorder):
        cmpnd.auto_instrument()
        _, calibrated, trainset = _calibrate(FITTED_ROWS, "evidence")

        evidence = _evidence(recorder.run_completes[0], "self.urgent")
        assert evidence["kind"] == "noul"
        assert evidence["labels"] == ["False", "True"]
        assert evidence["calls"] == len(trainset)
        assert (evidence["axis_min"], evidence["axis_max"]) == (0, 1)
        bins = evidence["histogram"]
        assert len(bins) == 40
        assert sum(b["count"] for b in bins) == len(trainset)
        assert bins[0]["lo"] == 0 and bins[-1]["hi"] == pytest.approx(1)
        # Two 0.2 calls, one 0.3, six 0.9 and three 0.95, in bins of increasing value.
        assert [b["count"] for b in bins if b["count"]] == [2, 1, 6, 3]

        # The 0.5 default calls every 0.9 and 0.95 ticket urgent. The fitted threshold,
        # above 0.9, keeps only the three 0.95 tickets.
        assert calibrated.fields["urgent"]["threshold"] > 0.9
        assert evidence["decisions"] == [
            {"label": "False", "start": 3, "fitted": 9},
            {"label": "True", "start": 9, "fitted": 3},
        ]
        assert evidence["changed"] == 6
        assert evidence["transitions"] == [{"from": "True", "to": "False", "count": 6}]

    def test_a_score_and_a_choice_count_their_calls_under_both_settings(self, recorder):
        cmpnd.auto_instrument()
        _grade_and_route()
        run = recorder.run_completes[0]

        severity = _evidence(run, "grade.severity")
        assert severity["kind"] == "score"
        assert severity["labels"] == ["minor", "major", "critical"]
        assert severity["calls"] == 10
        assert (severity["axis_min"], severity["axis_max"]) == (0, 2)
        assert sum(b["count"] for b in severity["histogram"]) == 10
        # Critical tickets average level 1.1 and the rest 0.6. The default cuts put both
        # at "major". Each fitted cut a mean reaches lifts its level by one.
        cuts = _setting(run, "grade.severity", "proposed").get("cuts", [0.5, 1.5])
        means = [1.1 if i % 3 == 0 else 0.6 for i in range(10)]
        fitted = [severity["labels"][sum(m >= c for c in cuts)] for m in means]
        assert severity["decisions"] == [
            {"label": label, "start": 10 if label == "major" else 0, "fitted": fitted.count(label)}
            for label in severity["labels"]
        ]
        assert severity["changed"] == sum(f != "major" for f in fitted)

        team = _evidence(run, "route.team")
        assert team["kind"] == "choice"
        assert team["labels"] == ["billing", "tech"]
        assert team["calls"] == 10
        assert "histogram" not in team
        assert {d["label"]: d["start"] for d in team["decisions"]} == {"billing": 0, "tech": 10}
        weights = _setting(run, "route.team", "proposed").get("weights", {})
        moved = [label for label in team["labels"] if weights.get(label, 1.0) != 1.0]
        assert [o["option"] for o in team.get("options", [])] == moved
        for option in team.get("options", []):
            assert len(option["histogram"]) == 40
            assert sum(b["count"] for b in option["histogram"]) + option["left_off"] == 10

    def test_the_run_states_its_training_and_validation_sizes(self, recorder):
        cmpnd.auto_instrument()
        _calibrate(FITTED_ROWS, "sizes", valset_rows=[(0.9, False), (0.95, True), (0.2, False)])

        run = recorder.run_completes[0]
        assert run["trainset_size"] == len(FITTED_ROWS)
        assert run["valset_size"] == 3

    def test_without_dspys_evidence_hook_the_run_states_no_evidence(self, recorder, monkeypatch):
        monkeypatch.setattr(_reanchor_patch, "_OBSERVE_HOOK", "_no_such_hook", raising=False)
        cmpnd.auto_instrument()
        _calibrate(FITTED_ROWS, "nohook")

        (iteration,) = recorder.run_completes[0]["iterations"]
        assert "decision_evidence" not in iteration


class TestTraces:
    def test_only_the_passes_outside_calibration_send_traces(self, recorder):
        cmpnd.auto_instrument()
        _, _, trainset = _calibrate(FITTED_ROWS, "quiet")

        run = recorder.run_completes[0]
        # One pass before calibration and one after, each a trace per example.
        assert len(recorder.trace_starts) == 2 * len(trainset)
        assert run["total_metric_calls"] > 2 * len(trainset)
        assert all(row["started_fact"]["optimization_run_id"] == RUN_ID for row in recorder.trace_starts)

    def test_metric_calls_run_as_the_metric_phase(self, recorder):
        cmpnd.auto_instrument()
        phases = []

        def metric(example: Any, prediction: Any, trace: Any = None) -> float:
            phases.append(context.get_current_optimization_phase())
            return _urgent_metric(example, prediction, trace)

        lm, trainset = _tickets(FITTED_ROWS, "phase")
        with dspy.context(lm=lm):
            ReAnchor(metric=metric, num_threads=2, require_cache=False).compile(dspy.Predict(Triage), trainset=trainset)
        assert phases and set(phases) == {"metric"}


class TestFailure:
    def test_a_failing_metric_records_a_failed_run_and_reraises(self, recorder):
        cmpnd.auto_instrument()

        def metric(example: Any, prediction: Any, trace: Any = None) -> float:
            raise ValueError("the metric broke")

        lm, trainset = _tickets(FITTED_ROWS, "failing")
        with dspy.context(lm=lm), pytest.raises(Exception) as raised:
            ReAnchor(metric=metric, num_threads=1, require_cache=False).compile(dspy.Predict(Triage), trainset=trainset)

        # DSPy's evaluator replaces the metric's error with its own; the run records
        # whatever the compile raised, and the caller receives that same exception.
        (run,) = recorder.run_completes
        assert run["status"] == "failed"
        assert run["error_message"] == str(raised.value)


class TestClientRun:
    def test_one_record_on_the_clients_account_under_auto_instrument(self, recorder):
        cmpnd.configure(project_tags=["global"], api_key="ct_global", endpoint="http://global.invalid")
        cmpnd.auto_instrument()
        lm, trainset = _tickets(FITTED_ROWS, "client")
        program = cmpnd.Program("triage", module=dspy.Predict(Triage), lm=lm)
        optimizer = ReAnchor(metric=_urgent_metric, num_threads=2, require_cache=False)

        with cmpnd.Client(project_tags=["client"], api_key="ct_client", endpoint="http://client.invalid") as sdk:
            calibrated = sdk.optimize_program(program, optimizer, trainset=trainset)

        assert len(recorder.run_starts) == 1
        assert len(recorder.run_completes) == 1
        assert recorder.run_completes[0]["project_tags"] == ["client"]
        assert recorder.run_completes[0]["optimizer_type"] == "reanchor"
        # The download is the module the user wrote, keyed as that module keys it.
        rebuilt = dspy.Predict(Triage)
        rebuilt.load_state(recorder.run_completes[0]["compiled_program_state"])
        assert rebuilt.fields == calibrated.module.fields

    def test_a_standalone_client_records_the_run(self, recorder):
        lm, trainset = _tickets(FITTED_ROWS, "standalone")
        program = cmpnd.Program("triage", module=dspy.Predict(Triage), lm=lm)
        optimizer = ReAnchor(metric=_urgent_metric, num_threads=2, require_cache=False)

        with cmpnd.Client(project_tags=["client"], api_key="ct_client", endpoint="http://client.invalid") as sdk:
            sdk.optimize_program(program, optimizer, trainset=trainset)

        assert len(recorder.run_completes) == 1
        assert recorder.run_completes[0]["status"] == "completed"


class TestPatchLifecycle:
    def test_de_instrument_restores_compile(self, recorder):
        original = ReAnchor.compile
        cmpnd.auto_instrument()
        assert ReAnchor.compile is not original
        cmpnd.de_instrument()
        assert ReAnchor.compile is original

    def test_without_reanchor_the_patch_installs_nothing(self, recorder, monkeypatch):
        monkeypatch.delattr(experimental, "ReAnchor")
        _reanchor_patch.patch_reanchor()
        _reanchor_patch.unpatch_reanchor()
        assert not hasattr(ReAnchor, "_cmpnd_original_compile")

    def test_an_unpatched_compile_records_nothing(self, recorder):
        with mock.patch.object(_reanchor_patch, "_run_tracked_compile", autospec=True) as tracked:
            _calibrate(SEPARABLE_ROWS, "unpatched")
        tracked.assert_not_called()
        assert recorder.run_starts == []
