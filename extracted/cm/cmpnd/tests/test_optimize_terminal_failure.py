"""A failed optimization run must post a terminal 'failed' to the backend, not
just flip in-memory state (CMP-414). Otherwise the 'running' row start() sent
lingers forever and the program page shows a perpetual in-progress pip."""

from unittest import mock

from cmpnd.optimizers import tracker
from cmpnd_ingest.exporter_http import BatchExporter


class _RecordingExporter:
    """Records the optimization export calls finalize_error / finalize make."""

    def __init__(self):
        # Statuses seen on the create path — one entry per export_optimization_start,
        # which reserves an id and writes whatever record the tracker holds.
        self.creates: list[str] = []
        self.completes: list[str] = []  # statuses seen on the completion path

    def export_optimization_start(self, trk):
        # Real contract: the server assigns and returns the id, or the exporter
        # raises — it never returns an empty id.
        self.creates.append(trk.status)
        return "op_recorded"

    def export_optimization_progress(self, trk):
        pass

    def export_optimization_complete(self, trk):
        self.completes.append(trk.status)


def _tracker():
    return tracker.OptimizationTracker(optimizer_type="GEPA", program_name="p")


def test_finalize_error_flushes_terminal_failed_after_start():
    exp = _RecordingExporter()
    trk = _tracker()
    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.start()  # sends the running record → _started True
        trk.finalize_error(RuntimeError("boom"))

    assert trk.status == "failed"
    assert trk.error_message is not None and "boom" in trk.error_message
    assert trk._finalized is True
    # A started run updates the existing record; the flush carries status=failed.
    assert exp.completes == ["failed"], exp.completes
    # One create, from start() — the terminal flush addresses the id it returned.
    assert exp.creates == ["running"], exp.creates


def test_finalize_error_creates_failed_run_when_never_started():
    exp = _RecordingExporter()
    trk = _tracker()
    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("boom"))  # no start() first

    assert trk.status == "failed"
    # Never started → reserve an id at the end and write the finished record to it.
    # The create path carries the terminal status because that is the state the run
    # is actually in; there is no earlier record for it to contradict (CMP-755).
    assert exp.creates == ["failed"], exp.creates
    assert exp.completes == []
    # And the run ends up addressable, which is what "recorded" means here: before
    # reserve-then-PUT this path left the tracker with no id and serve with no run.
    assert trk.optimization_run_id == "op_recorded"


def test_finalize_error_is_idempotent_and_excludes_finalize():
    exp = _RecordingExporter()
    trk = _tracker()
    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.start()
        trk.finalize_error(RuntimeError("boom"))
        # A later finalize() (e.g. GEPA swallowed the error and returned) must
        # not flip the run back to completed or re-export.
        trk.finalize()
        trk.finalize_error(ValueError("again"))

    assert trk.status == "failed"
    assert exp.completes == ["failed"]  # exactly one terminal flush


def test_finalize_error_skips_update_when_start_had_no_id():
    # If start()'s synchronous create raised, _started is True but no id was
    # assigned — a terminal update would PATCH a missing ("None") id. Skip it
    # (no server run exists to transition), don't crash, and don't post.
    class _RaisingStartExporter(_RecordingExporter):
        def export_optimization_start(self, trk):
            raise RuntimeError("start POST failed")

    exp = _RaisingStartExporter()
    trk = _tracker()
    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        try:
            trk.start()  # raises, but sets _started before the failed export
        except RuntimeError:
            pass
        assert trk._started is True and trk.optimization_run_id is None
        trk.finalize_error(RuntimeError("boom"))  # must not raise

    assert trk.status == "failed"
    assert exp.completes == [] and exp.creates == []  # nothing posted to a missing id


def test_finalize_error_export_failure_never_masks_the_run_error():
    exp = _RecordingExporter()
    exp.export_optimization_complete = mock.Mock(side_effect=RuntimeError("network down"))
    trk = _tracker()
    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.start()
        # Must not raise — the caller re-raises the ORIGINAL optimizer error.
        trk.finalize_error(RuntimeError("boom"))
    assert trk.status == "failed"


class _NotAnException(BaseException):
    """Stands in for the workers' `FatalProviderError`.

    That class derives from `BaseException` on purpose: gepa's reflective proposer
    and dspy's evaluator both swallow proposer/rollout failures with a bare
    `except Exception`, so a provider's refusal can only reach a caller by not being
    an `Exception` (CMP-629). The SDK does not import it — the workers that raise it
    live in the workers' own optimizers, and this package
    depends on neither. What the SDK owes it is the terminal 'failed' row.
    """


def test_a_failure_that_is_not_an_exception_still_posts_a_terminal_failed():
    """The invariant this whole module exists for does not get to have an exception.

    A run that ends by ANY route must transition the 'running' row start() sent —
    otherwise the program page shows a perpetual in-progress pip, which is the exact
    bug CMP-414 fixed and which a `BaseException` would quietly reopen.
    """
    exp = _RecordingExporter()
    trk = _tracker()
    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.start()
        trk.finalize_error(_NotAnException("the provider refused: max_tokens over the model limit"))

    assert trk.status == "failed"
    assert trk.error_message is not None and "the provider refused" in trk.error_message
    assert exp.completes == ["failed"], exp.completes


def test_the_patched_compile_routes_a_non_exception_failure_to_the_terminal_row():
    """The catch block, not just the tracker method it calls.

    `_gepa_patch._patched_compile` is where the invariant is enforced, and its own
    comment says the running row lingers forever without it. A bare
    `except Exception` there would let a `BaseException` past — so the widening is
    asserted by driving the real wrapper, not by reading it.
    """
    import dspy

    import cmpnd
    from cmpnd import _gepa_patch
    from cmpnd.configuration import configure

    configure(api_key="test_key", endpoint="http://localhost:8000")
    # `auto_instrument` is idempotent, and NOT forcing a re-patch is load-bearing:
    # resetting `_gepa_patched` makes `patch_gepa` capture the already-patched
    # `GEPA.compile` as its "original", so the wrapper recurses into itself. That only
    # shows up when another test patched first, i.e. in the full suite and not alone.
    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        cmpnd.auto_instrument()
    assert _gepa_patch._gepa_patched, "the compile wrapper under test is not installed"

    exp = _RecordingExporter()
    gepa = dspy.GEPA(
        metric=lambda *a, **k: 1.0,
        auto="light",
        # Never called: `_cmpnd_original_compile` is stubbed out below, so this only
        # has to satisfy GEPA's constructor assertion.
        reflection_lm=dspy.LM(model="openai/gpt-4o-mini", api_key="unused"),
    )
    refusal = "the provider refused: max_tokens over the model limit"
    with mock.patch.object(type(gepa), "_cmpnd_original_compile", side_effect=_NotAnException(refusal)):
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            student = dspy.Predict("question -> answer")
            try:
                gepa.compile(student, trainset=[])
            except _NotAnException:
                pass  # re-raised, as it must be — the caller still learns why
            else:
                raise AssertionError("the wrapper swallowed the failure instead of re-raising")

    trk = gepa._cmpnd_gepa_callback._tracker
    assert trk.status == "failed"
    assert trk.error_message is not None and refusal in trk.error_message


def test_finalize_export_failure_never_takes_the_compiled_program_down_with_it():
    """The success path owes the same guarantee the failure path already gives.

    Creation is reserve-then-PUT now, so `finalize()` writes over the network where
    it used to hand a record to a background queue and return. That turned a
    telemetry outage into an exception thrown out of the user's `compile()` — losing
    a program that cost real money to optimize, over a run we could not record.

    Reachable without a broken exporter: `TrackedGEPA.compile` never calls `start()`
    itself, so on a gepa build that does not dispatch callbacks the tracker is never
    started, and `finalize()` takes the create path against an unreachable serve.
    """
    exp = _RecordingExporter()
    exp.export_optimization_start = mock.Mock(side_effect=RuntimeError("connect refused"))
    trk = _tracker()
    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        assert trk._started is False  # the never-started path, i.e. the create path
        trk.finalize()  # must not raise
    assert trk.status == "completed"


def test_a_never_started_run_keeps_its_id_when_the_exporter_returns_none():
    """The workers' exporters return None from export_optimization_start.

    They do not talk to serve — the worker ships the run itself. An unconditional
    assignment of their return value would blank an id the run already carries,
    which is the trap `start()` avoids with the same guard.
    """

    class _NoIDExporter(_RecordingExporter):
        def export_optimization_start(self, trk):
            self.creates.append(trk.status)
            return None

    trk = _tracker()
    trk.optimization_run_id = "op_alreadyknown"
    with mock.patch("cmpnd.exporter.get_exporter", return_value=_NoIDExporter()):
        trk.finalize()
    assert trk.optimization_run_id == "op_alreadyknown"


def test_a_closing_record_that_fails_says_the_run_stays_open(caplog):
    """The run still reads `running` on serve, so the owner hears which run and why."""
    exp = mock.create_autospec(BatchExporter, instance=True)
    exp.export_optimization_start.return_value = "op_recorded"
    exp.export_optimization_complete.side_effect = RuntimeError("network down")
    trk = _tracker()
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        trk.start()
        with caplog.at_level("ERROR", logger="cmpnd"):
            trk.finalize()

    assert trk.status == "completed"
    assert "cmpnd: optimization run op_recorded was not closed on cmpnd; it will show running" in caplog.text
    assert "network down" in caplog.text
