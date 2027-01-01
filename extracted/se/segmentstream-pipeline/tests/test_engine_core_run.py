"""The run state machine, driven by a test host that applies follow-ups and keeps the log."""

import json
from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from segmentstream.engine.core import (
    MAX_ERROR_CHARS,
    Asset,
    AttemptId,
    Backfill,
    CancelRequested,
    Check,
    DailyCalendar,
    Emit,
    Graph,
    Notify,
    Output,
    Plan,
    Reject,
    RetryPolicy,
    Run,
    RunAbandoned,
    RunCreated,
    RunFinished,
    RunState,
    Selection,
    StepCancelled,
    StepFailed,
    StepGaveUp,
    StepReady,
    StepRetryScheduled,
    StepStarted,
    StepState,
    StepSucceeded,
    event_from_dict,
    event_to_dict,
    plan,
    retry_jitter,
    snapshot_seq,
)
from segmentstream.engine.core._plan import step_id as step_id_of
from segmentstream.engine.core._run import DEADLINE_EXCEEDED_ERROR, ReplayError

RUN = "0f3a3b2e-5c2a-4a0e-9d6e-2a3a0f4d7b11"
T0 = datetime(2026, 10, 24, 12, 0, tzinfo=UTC)


def secs(n):
    return T0 + timedelta(seconds=n)


def att(step, n):
    return AttemptId(step, n)


def make_plan(deps, *, max_retries=3):
    """``deps`` maps asset key to upstream keys; every asset selected, unpartitioned."""
    graph = Graph(
        {
            key: Asset(key, "model", tuple(upstream), retry=RetryPolicy(max_retries))
            for key, upstream in deps.items()
        }
    )
    return plan(graph, Selection(tuple(deps)), now=T0)


def diamond(max_retries=3):
    """a, b roots; c <- a, b; d <- c."""
    return make_plan({"a": [], "b": [], "c": ["a", "b"], "d": ["c"]}, max_retries=max_retries)


def chain():
    return make_plan({"raw": [], "process": ["raw"]})


class Host:
    def __init__(self, plan):
        self.run, self.log = Run.new(RUN, plan)
        self.commands = []
        self.emitted = []

    def ingest(self, event):
        self.commands, self.emitted = [], []
        queue = [event]
        first = True
        while queue:
            event = queue.pop(0)
            commands = self.run.apply(event)
            if len(commands) == 1 and isinstance(commands[0], Reject):
                assert first, f"follow-up rejected: {commands[0]}"
                self.commands = commands
                return self
            for command in commands:
                assert not isinstance(command, Reject)
                if isinstance(command, Emit):
                    self.emitted.append(command.event)
                    queue.append(command.event)
                else:
                    self.commands.append(command)
            self.log.append(event)
            first = False
        return self

    def wake(self, now):
        events = self.run.due(now)
        for event in events:
            self.ingest(event)
        return events

    def start(self, step, n, at):
        return self.ingest(StepStarted(att(step, n), at))

    def succeed(self, step, n, at):
        return self.ingest(StepSucceeded(att(step, n), (Output(step, f"dev.{step}", 1),), at))

    def fail(self, step, n, retryable, at):
        return self.ingest(StepFailed(att(step, n), "boom", retryable, at))

    def run_step(self, step, n, at):
        return self.start(step, n, at).succeed(step, n, at)

    def state(self, step):
        return self.run.step(step).state

    def rejection(self):
        if len(self.commands) == 1 and isinstance(self.commands[0], Reject):
            return self.commands[0].rejection
        return None

    def assert_replays(self):
        assert Run.replay(RUN, self.log) == self.run
        assert self.run.seq == len(self.log)


def test_new_emits_created_and_root_ready():
    run, events = Run.new(RUN, diamond())
    assert isinstance(events[0], RunCreated)
    assert events[1:] == [StepReady("a"), StepReady("b")]
    assert run.seq == 3
    assert run.state == RunState.RUNNING
    assert run.ready() == ["a", "b"]
    assert run.step("c").state == StepState.PENDING
    assert run.step("a").attempt == 1
    assert run.next_wakeup() is None


def test_new_rejects_malformed_plan():
    with pytest.raises(Exception):
        Run.new(RUN, Plan((), ()))
    bad = Plan(chain().steps, (*chain().edges, *[type(chain().edges[0])("process", "raw")]))
    with pytest.raises(Exception):
        Run.new(RUN, bad)


def test_ready_only_when_all_upstream_succeeded():
    h = Host(diamond())
    h.run_step("a", 1, secs(1))
    assert h.state("c") == StepState.PENDING
    assert not any(isinstance(e, StepReady) for e in h.emitted)
    h.ingest(StepReady("c"))
    assert h.rejection().reason == "invalid_transition"
    h.run_step("b", 1, secs(2))
    assert h.emitted == [StepReady("c")]
    assert h.state("c") == StepState.READY
    assert h.run.ready() == ["c"]
    assert h.state("d") == StepState.PENDING
    h.assert_replays()


def test_run_succeeds_when_all_steps_succeed():
    h = Host(chain())
    h.start("raw", 1, secs(1))
    assert h.commands == []
    assert h.run.step("raw").started_at == secs(1)
    h.succeed("raw", 1, secs(2))
    assert h.emitted == [StepReady("process")]
    h.run_step("process", 1, secs(3))
    assert h.emitted == [RunFinished(RunState.SUCCEEDED, secs(3))]
    assert h.commands == [Notify(RunState.SUCCEEDED)]
    assert h.run.state == RunState.SUCCEEDED
    assert h.run.step("raw").outputs[0].table == "dev.raw"
    assert h.run.ready() == []
    assert h.run.due(secs(1000)) == []
    assert h.run.next_wakeup() is None
    h.assert_replays()


def test_retry_is_scheduled_with_backoff_and_becomes_ready():
    h = Host(chain())
    h.start("raw", 1, secs(0)).fail("raw", 1, True, secs(10))
    due = secs(10) + timedelta(seconds=RetryPolicy().delay(1, retry_jitter(RUN, att("raw", 1))))
    assert secs(10) <= due < secs(15)
    assert h.emitted == [StepRetryScheduled(att("raw", 2), due)]
    assert h.state("raw") == StepState.RETRYING
    assert h.run.step("raw").retry_at == due
    assert h.run.next_wakeup() == due
    assert h.run.ready() == []
    assert h.run.state == RunState.RUNNING
    assert h.wake(due - timedelta(seconds=1)) == []
    assert h.wake(due) == [StepReady("raw")]
    assert h.run.ready() == ["raw"]
    assert h.run.next_wakeup() is None
    h.start("raw", 3, due)
    assert h.rejection().reason == "future_attempt"
    h.start("raw", 1, due)
    assert h.rejection().reason == "stale_attempt" and h.rejection().benign
    h.run_step("raw", 2, due)
    assert h.state("raw") == StepState.SUCCEEDED
    assert h.state("process") == StepState.READY
    h.assert_replays()


def test_backoff_grows_between_retries():
    h = Host(chain())
    at = secs(0)
    for n in (1, 2, 3):
        h.start("raw", n, at).fail("raw", n, True, at)
        due = h.run.step("raw").retry_at
        expected = at + timedelta(seconds=RetryPolicy().delay(n, retry_jitter(RUN, att("raw", n))))
        assert due == expected
        assert due - at < timedelta(seconds=5 << (n - 1))
        h.wake(due)
        at = due
    h.assert_replays()


def test_gives_up_after_max_retries_and_fails_run():
    h = Host(diamond(1))
    h.start("a", 1, secs(0)).fail("a", 1, True, secs(1))
    at = h.run.step("a").retry_at
    h.wake(at)
    h.start("a", 2, at).fail("a", 2, True, at)
    assert h.emitted == [StepGaveUp(att("a", 2), at)]
    assert h.state("a") == StepState.FAILED
    status = h.run.step("a")
    assert (status.attempt, status.failures, status.error) == (2, 2, "boom")
    assert h.run.state == RunState.RUNNING
    assert h.run.ready() == ["b"]
    h.start("b", 1, at)
    assert h.run.state == RunState.RUNNING
    h.succeed("b", 1, at)
    assert h.run.state == RunState.FAILED
    assert h.emitted == [RunFinished(RunState.FAILED, at)]
    assert Notify(RunState.FAILED) in h.commands
    assert h.state("c") == StepState.PENDING
    assert h.state("d") == StepState.PENDING
    h.assert_replays()


def test_non_retryable_failure_gives_up_immediately():
    h = Host(chain())
    h.start("raw", 1, secs(0)).fail("raw", 1, False, secs(3))
    assert h.emitted == [StepGaveUp(att("raw", 1), secs(3)), RunFinished(RunState.FAILED, secs(3))]
    assert h.commands == [Notify(RunState.FAILED)]
    h.assert_replays()


def test_zero_retries_gives_up_on_retryable_failure():
    h = Host(diamond(0))
    h.start("a", 1, secs(0)).ingest(StepFailed(att("a", 1), DEADLINE_EXCEEDED_ERROR, True, secs(1)))
    assert h.state("a") == StepState.FAILED
    assert h.run.step("a").error == DEADLINE_EXCEEDED_ERROR


def test_a_lost_attempt_fails_from_ready_and_retries_under_the_policy():
    """A launched attempt that ended before recording its start fails like a started one."""
    h = Host(chain())
    h.ingest(StepFailed(att("raw", 1), "lost attempt: gone", True, secs(5)))
    status = h.run.step("raw")
    assert (status.state, status.attempt, status.failures) == (StepState.RETRYING, 2, 1)
    assert status.error == "lost attempt: gone" and status.started_at is None
    assert h.emitted == [StepRetryScheduled(att("raw", 2), status.retry_at)]
    assert status.retry_at is not None and status.retry_at > secs(5)
    # A second report of the same lost attempt is a stale one, refused benignly.
    h.ingest(StepFailed(att("raw", 1), "lost attempt: gone", True, secs(6)))
    assert h.rejection() is not None and h.rejection().benign
    h.wake(status.retry_at)
    h.run_step("raw", 2, status.retry_at)
    assert h.state("raw") == StepState.SUCCEEDED and h.state("process") == StepState.READY
    h.assert_replays()


def test_a_lost_attempt_past_its_retries_fails_the_run():
    h = Host(make_plan({"raw": []}, max_retries=0))
    h.ingest(StepFailed(att("raw", 1), "lost attempt: gone", True, secs(1)))
    assert h.state("raw") == StepState.FAILED and h.run.state == RunState.FAILED
    assert h.run.step("raw").error == "lost attempt: gone"
    # A report after the outcome changes nothing: the attempt is no longer in flight.
    h.ingest(StepFailed(att("raw", 1), "lost attempt: again", True, secs(2)))
    assert h.rejection().reason == "invalid_transition"
    h.assert_replays()


def test_an_abandoned_run_fails_its_running_steps_and_cancels_the_rest():
    h = Host(diamond())
    h.start("a", 1, secs(0)).succeed("a", 1, secs(1)).start("b", 1, secs(1))
    h.ingest(RunAbandoned("coordinator gave up: boom", secs(2)))
    assert h.run.state == RunState.FAILED and h.run.error == "coordinator gave up: boom"
    states = {step: h.state(step) for step in ("a", "b", "c", "d")}
    assert states == {
        "a": StepState.SUCCEEDED,
        "b": StepState.FAILED,
        "c": StepState.CANCELLED,
        "d": StepState.CANCELLED,
    }
    assert h.run.step("b").error == "coordinator gave up: boom"
    assert h.emitted == [
        StepGaveUp(att("b", 1), secs(2)),
        StepCancelled("c", secs(2)),
        StepCancelled("d", secs(2)),
        RunFinished(RunState.FAILED, secs(2)),
    ]
    assert h.commands == [Notify(RunState.FAILED)]
    h.assert_replays()
    for event in h.log:
        assert event_from_dict(event_to_dict(event)) == event
    # An ended run is not abandoned again; a late outcome of the failed step changes nothing.
    h.ingest(RunAbandoned("again", secs(3)))
    assert h.rejection().reason == "invalid_transition"
    h.ingest(StepSucceeded(att("b", 1), (), secs(3)))
    assert h.rejection() is not None and h.run.state == RunState.FAILED


def test_refuses_invalid_events_without_changing_state():
    h = Host(chain())
    before = Run.replay(RUN, h.log)
    cases = [
        RunCreated(chain()),
        StepSucceeded(att("raw", 1), (), secs(0)),
        StepFailed(att("process", 1), "x", True, secs(0)),
        StepStarted(att("process", 1), secs(0)),
        StepStarted(att("nope", 1), secs(0)),
        StepReady("nope"),
        StepGaveUp(att("raw", 1), secs(0)),
        StepRetryScheduled(att("raw", 1), secs(0)),
        StepCancelled("raw", secs(0)),
        RunFinished(RunState.SUCCEEDED, secs(0)),
        StepStarted(att("raw", 7), secs(0)),
    ]
    for event in cases:
        commands = h.run.apply(event)
        assert len(commands) == 1 and isinstance(commands[0], Reject), event
        assert h.run == before
    assert h.run.apply(cases[0])[0].rejection.reason == "already_created"
    assert h.run.apply(cases[4])[0].rejection.reason == "unknown_step"
    assert h.run.apply(cases[-1])[0].rejection.reason == "future_attempt"
    h.start("raw", 1, secs(0))
    h.start("raw", 1, secs(1))
    assert h.rejection().reason == "invalid_transition"


def test_replay_requires_run_created_first():
    with pytest.raises(ReplayError) as error:
        Run.replay(RUN, [StepReady("raw")])
    assert error.value.index == 0
    assert error.value.rejection.reason == "not_created"
    assert Run.replay(RUN, []).seq == 0
    assert Run.replay(RUN, []).ready() == []


def test_follow_up_events_only_advance_seq():
    h = Host(chain())
    seq = h.run.seq
    snapshot = Run.replay(RUN, h.log)
    assert h.run.apply(StepReady("raw")) == []
    assert h.run.seq == seq + 1
    assert h.run.steps == snapshot.steps


def test_events_serialize_and_deserialize():
    h = Host(diamond())
    h.start("a", 1, secs(0)).fail("a", 1, True, secs(1))
    h.ingest(CancelRequested(secs(2)))
    for event in h.log:
        assert event_from_dict(event_to_dict(event)) == event
    assert event_to_dict(StepReady("a")) == {"type": "step_ready", "step": "a"}
    assert event_to_dict(StepSucceeded(att("a", 1), (Output("a", "dev.a", 3),), secs(0))) == {
        "type": "step_succeeded",
        "attempt": {"step": "a", "attempt": 1},
        "outputs": [{"name": "a", "table": "dev.a", "rows": 3}],
        "at": "2026-10-24T12:00:00+00:00",
    }
    for bad in (
        {},
        {"type": "nope"},
        {"type": "step_ready"},
        {"type": "step_started", "attempt": {"step": "a"}, "at": "2026-10-24T12:00:00+00:00"},
        {
            "type": "step_started",
            "attempt": {"step": "a", "attempt": 1},
            "at": "2026-10-24T12:00:00",
        },
        {
            "type": "step_failed",
            "attempt": {"step": "a", "attempt": 1},
            "error": "x",
            "retryable": "yes",
            "at": "2026-10-24T12:00:00+00:00",
        },
        {"type": "run_finished", "state": "done", "at": "2026-10-24T12:00:00+00:00"},
        {"type": "run_created", "plan": {"steps": [], "edges": []}},
        {
            "type": "step_succeeded",
            "attempt": {"step": "a", "attempt": 1},
            "outputs": [{"name": "a"}],
            "at": "2026-10-24T12:00:00+00:00",
        },
    ):
        with pytest.raises(ValueError):
            event_from_dict(bad)


def test_jitter_is_deterministic_and_in_range():
    a = retry_jitter(RUN, att("raw", 1))
    assert a == retry_jitter(RUN, att("raw", 1))
    assert a != retry_jitter(RUN, att("raw", 2))
    assert a != retry_jitter("another-run", att("raw", 1))
    for n in range(1000):
        assert 0.0 <= retry_jitter(f"run-{n}", att("x", 1)) < 1.0


def test_extreme_timestamps_do_not_raise():
    h = Host(chain())
    maximum = datetime.max.replace(tzinfo=UTC)
    h.start("raw", 1, maximum)
    h.fail("raw", 1, True, maximum)
    assert h.state("raw") == StepState.RETRYING
    assert h.run.step("raw").retry_at == maximum
    h.wake(maximum)
    assert h.state("raw") == StepState.READY


def test_retry_policy_bounds():
    policy = RetryPolicy()
    assert (
        policy.cap(1) == 5 and policy.cap(2) == 10 and policy.cap(7) == 300 and policy.cap(0) == 5
    )
    assert policy.cap(10_000) == 300
    assert policy.delay(2, 0.0) == 0 and policy.delay(2, 0.5) == 5 and policy.delay(2, 7.0) == 10
    assert policy.delay(2, float("nan")) == 0 and policy.delay(2, -1.0) == 0
    assert RetryPolicy.from_dict(policy.to_dict()) == policy
    for bad in ({"maxRetries": -1}, {"maxRetries": "3"}, {"baseSeconds": "5"}):
        with pytest.raises(ValueError):
            RetryPolicy.from_dict(bad)


# ---- cancellation ----------------------------------------------------------------------------


def test_cancel_stops_everything_not_running():
    h = Host(diamond())
    h.start("a", 1, secs(0)).fail("a", 1, True, secs(1))
    h.start("b", 1, secs(1))
    h.ingest(CancelRequested(secs(2)))
    assert h.emitted == [
        StepCancelled("a", secs(2)),
        StepCancelled("c", secs(2)),
        StepCancelled("d", secs(2)),
    ]
    assert h.run.state == RunState.CANCELLING
    assert h.state("a") == StepState.CANCELLED
    assert h.run.step("a").retry_at is None
    assert h.state("b") == StepState.RUNNING
    assert h.run.ready() == []
    assert h.run.next_wakeup() is None
    assert h.run.due(secs(1000)) == []
    h.ingest(CancelRequested(secs(3)))
    assert h.rejection().reason == "invalid_transition"
    h.succeed("b", 1, secs(4))
    assert h.emitted == [RunFinished(RunState.CANCELLED, secs(4))]
    assert h.commands == [Notify(RunState.CANCELLED)]
    assert h.run.state == RunState.CANCELLED
    assert h.state("b") == StepState.SUCCEEDED
    h.start("a", 2, secs(5))
    assert h.rejection() is not None
    h.assert_replays()


def test_cancel_with_nothing_running_finishes_at_once():
    h = Host(chain())
    h.ingest(CancelRequested(secs(0)))
    assert h.emitted == [
        StepCancelled("process", secs(0)),
        StepCancelled("raw", secs(0)),
        RunFinished(RunState.CANCELLED, secs(0)),
    ]
    assert h.run.state == RunState.CANCELLED
    h.ingest(CancelRequested(secs(1)))
    assert h.rejection() is not None
    h.assert_replays()


def test_an_attempt_the_cancellation_stopped_cancels_its_step_and_the_run():
    """A step of several legs is stopped by its run's cancellation at a leg boundary: its
    attempt fails for good, its step is cancelled, and a run with nothing else to cancel ends
    cancelled. Outside a cancellation the same event is a failure that is not retried."""
    h = Host(make_plan({"raw": []}))
    h.start("raw", 1, secs(0))
    h.ingest(CancelRequested(secs(1)))
    assert h.run.state == RunState.CANCELLING and h.emitted == []
    h.ingest(StepFailed(att("raw", 1), "attempt cancelled", False, secs(2), cancelled=True))
    assert h.emitted == [
        StepCancelled("raw", secs(2)),
        RunFinished(RunState.CANCELLED, secs(2)),
    ]
    assert h.state("raw") == StepState.CANCELLED and h.run.state == RunState.CANCELLED
    assert (h.run.step("raw").error, h.run.step("raw").failures) == ("attempt cancelled", 1)
    h.assert_replays()

    alone = Host(chain())
    alone.ingest(StepStarted(att("raw", 1), secs(0)))
    alone.ingest(StepFailed(att("raw", 1), "attempt cancelled", True, secs(1), cancelled=True))
    assert alone.state("raw") == StepState.RETRYING, "only a cancellation makes it one"


def test_a_cancellation_stop_serializes_only_when_set():
    stop = StepFailed(att("a", 1), "attempt cancelled", False, secs(0), cancelled=True)
    assert event_to_dict(stop)["cancelled"] is True
    assert event_from_dict(event_to_dict(stop)) == stop
    plain = StepFailed(att("a", 1), "boom", True, secs(0))
    assert "cancelled" not in event_to_dict(plain)
    assert event_from_dict(event_to_dict(plain)) == plain
    with pytest.raises(ValueError):
        event_from_dict({**event_to_dict(stop), "cancelled": "yes"})


def test_failure_while_cancelling_is_not_retried():
    h = Host(chain())
    h.start("raw", 1, secs(0))
    h.ingest(CancelRequested(secs(1)))
    h.fail("raw", 1, True, secs(2))
    assert h.emitted == [
        StepGaveUp(att("raw", 1), secs(2)),
        RunFinished(RunState.CANCELLED, secs(2)),
    ]
    assert h.state("raw") == StepState.FAILED
    h.assert_replays()


# ---- snapshots ------------------------------------------------------------------------------


def snapshot_json(run: Run) -> str:
    return json.dumps(run.snapshot(), sort_keys=True)


def test_a_snapshot_round_trips_every_field_through_json():
    h = Host(diamond(max_retries=2))
    h.start("a", 1, secs(1))
    h.succeed("a", 1, secs(2))
    h.start("b", 1, secs(3))
    h.fail("b", 1, True, secs(4))  # retrying, with a retry time, an error and a failure
    h.wake(secs(10_000))
    h.ingest(
        StepStarted(att("b", 2), datetime(2026, 10, 24, 15, 0, tzinfo=timezone(timedelta(hours=3))))
    )
    stored = json.loads(snapshot_json(h.run))
    assert snapshot_seq(stored) == h.run.seq == len(h.log)
    resumed = Run.resume(RUN, h.log[0], stored, [])
    assert resumed == h.run and snapshot_json(resumed) == snapshot_json(h.run)
    assert resumed.steps["a"].outputs == (Output("a", "dev.a", 1),)
    assert (resumed.steps["b"].attempt, resumed.steps["b"].failures) == (2, 1)
    assert resumed.steps["b"].started_at.utcoffset() == timedelta(hours=3)
    assert list(resumed.steps) == list(h.run.steps), "steps keep the plan's order"
    # Folding the rest of the log onto an earlier snapshot reaches the same run.
    earlier = json.loads(snapshot_json(Run.replay(RUN, h.log[:3])))
    assert Run.resume(RUN, h.log[0], earlier, h.log[3:]) == h.run


def test_a_snapshot_says_nothing_about_the_plan_and_defaults_stay_out():
    run, _ = Run.new(RUN, chain())
    value = run.snapshot()
    assert set(value) == {"version", "seq", "state", "error", "steps"}
    assert value["steps"] == {"process": {"state": "pending"}, "raw": {"state": "ready"}}


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.pop("steps"),
        lambda s: s["steps"].pop("raw"),
        lambda s: s["steps"].update(other=s["steps"].pop("raw")),
        lambda s: s["steps"]["raw"].update(state="sleeping"),
        lambda s: s["steps"]["raw"].update(attempt=0),
        lambda s: s["steps"]["raw"].update(started_at="2026-10-24T12:00:00"),
        lambda s: s.update(state="paused"),
        lambda s: s.update(seq="2"),
        lambda s: s.update(version=2),
    ],
)
def test_a_snapshot_that_does_not_describe_a_run_of_the_plan_is_refused(change):
    run, log = Run.new(RUN, chain())
    value = json.loads(snapshot_json(run))
    change(value)
    with pytest.raises(ValueError, match="Invalid run snapshot"):
        Run.resume(RUN, log[0], value, [])


def test_only_a_snapshot_of_this_version_gives_a_seq_to_resume_from():
    run, _ = Run.new(RUN, chain())
    assert snapshot_seq(run.snapshot()) == run.seq
    assert snapshot_seq({**run.snapshot(), "version": 2}) is None
    assert snapshot_seq({**run.snapshot(), "seq": 0}) is None
    assert snapshot_seq(None) is None and snapshot_seq([1]) is None


def test_a_tail_the_snapshot_cannot_take_fails_as_replay_does():
    h = Host(chain())
    stored = h.run.snapshot()
    with pytest.raises(ReplayError) as raised:
        Run.resume(RUN, h.log[0], stored, [StepSucceeded(att("raw", 1), (), secs(1))])
    assert raised.value.index == h.run.seq


def test_the_plan_index_answers_as_a_scan_of_the_plan_would():
    calendar = DailyCalendar(date(2026, 1, 1))
    graph = Graph(
        {
            "a": Asset("a", "ingestion", calendar=calendar),
            "b": Asset("b", "ingestion", calendar=calendar, backfill=Backfill(2)),
            "c": Asset("c", "model", ("a", "b"), calendar=calendar),
            "d": Asset("d", "model", ("c",), calendar=calendar, backfill=Backfill(None)),
        },
        checks=(Check("a", "fresh"), Check("c", "rows"), Check("c", "unique")),
    )
    built = plan(graph, Selection(("a", "b", "c", "d"), date(2026, 1, 1), date(2026, 1, 5)), now=T0)

    def upstream(step_id):
        step = next(s for s in built.steps if s.id == step_id)
        if step.check is not None:
            return (step_id_of(step.asset, step.keys),)
        assets = {edge.src for edge in built.edges if edge.dst == step.asset}
        return tuple(s.id for s in built.steps if s.asset in assets and s.check is None)

    def downstream(step_id):
        step = next(s for s in built.steps if s.id == step_id)
        if step.check is not None:
            return ()
        assets = {edge.dst for edge in built.edges if edge.src == step.asset}
        return tuple(
            s.id
            for s in built.steps
            if (s.asset in assets and s.check is None)
            or (s.check is not None and s.asset == step.asset and s.keys == step.keys)
        )

    assert any(step.check for step in built.steps) and len(built.steps) > 20
    for step in built.steps:
        assert built.step(step.id) is step
        assert built.upstream(step.id) == upstream(step.id), step.id
        assert built.downstream(step.id) == downstream(step.id), step.id
    assert built.step("missing") is None and built.upstream("missing") == ()
    assert built.downstream("missing") == ()


def test_an_event_carries_at_most_the_bound_of_free_text_however_it_is_made():
    """Review of #1148: unbounded errors made a wide run's snapshot outgrow what Postgres stores."""
    long = "e" * (MAX_ERROR_CHARS * 3)
    failed = StepFailed(att("raw", 1), long, True, secs(1))
    abandoned = RunAbandoned(long, secs(2))
    assert failed.error == long[:MAX_ERROR_CHARS] and abandoned.reason == long[:MAX_ERROR_CHARS]
    assert StepFailed(att("raw", 1), "short", True, secs(1)).error == "short"
    # A log written before the bound reads back cut to it, so a replay of it and a snapshot of
    # the replay agree, and neither carries more than the bound.
    h = Host(chain())
    h.start("raw", 1, secs(0))
    written = [event_to_dict(event) for event in h.log]
    written.append({**event_to_dict(failed), "error": long})
    written.append({**event_to_dict(abandoned), "reason": long})
    log = [event_from_dict(value) for value in written]
    whole = Run.replay(RUN, log)
    assert whole.steps["raw"].error == long[:MAX_ERROR_CHARS] == whole.error
    stored = json.loads(snapshot_json(Run.replay(RUN, log[:2])))
    assert Run.resume(RUN, log[0], stored, log[2:]) == whole
    assert len(snapshot_json(whole)) < 3 * MAX_ERROR_CHARS
