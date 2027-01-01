"""Property tests: invariants of the run state machine and robustness of the planner."""

import json
from datetime import UTC, datetime, timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from segmentstream.engine.core import (
    MAX_CHECK_DESCRIPTION_CHARS,
    MAX_CHECK_METADATA_BYTES,
    Asset,
    AttemptId,
    CancelRequested,
    CheckResult,
    DictIndex,
    Emit,
    Graph,
    GraphError,
    Notify,
    PlanError,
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
    graph_from_manifest,
    plan,
    snapshot_seq,
)

RUN = "7c8b2d1e-0000-4000-8000-000000000007"
NAMES = ["a", "b", "c", "d", "e", "f"]
T0 = datetime(2026, 10, 24, 0, 0, tzinfo=UTC)


def t(seconds):
    return T0 + timedelta(seconds=seconds)


@st.composite
def plans(draw):
    """A random DAG of unpartitioned assets: edges only from lower to higher index.

    Some edges allow failure (``s.AllowFailure``); every table is held, so each one that the
    downstream asset allows is a tolerant edge of the plan.
    """
    n = draw(st.integers(1, 6))
    bits = draw(st.lists(st.booleans(), min_size=n * n, max_size=n * n))
    tolerance = draw(st.lists(st.booleans(), min_size=n * n, max_size=n * n))
    retries = draw(st.lists(st.integers(0, 3), min_size=n, max_size=n))
    assets = {}
    for j in range(n):
        deps = tuple(NAMES[i] for i in range(j) if bits[i * n + j])
        tolerated = frozenset(
            NAMES[i] for i in range(j) if bits[i * n + j] and tolerance[i * n + j]
        )
        assets[NAMES[j]] = Asset(
            NAMES[j], "model", deps, retry=RetryPolicy(retries[j]), allow_failure=tolerated
        )
    held = DictIndex(frozenset(NAMES))
    return plan(Graph(assets), Selection(tuple(NAMES[:n])), now=T0, index=held)


def ingest(run, log, event):
    """Applies ``event`` and its follow-ups, persisting accepted ones; False if refused."""
    queue = [event]
    first = True
    while queue:
        event = queue.pop(0)
        before = Run.replay(RUN, log)
        commands = run.apply(event)
        if len(commands) == 1 and isinstance(commands[0], Reject):
            assert first, f"a follow-up event was refused: {event}"
            assert run == before, "a refused event changed the run"
            return False
        for command in commands:
            if isinstance(command, Emit):
                queue.append(command.event)
            elif isinstance(command, Notify):
                assert command.state.terminal
            else:
                raise AssertionError(f"Reject mixed with other commands: {command}")
        log.append(event)
        first = False
    return True


def upstream_ok(run, step_id):
    """The ready rule, restated apart from the run: every upstream succeeded, or ended where
    ``step_id`` allows its failure."""
    tolerated = run.plan.tolerated(step_id)
    return all(
        run.steps[u].state == StepState.SUCCEEDED or (u in tolerated and ended(run, u))
        for u in run.plan.upstream(step_id)
    )


def ended(run, step_id):
    state = run.steps[step_id].state
    if state in (StepState.SUCCEEDED, StepState.FAILED, StepState.CANCELLED):
        return True
    return state == StepState.PENDING and blocked(run, step_id)


def blocked(run, step_id):
    """Pending and unable to start: a needed upstream failed, was cancelled, or is blocked."""
    tolerated = run.plan.tolerated(step_id)
    return any(
        run.steps[u].state in (StepState.FAILED, StepState.CANCELLED)
        or (run.steps[u].state == StepState.PENDING and blocked(run, u))
        for u in run.plan.upstream(step_id)
        if u not in tolerated
    )


def check_invariants(run):
    in_flight = any(status.state.in_flight for status in run.steps.values())
    for step_id, status in run.steps.items():
        ok = upstream_ok(run, step_id)
        if status.state in (
            StepState.READY,
            StepState.RUNNING,
            StepState.SUCCEEDED,
            StepState.FAILED,
            StepState.RETRYING,
        ):
            assert ok, f"{step_id} is {status.state} with unfinished upstream"
        elif status.state == StepState.PENDING and run.state == RunState.RUNNING:
            # Once a step's upstream allow it to start, it is never left Pending.
            assert not ok, f"{step_id} is Pending although its upstream let it start"
        assert status.attempt >= 1
        assert status.failures <= run.plan.step(step_id).retry.max_retries + 1
        assert (status.state == StepState.RETRYING) == (status.retry_at is not None)
    ready = [step_id for step_id, status in run.steps.items() if status.state == StepState.READY]
    if run.state == RunState.RUNNING:
        assert run.ready() == ready
        assert in_flight, "running with nothing in flight"
        assert (run.next_wakeup() is not None) == any(
            status.state == StepState.RETRYING for status in run.steps.values()
        )
    elif run.state == RunState.CANCELLING:
        assert any(status.state == StepState.RUNNING for status in run.steps.values())
        assert not ready and run.ready() == [] and run.next_wakeup() is None
    else:
        assert not in_flight, "finished with steps in flight"
        assert run.ready() == [] and run.next_wakeup() is None
    if run.state == RunState.SUCCEEDED:
        assert all(status.state == StepState.SUCCEEDED for status in run.steps.values())
    if run.state == RunState.CANCELLED:
        assert any(status.state == StepState.CANCELLED for status in run.steps.values())


def valid_move(run, now, pick, log):
    """One move of a well-behaved service, chosen by ``pick`` among the enabled ones."""
    options = []
    for step_id, status in run.steps.items():
        attempt = AttemptId(step_id, status.attempt)
        if status.state == StepState.READY:
            options.append(StepStarted(attempt, t(now)))
            if pick % 5 == 0:
                options.append(StepFailed(attempt, "lost attempt", True, t(now)))  # never started
        elif status.state == StepState.RUNNING:
            options.append(StepSucceeded(attempt, (), t(now)))
            # A check's answer rides on its success, passed or not, and changes no state.
            answer = CheckResult(pick % 2 == 0, "WARN" if pick % 3 else "ERROR", str(pick))
            options.append(StepSucceeded(attempt, (), t(now), answer))
            options.append(StepFailed(attempt, "boom", pick % 3 != 0, t(now)))
            if run.state == RunState.CANCELLING:
                # Stopped at a leg boundary by the cancellation.
                options.append(StepFailed(attempt, "attempt cancelled", False, t(now), True))
    if log:
        options.append(log[pick % len(log)])  # a late or duplicate delivery
    if pick % 17 == 0:
        options.append(CancelRequested(t(now)))
    if pick % 23 == 0:
        options.append(RunAbandoned("coordinator gave up", t(now)))
    options.append("wake")
    return options[pick % len(options)]


def drive(run, log, now, picks):
    for pick in picks:
        move = valid_move(run, now, pick, log)
        if move == "wake":
            now += pick % 90
            for event in run.due(t(now)):
                ingest(run, log, event)
                check_invariants(run)
        else:
            ingest(run, log, move)
            check_invariants(run)
    return now


def finish(run, log, now):
    """Finishes running steps, starts whatever is ready, jumps time to the next wakeup."""
    for _ in range(500):
        if run.state.terminal:
            return
        running = [s for s, status in run.steps.items() if status.state == StepState.RUNNING]
        ready = run.ready()
        if running:
            attempt = AttemptId(running[0], run.steps[running[0]].attempt)
            assert ingest(run, log, StepSucceeded(attempt, (), t(now)))
        elif ready:
            attempt = AttemptId(ready[0], run.steps[ready[0]].attempt)
            assert ingest(run, log, StepStarted(attempt, t(now)))
        else:
            wakeup = run.next_wakeup()
            assert wakeup is not None, "running with nothing ready must have a wakeup"
            now = max(now, int((wakeup - T0).total_seconds()) + 1)
            for event in run.due(t(now)):
                ingest(run, log, event)
        check_invariants(run)
    raise AssertionError("the run did not finish")


@settings(max_examples=300, deadline=None)
@given(plans(), st.lists(st.integers(0, 2**32 - 1), max_size=80))
def test_valid_sequences_keep_invariants(plan_, picks):
    run, log = Run.new(RUN, plan_)
    check_invariants(run)
    now = drive(run, log, 0, picks)
    assert Run.replay(RUN, log) == run
    assert run.seq == len(log)
    finish(run, log, now)
    assert run.state.terminal
    assert Run.replay(RUN, log) == run


@settings(max_examples=300, deadline=None)
@given(plans(), st.lists(st.integers(0, 2**32 - 1), max_size=80), st.booleans(), st.data())
def test_a_snapshot_and_the_events_after_it_fold_to_the_whole_log(plan_, picks, done, data):
    """Wherever the ledger last wrote a snapshot, it and the log's tail are the whole log."""
    run, log = Run.new(RUN, plan_)
    now = drive(run, log, 0, picks)
    if done:
        finish(run, log, now)
    whole = Run.replay(RUN, log)
    # The log as the ledger stores it reads back as the same events.
    stored = [event_from_dict(json.loads(json.dumps(event_to_dict(event)))) for event in log]
    assert stored == log and Run.replay(RUN, stored) == whole
    splits = data.draw(st.lists(st.integers(1, len(log)), min_size=1, max_size=12))
    for split in {*splits, 1, len(log)}:
        stored = json.loads(json.dumps(Run.replay(RUN, log[:split]).snapshot()))
        assert snapshot_seq(stored) == split
        resumed = Run.resume(RUN, log[0], stored, log[split:])
        assert resumed == whole == run
        assert json.dumps(resumed.snapshot(), sort_keys=True) == json.dumps(
            run.snapshot(), sort_keys=True
        )


#: Plain JSON values a check's metadata may hold, nested a little.
json_values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False) | st.text(max_size=8),
    lambda inner: (
        st.lists(inner, max_size=3) | st.dictionaries(st.text(max_size=4), inner, max_size=3)
    ),
    max_leaves=8,
)


def check_results():
    return st.builds(
        CheckResult,
        st.booleans(),
        st.sampled_from([None, "ERROR", "WARN"]),
        st.none() | st.text(max_size=40),
        st.dictionaries(st.text(max_size=6), json_values, max_size=4),
        st.booleans(),
    )


@settings(max_examples=300, deadline=None)
@given(
    check_results(),
    st.integers(0, 3 * MAX_CHECK_METADATA_BYTES),
    st.integers(0, 2 * MAX_CHECK_DESCRIPTION_CHARS),
)
def test_check_results_stay_bounded_and_read_back_as_written(result, padding, length):
    """Whatever a check answers, its result fits its bounds, says when it was cut, and the log's
    copy reads back equal."""
    padded = CheckResult(
        result.passed,
        result.severity,
        "d" * length,
        {**result.metadata, "~pad": "p" * padding},
        result.truncated,
    )
    for value in (result, padded):
        assert len(value.description or "") <= MAX_CHECK_DESCRIPTION_CHARS
        size = len(
            json.dumps(
                dict(value.metadata), separators=(",", ":"), sort_keys=True, ensure_ascii=False
            ).encode()
        )
        assert size <= MAX_CHECK_METADATA_BYTES
        assert CheckResult.from_dict(json.loads(json.dumps(value.to_dict()))) == value
        # Kept entries are a prefix of the asked ones in name order.
        asked = sorted({*result.metadata, *({"~pad"} if value is padded else set())})
        assert list(sorted(value.metadata)) == asked[: len(value.metadata)]
    dropped = len(padded.metadata) < len({*result.metadata, "~pad"})
    cut = length > MAX_CHECK_DESCRIPTION_CHARS or dropped
    assert padded.truncated == (result.truncated or cut)


def events():
    step = st.sampled_from(["a", "b", "c", "f", "zz"])
    attempt = st.builds(AttemptId, step, st.integers(0, 3))
    at = st.integers(-5, 400).map(t)
    state = st.sampled_from(list(RunState))
    return st.one_of(
        plans().map(RunCreated),
        step.map(StepReady),
        st.builds(StepStarted, attempt, at),
        st.builds(StepSucceeded, attempt, st.just(()), at, st.none() | check_results()),
        st.builds(StepFailed, attempt, st.just("x"), st.booleans(), at, st.booleans()),
        st.builds(StepRetryScheduled, attempt, at),
        st.builds(StepGaveUp, attempt, at),
        st.builds(CancelRequested, at),
        st.builds(StepCancelled, step, at),
        st.builds(RunAbandoned, st.just("gave up"), at),
        st.builds(RunFinished, state, at),
    )


@settings(max_examples=300, deadline=None)
@given(plans(), st.booleans(), st.lists(events(), max_size=120))
def test_arbitrary_events_never_raise(plan_, created, events_):
    if created:
        run, log = Run.new(RUN, plan_)
    else:
        run, log = Run.replay(RUN, []), []
    for event in events_:
        ingest(run, log, event)
        if run.seq > 0:
            check_invariants(run)
        run.due(t(200))
        run.ready()
    assert Run.replay(RUN, log) == run


@given(st.integers(0, 64), st.one_of(st.floats(-1.0, 2.0), st.just(float("nan"))))
def test_retry_delay_within_cap(retry, jitter):
    policy = RetryPolicy()
    delay = policy.delay(retry, jitter)
    assert 0 <= delay <= policy.cap(retry) <= policy.max_delay_seconds


# ---- planner robustness ------------------------------------------------------------------------

keys = st.one_of(
    st.sampled_from(["a", "b", "c", "bronze/x", "silver/x"]),
    st.text(min_size=0, max_size=12),
    st.integers(),
    st.none(),
)
partitioning = st.one_of(
    st.just({"type": "unpartitioned"}),
    st.fixed_dictionaries(
        {
            "type": st.just("daily"),
            "startDate": st.sampled_from(["2026-01-01", "2026-13-01", "x", 1]),
        },
        optional={
            "endDate": st.sampled_from(["2026-02-01", "2025-01-01", None, 3]),
            "timezone": st.sampled_from(["UTC", "Europe/London", "Nowhere", 5]),
            "endOffset": st.sampled_from([0, 1, -1, "1", 1000]),
        },
    ),
    st.text(max_size=5),
    st.none(),
)
asset_entries = st.fixed_dictionaries(
    {
        "key": keys,
        "kind": st.sampled_from(["ingestion", "model", "destination", "external_table", 7]),
    },
    optional={
        "dependencies": st.lists(keys, max_size=3),
        "allPartitionDependencies": st.lists(keys, max_size=2),
        "partitioning": partitioning,
        "backfillPolicy": st.sampled_from(
            [
                {"type": "multiRun", "maxPartitionsPerRun": 7},
                {"type": "singleRun"},
                {"type": "x"},
                3,
            ]
        ),
        "pool": st.sampled_from(["p", "Bad Pool", 1, None]),
    },
)
manifests = st.fixed_dictionaries(
    {"version": st.sampled_from([14, 12, 11, "14", None])},
    optional={
        "assets": st.one_of(st.lists(asset_entries, max_size=6), st.text(max_size=3), st.none()),
        "assetChecks": st.lists(
            st.fixed_dictionaries({"assetKey": keys, "name": keys}), max_size=3
        ),
        "jobs": st.lists(
            st.fixed_dictionaries({"name": keys, "assetKeys": st.lists(keys, max_size=3)}),
            max_size=2,
        ),
        "poolLimits": st.one_of(
            st.dictionaries(st.text(max_size=3), st.integers(-1, 3)), st.lists(st.none())
        ),
    },
)


@settings(max_examples=400, deadline=None)
@given(manifests, st.lists(keys, max_size=4), st.booleans())
def test_hostile_manifests_never_raise_other_errors(manifest, selection, with_range):
    try:
        graph = graph_from_manifest(manifest)
    except GraphError:
        return
    try:
        assets = tuple(key for key in selection if isinstance(key, str))
        chosen = Selection(
            assets, *(T0.date() - timedelta(days=30), T0.date()) if with_range else ()
        )
        result = plan(graph, chosen, now=T0)
    except PlanError:
        return
    except ValueError as error:
        assert "assets must be" in str(error) or "start and end" in str(error)
        return
    run, log = Run.new(RUN, result)
    assert Run.replay(RUN, log) == run


#: Text with every code point, lone surrogates and NUL included.
any_text = st.text(st.characters(codec=None, exclude_categories=()), max_size=12)
hostile_values = st.recursive(
    st.none()
    | st.booleans()
    | st.integers()
    | st.just(5000).map(lambda digits: 10**digits)
    | st.floats()
    | any_text
    | st.binary(max_size=4)
    | st.builds(object),
    lambda inner: (
        st.lists(inner, max_size=3)
        | st.tuples(inner, inner)
        | st.dictionaries(st.one_of(any_text, st.integers(), st.none()), inner, max_size=3)
    ),
    max_leaves=12,
)


@settings(max_examples=400, deadline=None)
@given(
    st.dictionaries(st.one_of(any_text, st.integers(), st.floats()), hostile_values, max_size=5),
    st.one_of(st.none(), any_text, st.integers(), st.binary(max_size=4)),
)
def test_making_a_check_result_never_raises_and_keeps_only_what_the_ledger_stores(
    metadata, description
):
    result = CheckResult(False, "ERROR", description, metadata)
    stored = json.dumps(result.to_dict(), ensure_ascii=False, allow_nan=False)
    # UTF-8 encodes it, and it holds no NUL the database's text and jsonb would refuse.
    stored.encode()
    assert "\\u0000" not in stored and "\x00" not in stored
    assert CheckResult.from_dict(json.loads(stored)) == result
