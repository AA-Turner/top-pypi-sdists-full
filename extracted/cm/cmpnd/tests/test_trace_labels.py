"""Traces carry one labels map, sent on the metadata fact the start posts.

User code names labels through ``configure(labels=...)`` or ``Client(labels=...)``,
and the SDK adds its own reserved keys: the module class, the DSPy and SDK
releases, the projects and the optimization phase. A run's metadata, tags and
labels, which a worker's kernel binds as the producer context, fold into the
same map. The caps match the ingest API's.

Callback paths run through real DSPy dispatch (``dspy.Predict`` and ``DummyLM``).
"""

from __future__ import annotations

import dataclasses
import json
import logging
from typing import Any
from uuid import uuid4

import dspy
import pytest
from dspy.utils.dummies import DummyLM

from cmpnd import configuration, context
from cmpnd import labels as trace_labels
from cmpnd.client import Client
from cmpnd.configuration import configure
from cmpnd.context import clear_context
from cmpnd.trace_lifecycle import StartedTrace, TraceDraft
from cmpnd_ingest.bodies import completed_trace_body, trace_finalize_body, trace_start_body
from cmpnd_ingest.trace_facts import LabelsChange
from cmpnd_ingest.trace_records import CompletedTrace, TraceStart
from tests._traced_run import make_callback, run


@pytest.fixture(autouse=True)
def releases(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(trace_labels, "dspy_version", lambda: "3.4.1")
    monkeypatch.setattr(trace_labels, "sdk_version", lambda: "0.91.0")


@pytest.fixture
def configured():
    yield configure(api_key="test_key", endpoint="http://localhost:8000")
    clear_context()
    configuration._config = None
    from cmpnd.exporter import shutdown_exporter

    shutdown_exporter()


def _start_labels(trace: TraceDraft | StartedTrace) -> dict[str, Any]:
    started = trace.start() if isinstance(trace, TraceDraft) else trace
    facts = trace_start_body(started.start_record())["metadata_facts"]
    assert len(facts) == 1, facts
    return facts[0]["labels"]["set"]


def _lm(answers: list[dict[str, str]]) -> DummyLM:
    return DummyLM(answers, adapter=dspy.ChatAdapter())


class TestUserLabelsAreChecked:
    @pytest.mark.parametrize("tags", [{"count": 3}, {"cmpnd.env": "prod"}, {"bad=key": "v"}, {"long": "x" * 257}])
    def test_client_refuses_bad_default_tags_at_construction(self, tags):
        with pytest.raises(ValueError, match="default_tags"):
            Client(api_key="k", default_tags=tags)

    def test_client_counts_default_tags_and_labels_together(self):
        with pytest.raises(ValueError, match="112"):
            Client(api_key="k", default_tags={f"k{i}": "v" for i in range(112)}, labels={"extra": "v"})

    def test_metadata_and_tag_filters_point_at_labels(self):
        client = Client(api_key="k")
        for kwargs in ({"metadata": {"env": "prod"}}, {"tags": {"env": "prod"}}):
            with pytest.raises(TypeError, match="labels"):
                client.list_traces(**kwargs)

    @pytest.mark.parametrize("key", ["cmpnd.env", "dspy.module_class"])
    def test_a_reserved_key_is_refused_naming_its_namespace(self, key: str):
        namespace = key.split(".")[0] + "."
        with pytest.raises(ValueError, match=rf"reserved {namespace}\*"):
            trace_labels.validate({key: "x"})

    def test_the_legacy_phase_tag_is_refused(self):
        # Serve reads a stored entry of this name as cmpnd.optimization.phase,
        # so a label under it could be shown but never searched.
        with pytest.raises(ValueError, match="names the optimization phase"):
            trace_labels.validate({"optimization_phase": "custom"})

    def test_admit_drops_the_legacy_phase_tag(self):
        assert trace_labels.admit({"optimization_phase": "custom", "team": "a"}) == {"team": "a"}

    def test_project_is_a_user_key(self):
        assert trace_labels.validate({"project": ["a", "b"]}) == {"project": ("a", "b")}

    def test_a_list_keeps_each_string_once_in_order(self):
        assert trace_labels.validate({"teams": ["b", "a", "b"]}) == {"teams": ("b", "a")}

    @pytest.mark.parametrize(
        ("labels", "message"),
        [
            ({"n": 1}, "string or a list of strings"),
            ({"n": True}, "string or a list of strings"),
            ({"n": None}, "string or a list of strings"),
            ({"n": ["a", 2]}, "must be a string or a list of strings, but element 1, 2, is an int"),
            ({"n": 1.5}, "must be a string or a list of strings, got a float"),
            ({"n": []}, "1 to 32 values"),
            ({"n": ["v"] * 33}, None),
            ({"n": [str(i) for i in range(33)]}, "1 to 32 values"),
            ({"n": "x" * 257}, "257 bytes"),
            ({"n": "é" * 129}, "258 bytes"),
            ({"a=b": "x"}, "'='"),
            ({"a\nb": "x"}, "control character"),
            ({"": "x"}, "1 to 128 bytes"),
            ({"k" * 129: "x"}, "1 to 128 bytes"),
            ({f"k{i}": "x" for i in range(112)}, None),
            (
                {f"k{i}": "x" for i in range(113)},
                "labels holds 113 keys; a user sets at most 112, as a trace keeps 16 of its 128 label keys "
                "for the keys the platform sets",
            ),
            (["env"], "must be a dict"),
        ],
    )
    def test_a_label_past_a_rule_is_refused(self, labels: Any, message: str | None):
        if message is None:
            # Repeats collapse to one value, which is within the list cap, and 112
            # keys are within the user key cap.
            assert trace_labels.validate(labels) == {
                key: trace_labels.normalize_value(key, labels[key]) for key in labels
            }
            return
        with pytest.raises(ValueError, match=message):
            trace_labels.validate(labels)

    def test_configure_refuses_a_reserved_key(self, configured: Any):
        with pytest.raises(ValueError, match="reserved cmpnd"):
            configure(api_key="test_key", labels={"cmpnd.optimization.phase": "rollout"})

    def test_a_client_refuses_a_reserved_key(self):
        with pytest.raises(ValueError, match="reserved dspy"):
            Client(api_key="test_key", labels={"dspy.version": "1"})


class TestTheStartCarriesTheLabels:
    def test_the_sdk_keys_and_the_users(self, configured: Any):
        configure(api_key="test_key", labels={"env": "prod", "teams": ["search", "ranking"]})
        trace = TraceDraft(
            module_class="ReAct",
            project_tags=["reports", "search"],
            tags={"owner": "ada", "optimization_phase": "metric", "cmpnd.kernel_warning": "w", "env": "tag"},
            metadata={"request": "r1", "owner": "metadata", "dspy.x": "no"},
        )
        assert _start_labels(trace) == {
            "dspy.module_class": "ReAct",
            "dspy.version": "3.4.1",
            "cmpnd.sdk.version": "0.91.0",
            "project": ["reports", "search"],
            # Metadata is the lowest user source, then tags, then labels=.
            "request": "r1",
            "owner": "ada",
            "env": "prod",
            "teams": ["search", "ranking"],
        }

    def test_a_project_label_wins_over_the_project_tags(self, configured: Any):
        configure(api_key="test_key", project_tags=["a"], labels={"project": "b"})
        trace = TraceDraft().start()
        assert _start_labels(trace)["project"] == "b"
        _labels_only_on_the_wire(trace.end())

    @pytest.mark.parametrize("source", ["metadata", "tags"])
    def test_the_projects_win_over_a_project_key_in_the_maps(self, source: str):
        trace = TraceDraft(project_tags=["actual"], **{source: {"project": "other"}})
        assert _start_labels(trace)["project"] == ["actual"]

    @pytest.mark.parametrize(
        "unusable",
        [
            pytest.param((), id="empty list"),
            pytest.param(tuple(f"p{i}" for i in range(33)), id="list past 32"),
            pytest.param("x" * 257, id="string past 256 bytes"),
            pytest.param(("ok", "x" * 257), id="element past 256 bytes"),
            pytest.param(3, id="not a string"),
        ],
    )
    def test_a_project_label_the_caps_would_drop_leaves_the_projects(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch, unusable: Any
    ):
        # Each key warns once per process; start each case with none warned.
        monkeypatch.setattr(trace_labels, "_dropped_logged", set())
        caplog.set_level(logging.WARNING, logger="cmpnd")
        trace = TraceDraft(project_tags=["actual"], labels={"project": unusable})
        assert _start_labels(trace)["project"] == ["actual"]
        # The user named the label, so its drop is reported.
        assert any("'project'" in record.getMessage() for record in caplog.records)

    def test_the_phase_is_a_label(self):
        trace = TraceDraft(optimization_phase="reflection")
        assert _start_labels(trace)["cmpnd.optimization.phase"] == "reflection"

    def test_frontend_reaches_api_once_even_for_repeated_calls(self):
        trace = TraceDraft(labels={"cmpnd.execution": "frontend"}).start()
        trace._entered_api()
        trace._entered_api()
        facts = completed_trace_body(trace.end())["metadata_facts"]
        assert len(facts) == 2
        assert facts[-1]["labels"]["set"] == {"cmpnd.execution": ["frontend", "api"]}

    def test_a_later_change_is_a_delta(self):
        trace = TraceDraft(labels={"env": "prod", "teams": ("a",)}).start()
        trace.change_labels(set={"env": "staging"}, remove=["teams"])
        facts = completed_trace_body(trace.end())["metadata_facts"]
        assert facts[-1]["labels"] == {"set": {"env": "staging"}, "remove": ["teams"]}

    def test_a_change_past_the_per_fact_cap_splits_across_facts(self):
        # Replacing 70 keys with 70 others sets 70 and removes 70. Serve keeps at most
        # 128 keys of one fact's labels section, set and removed together, so the SDK
        # never sends a section past that.
        before = {f"a{i:02d}": "v" for i in range(70)}
        after = {f"b{i:02d}": "v" for i in range(70)}
        sections = [
            dict(set=dict(change.set_items), remove=list(change.remove))
            for change in LabelsChange.sections_between(before, after)
        ]
        assert all(len(s["set"]) + len(s["remove"]) <= trace_labels.MAX_KEYS for s in sections)
        assert len(sections) == 2
        # Serve folds the facts in order, and leaves out an addition that would take
        # the trace past 128 keys. The merge still reaches the map the SDK meant.
        merged: dict[str, Any] = dict(before)
        for section in sections:
            for key in section["remove"]:
                merged.pop(key, None)
            for key, value in section["set"].items():
                if key in merged or len(merged) < trace_labels.MAX_KEYS:
                    merged[key] = value
        assert merged == after

    def test_no_change_sends_no_labels_section(self):
        trace = TraceDraft(labels={"env": "prod"}).start()
        assert ["labels" in fact for fact in completed_trace_body(trace.end())["metadata_facts"]] == [True]


_LEGACY_FIELDS = ("tags", "metadata", "project_tags", "project", "module_class", "program_name")


def _labels_only_on_the_wire(trace: CompletedTrace) -> None:
    """No body the SDK posts for the trace carries a legacy trace field or section."""
    start = TraceStart(trace.trace_id, trace.started, trace.metadata[:1], trace.export_context)
    for body in (trace_start_body(start), completed_trace_body(trace), trace_finalize_body(trace)):
        assert not set(_LEGACY_FIELDS) & body.keys()
        assert not set(_LEGACY_FIELDS) & body.get("started_fact", {}).keys()
        assert all(fact.keys() == {"fact_id", "labels"} for fact in body["metadata_facts"])


class TestTagsTravelOnlyAsLabels:
    """A trace's tags fold into its label map, and no fact carries a tags section.

    Serve folds a fact's labels into the same map as any tags section it receives,
    so a tag sent beside a label of the same key could replace or remove it. The SDK
    sends the label map alone, which holds every tag the labels do not override.
    """

    def _started(self) -> StartedTrace:
        return TraceDraft(labels={"env": "prod"}, tags={"env": "old", "owner": "ada"}).start()

    def test_a_tag_under_a_label_never_moves_it(self):
        trace = self._started()
        (fact,) = trace.metadata_facts
        assert dict(fact.labels.set_items)["env"] == "prod"
        assert dict(fact.labels.set_items)["owner"] == "ada"
        assert trace.label_map()["env"] == "prod"
        _labels_only_on_the_wire(trace.end())

    def test_removing_a_label_uncovers_the_tag_under_it(self):
        trace = self._started()
        trace.change_labels(remove=["env"])
        assert [fact.labels for fact in trace.metadata_facts[1:]] == [LabelsChange(set_items=(("env", "old"),))]
        _labels_only_on_the_wire(trace.end())

    def test_a_tag_on_an_sdk_key_is_not_sent(self):
        trace = TraceDraft(labels={"env": "prod"}, tags={"dspy.version": "spoofed"}).start()
        assert trace.label_map()["dspy.version"] == "3.4.1"
        _labels_only_on_the_wire(trace.end())


class TestTheCapsApplyAtSealing:
    @pytest.mark.parametrize("source", ["tags", "metadata"])
    def test_an_entry_that_cannot_be_a_label_warns_once(self, caplog: pytest.LogCaptureFixture, source: str):
        # The label map is all serve receives of a trace's tags and metadata, so an
        # entry that cannot be a label reaches serve nowhere, and the user hears about it.
        caplog.set_level(logging.WARNING, logger="cmpnd")
        long_key, eq_key, reserved = f"long-{uuid4()}", f"a=b-{uuid4()}", f"cmpnd.{uuid4()}"
        entries = {long_key: "x" * 300, eq_key: "v", reserved: "v", "optimization_phase": "metric", "short": "ok"}
        for _ in range(2):
            trace = TraceDraft(**{source: dict(entries)}).start()
            labels = _start_labels(trace)
            assert labels["short"] == "ok"
            assert not {long_key, eq_key, reserved, "optimization_phase"} & labels.keys()
            _labels_only_on_the_wire(trace.end())
        for key in (long_key, eq_key, reserved):
            assert sum(key in record.getMessage() for record in caplog.records) == 1, key
        # The legacy phase tag is the SDK's own, which the phase label replaces.
        assert not any("optimization_phase" in record.getMessage() for record in caplog.records)

    def test_a_non_string_entry_is_left_out(self):
        trace = TraceDraft(metadata={"count": 3, "ok": "v"})  # pyright: ignore[reportArgumentType]
        labels = _start_labels(trace)
        assert "count" not in labels
        assert labels["ok"] == "v"

    def test_a_tag_a_label_overrides_never_warns(self, caplog: pytest.LogCaptureFixture):
        caplog.set_level(logging.WARNING, logger="cmpnd")
        key = f"long-{uuid4()}"
        trace = TraceDraft(tags={key: "x" * 300}, labels={key: "short"})
        assert _start_labels(trace)[key] == "short"
        assert not any(key in record.getMessage() for record in caplog.records)

    def test_a_label_set_on_a_started_trace_past_a_cap_is_refused(self):
        trace = TraceDraft(labels={"short": "ok"}).start()
        with pytest.raises(ValueError, match="300 bytes"):
            trace.change_labels(set={"long": "x" * 300})
        assert len(trace.metadata_facts) == 1

    def test_a_draft_label_past_a_cap_warns_once(self, caplog: pytest.LogCaptureFixture):
        caplog.set_level(logging.WARNING, logger="cmpnd")
        key = f"long-{uuid4()}"
        for _ in range(2):
            trace = TraceDraft(labels={"short": "ok"})
            # User code changes the draft's labels past a cap.
            trace.labels[key] = "x" * 300
            labels = _start_labels(trace)
            assert key not in labels
            assert labels["short"] == "ok"
        assert sum(key in record.getMessage() for record in caplog.records) == 1

    def test_a_non_string_label_on_a_draft_is_skipped(self, caplog: pytest.LogCaptureFixture):
        caplog.set_level(logging.WARNING, logger="cmpnd")
        trace = TraceDraft(labels={"short": "ok"})
        trace.labels["count"] = 3  # pyright: ignore[reportArgumentType]
        trace.labels["mixed"] = ("a", 2)  # pyright: ignore[reportArgumentType]
        labels = _start_labels(trace)
        assert labels["short"] == "ok"
        assert "count" not in labels
        assert "mixed" not in labels
        assert any("count" in record.getMessage() for record in caplog.records)

    def test_past_128_keys_the_first_in_byte_order_stay(self):
        tags = {f"k{i:03d}": "v" for i in range(150)}
        labels = _start_labels(TraceDraft(tags=tags))
        assert len(labels) == 128
        # "cmpnd." and "dspy." sort before "k".
        assert sorted(labels)[:2] == ["cmpnd.sdk.version", "dspy.version"]
        assert sorted(labels)[-1] == "k125"

    def test_user_keys_never_evict_the_sdks_own(self):
        # "a…" sorts before "cmpnd." and "dspy.", so byte order alone would keep the
        # user's keys and drop the SDK's. The SDK's keys and the projects go in first.
        metadata = {f"a{i:03d}": "v" for i in range(140)}
        trace = TraceDraft(
            module_class="ReAct",
            optimization_phase="rollout",
            project_tags=["reports"],
            metadata=metadata,
        )
        labels = _start_labels(trace)
        assert len(labels) == 128
        assert {key: labels[key] for key in labels if not key.startswith("a")} == {
            "dspy.module_class": "ReAct",
            "dspy.version": "3.4.1",
            "cmpnd.sdk.version": "0.91.0",
            "cmpnd.optimization.phase": "rollout",
            "project": ["reports"],
        }
        # The user's keys fill the rest in byte order.
        assert sorted(key for key in labels if key.startswith("a")) == [f"a{i:03d}" for i in range(123)]

    def test_the_most_user_labels_and_every_sdk_key_fit_one_trace(self):
        # A user sets at most MAX_USER_KEYS labels; the headroom a trace keeps holds
        # the SDK's and the kernel's own keys beside them, so none is dropped.
        user = trace_labels.validate({f"a{i:03d}": "v" for i in range(trace_labels.MAX_USER_KEYS)})
        with context.trace_labels({trace_labels.JUDGES_COMPONENT: "predict"}):
            trace = TraceDraft(
                module_class="ReAct",
                optimization_phase="metric",
                project_tags=["reports"],
                labels={**user, **context.get_current_trace_labels()},
            )
        labels = _start_labels(trace)
        assert set(user) <= set(labels)
        assert {key: labels[key] for key in labels if key not in user} == {
            "dspy.module_class": "ReAct",
            "dspy.version": "3.4.1",
            "cmpnd.sdk.version": "0.91.0",
            "cmpnd.optimization.phase": "metric",
            "cmpnd.judges.component": "predict",
            "project": ["reports"],
        }

    def test_the_user_cap_leaves_the_headroom_for_the_platforms_keys(self):
        assert trace_labels.MAX_USER_KEYS == trace_labels.MAX_KEYS - trace_labels.PRODUCER_KEY_HEADROOM == 112


class TestTheCallback:
    @pytest.fixture(autouse=True)
    def _configured(self, configured: Any):
        yield

    def test_a_module_trace_carries_its_class_and_no_phase(self):
        _, exp = run(dspy.Predict("question -> answer"), _lm([{"answer": "4"}]), dspy.ChatAdapter(), question="2+2?")
        trace = exp.traces[0]
        labels = trace.labels
        assert labels["dspy.module_class"] == "Predict"
        assert "cmpnd.optimization.phase" not in labels

    def test_a_trace_of_an_optimization_run_is_a_rollout(self):
        def program() -> Any:
            context.set_current_optimization_run_id("op_0123456789Ab")
            try:
                return dspy.Predict("question -> answer")(question="2+2?")
            finally:
                context.set_current_optimization_run_id(None)

        _, exp = run(program, _lm([{"answer": "4"}]), dspy.ChatAdapter())
        trace = exp.traces[0]
        assert trace.labels["cmpnd.optimization.phase"] == "rollout"
        # A rollout has no legacy tag: SDKs before labels sent none.
        assert "optimization_phase" not in trace.labels

    def test_the_rollout_phase_from_context_labels_without_a_run(self):
        def program() -> Any:
            with context.optimization_phase("rollout"):
                return dspy.Predict("question -> answer")(question="2+2?")

        _, exp = run(program, _lm([{"answer": "4"}]), dspy.ChatAdapter())
        assert exp.traces[0].labels["cmpnd.optimization.phase"] == "rollout"
        assert "optimization_phase" not in exp.traces[0].labels

    @pytest.mark.parametrize("phase", ["metric", "reflection"])
    def test_a_phase_callback_labels_its_traces(self, phase: str):
        lm = _lm([{"answer": "yes"}])
        _, exp = run(lambda: lm("judge"), lm, dspy.ChatAdapter(), callback=make_callback(optimization_phase=phase))
        trace = exp.traces[0]
        assert trace.labels["cmpnd.optimization.phase"] == phase
        _labels_only_on_the_wire(trace)

    def test_context_labels_reach_module_and_standalone_traces(self):
        lm = _lm([{"verdict": "right"}, {"answer": "yes"}])
        grader = dspy.Predict("question -> verdict")

        def judge() -> None:
            with context.trace_labels({"cmpnd.judges.component": "answer"}):
                grader(question="2+2?")
                lm("judge directly")

        _, exp = run(judge, lm, dspy.ChatAdapter(), callback=make_callback(optimization_phase="metric"))
        assert len(exp.traces) == 2
        assert all(trace.labels["cmpnd.judges.component"] == "answer" for trace in exp.traces)

    def test_a_runs_labels_tags_and_metadata_fold_in_that_precedence(self):
        producer = json.dumps(
            {
                "metadata": {"shared": "from-metadata", "request": "r1", "cmpnd.x": "no"},
                "tags": {"shared": "from-tags", "both": "from-tags"},
                "labels": {"both": "from-labels", "teams": ["a", "b"], "bad": 3},
            }
        )
        with context.producer_context(producer):
            callback = make_callback(producer_context=json.loads(producer))
            _, exp = run(
                dspy.Predict("question -> answer"),
                _lm([{"answer": "4"}]),
                dspy.ChatAdapter(),
                callback=callback,
                question="2+2?",
            )
        labels = exp.traces[0].labels
        assert labels["request"] == "r1"
        assert labels["shared"] == "from-tags"
        assert labels["both"] == "from-labels"
        assert labels["teams"] == ("a", "b")
        assert "bad" not in labels
        assert "cmpnd.x" not in labels

    def test_a_runs_labels_never_set_a_reserved_key(self):
        # A run's labels are user labels, so the rule execute(labels=) applies holds here:
        # only the SDK and the kernel set cmpnd.* and dspy.* keys.
        producer = json.dumps(
            {"labels": {"cmpnd.optimization.phase": "metric", "dspy.module_class": "Fake", "env": "ci"}}
        )
        with context.producer_context(producer):
            callback = make_callback(producer_context=json.loads(producer))
            _, exp = run(
                dspy.Predict("question -> answer"),
                _lm([{"answer": "4"}]),
                dspy.ChatAdapter(),
                callback=callback,
                question="2+2?",
            )
        labels = exp.traces[0].labels
        assert labels["env"] == "ci"
        assert "cmpnd.optimization.phase" not in labels
        assert labels["dspy.module_class"] == "Predict"

    def test_a_clients_labels_reach_its_traces(self):
        """A client stamps its own labels, whatever the global config holds."""
        configure(api_key="test_key", labels={"env": "global"})
        with Client(api_key="test_key", endpoint="http://localhost:8000", labels={"env": "ci"}) as sdk:
            draft = TraceDraft()
            sdk._callback._stamp(draft)
        assert draft.start().label_map()["env"] == "ci"

    def test_a_reconfigure_changes_later_traces_only(self):
        configure(api_key="test_key", labels={"env": "one"})
        first = TraceDraft()
        with configuration._config_lock:
            assert configuration._config is not None
            configuration._config = dataclasses.replace(configuration._config, labels={"env": "two"})
        assert first.start().label_map()["env"] == "one"
        assert TraceDraft().start().label_map()["env"] == "two"


def test_an_unknown_context_phase_is_refused():
    with pytest.raises(ValueError, match="optimization phase"), context.optimization_phase("judging"):
        pass
