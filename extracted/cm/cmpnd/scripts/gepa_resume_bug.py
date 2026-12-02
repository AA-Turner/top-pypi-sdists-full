"""Drive the GEPA checkpoint-resume paths against a real endpoint (CMP-442 / CMP-443,
CMP-792).

Drives the *real* dspy.GEPA + cmpnd.auto_instrument export path against a single
GEPA log_dir (== gepa run_dir), the way a laptop-sleep / power-cut resume actually
happens. Three phases, two scenarios.

**Scenario 1 — a hard exit (CMP-442 / CMP-443).** The process never gets to say
anything about the run.

  phase 1 (crash):  start a GEPA job with log_dir=D. After GEPA writes its second
                    gepa_state.bin checkpoint, hard-exit the process (os._exit) —
                    modelling a killed process. The SDK has already POSTed the
                    "running" row but never finalizes it, so run R1 sticks at
                    status='running'. The checkpoint (gepa_state.bin) is on disk.
  phase 2 (resume): a fresh process re-runs GEPA with the SAME log_dir. GEPA
                    reloads gepa_state.bin and continues to completion. Because
                    the SDK mints a fresh run_id per compile(), this is run R2 —
                    unrelated to R1. R2 finalizes status='completed', cumulative.

Result before CMP-443: two rows for one job — R1 (running, orphaned) + R2
(completed), sharing config.log_dir and program_signature_hash but nothing linking
them (re-adopt R1's id keyed on log_dir → one row). `--phase both` against a clean
log_dir yields ONE run row, not two.

**Scenario 2 — a reported failure the resume would undo (CMP-792).** The process
survives long enough to report, which is where the harder question lives: what it
says about a run a re-run against the same log_dir would continue.

  phase (interrupt): start a GEPA job with log_dir=D, let GEPA write its
                     checkpoints, then raise an ordinary exception from inside the
                     iteration body. GEPA emits on_error(will_continue=False) and
                     re-raises; the compile wrapper classifies the failure, finds
                     the checkpoint and the run_id sidecar both present, and reports
                     the run `interrupted` — non-terminal — on a blocking whole-record
                     write. The exception then propagates and the process exits
                     non-zero, which is the real shape: the SDK must not swallow it.

What the run should look like AFTERWARDS, i.e. the acceptance check:

  * ONE run row, at status='interrupted', carrying the exception text in its error
    message, and no end_time. Not a terminal row, and not a second row.
  * `--phase resume` against the SAME log_dir revives that same run id: it goes back
    to 'running' on the first progress report and then to 'completed' with **no**
    error text — the completing whole record overwrites status and error together.
  * Still one row at the end. `--phase interrupt-then-resume` drives exactly that
    sequence and prints both run ids, which must be equal.

Offline: student + reflection are DummyLM, so no third-party inference. Only the
cmpnd export POSTs leave the process (to --endpoint).

Usage:
  # scenario 1: hard exit, then resume
  python gepa_resume_bug.py --phase both --endpoint http://host.orb.internal:8081 \
      --api-key cmpnd_review_app_deterministic_key_for_ci

  # scenario 2: reported reversible failure, then resume
  python gepa_resume_bug.py --phase interrupt-then-resume \
      --endpoint http://host.orb.internal:8081 \
      --api-key cmpnd_review_app_deterministic_key_for_ci
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile


def _build_examples():
    import dspy

    # Committee-classification flavour so the run reads like the existing seed
    # data (program "Predict", email_body -> committee).
    rows = [
        ("please refer this to the finance subcommittee", "finance"),
        ("this concerns veterans healthcare access", "veterans"),
        ("a bill about farm subsidies and crop insurance", "agriculture"),
        ("questions on naval shipbuilding appropriations", "armed_services"),
        ("immigration and border enforcement funding", "judiciary"),
        ("public school funding formula reform", "education"),
    ]
    trainset = [dspy.Example(email_body=b, committee=c).with_inputs("email_body") for b, c in rows]
    valset = [dspy.Example(email_body=b, committee=c).with_inputs("email_body") for b, c in rows[:4]]
    return trainset, valset


def _metric(example, pred, trace=None, pred_name=None, pred_trace=None):
    import dspy

    got = str(getattr(pred, "committee", "")).strip().lower()
    want = str(example.committee).strip().lower()
    score = 1.0 if got == want else (0.5 if want in got else 0.0)
    fb = "correct committee" if score == 1.0 else "name the single most specific committee"
    return dspy.Prediction(score=score, feedback=fb)


class _CrashAfterCheckpoints:
    """GEPA callback that hard-exits after the Nth gepa_state.bin checkpoint,
    modelling a power-cut. Prints the SDK run_id first so the caller can see
    which row was orphaned."""

    def __init__(self, n: int):
        self._n = n
        self._seen = 0

    def on_state_saved(self, event) -> None:  # gepa StateSavedEvent
        from cmpnd import context, exporter

        self._seen += 1
        if self._seen >= self._n:
            # Push the queued progress PATCHes synchronously so the orphaned row
            # reflects the iterations/metric-calls it reached — a killed process
            # otherwise loses the async queue and the row reads as 0-progress.
            exp = exporter.get_exporter()
            if exp is not None:
                try:
                    exp.flush(timeout=5.0)
                except Exception:
                    pass
            run_id = context.get_current_optimization_run_id()
            sys.stdout.write(f"CRASH_RUN_ID={run_id}\n")
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)


class _RaiseAfterCheckpoints:
    """Raise an ordinary exception from inside GEPA's iteration body, once the Nth
    ``gepa_state.bin`` is on disk.

    The raise site is deliberate. gepa's ``notify_callbacks`` wraps every callback in
    a bare ``except Exception``, and dspy's evaluator does the same around the metric,
    so neither a callback nor the metric can be where an ordinary exception escapes —
    the only failures that reach a caller from those places are the ones that are not
    ``Exception``\\ s. What *is* unguarded is the iteration body itself, whose first
    statement is ``state.save``. Patching that gives the exact shape being modelled:
    the checkpoint is written, then the iteration raises, gepa emits
    ``on_error(will_continue=False)`` and re-raises, and the exception leaves
    ``compile()``.
    """

    MESSAGE = "modelled mid-run failure: the optimizer host went away"

    def __init__(self, n: int):
        self._n = n
        self._seen = 0
        self._original = None

    def install(self) -> None:
        from gepa.core.state import GEPAState

        harness = self

        def _save(self, run_dir, *, use_cloudpickle: bool = False):  # noqa: ANN001,ANN202
            assert harness._original is not None
            harness._original(self, run_dir, use_cloudpickle=use_cloudpickle)
            harness._seen += 1
            if harness._seen >= harness._n:
                # The checkpoint for this iteration is on disk, and start() wrote the
                # run_id sidecar beside it — so the failure now raised is one a re-run
                # against this log_dir would undo.
                from cmpnd import context, exporter

                exp = exporter.get_exporter()
                if exp is not None:
                    try:
                        exp.flush(timeout=5.0)
                    except Exception:
                        pass
                sys.stdout.write(f"INTERRUPT_RUN_ID={context.get_current_optimization_run_id()}\n")
                sys.stdout.flush()
                raise RuntimeError(_RaiseAfterCheckpoints.MESSAGE)

        self._original = GEPAState.save
        GEPAState.save = _save  # pyright: ignore[reportAttributeAccessIssue]


def _run_compile(
    endpoint: str,
    api_key: str,
    log_dir: str,
    crash_after: int | None,
    raise_after: int | None = None,
) -> None:
    import dspy
    from dspy.utils.dummies import DummyLM

    import cmpnd

    cmpnd.configure(
        api_key=api_key,
        endpoint=endpoint,
        project_tags=["seed-data", "gepa-resume-demo"],
        flush_interval_seconds=1,
    )
    cmpnd.auto_instrument()  # patches dspy.GEPA to export via the tracker

    # DummyLM cycles a fixed answer set; the student ignores instructions so the
    # score curve is modest — the bug is about run identity, not lift.
    student_lm = DummyLM([{"committee": "finance"}, {"committee": "veterans"}] * 500)
    reflection_lm = DummyLM([{"new_instruction": "Name the single most specific committee."}] * 500)
    dspy.settings.configure(lm=student_lm)

    program = dspy.Predict("email_body -> committee")
    trainset, valset = _build_examples()

    callbacks = []
    if crash_after is not None:
        callbacks.append(_CrashAfterCheckpoints(crash_after))
    if raise_after is not None:
        _RaiseAfterCheckpoints(raise_after).install()

    gepa = dspy.GEPA(
        metric=_metric,
        reflection_lm=reflection_lm,
        max_metric_calls=30,
        reflection_minibatch_size=2,
        num_threads=1,
        seed=0,
        use_merge=False,
        track_stats=True,
        log_dir=log_dir,
        gepa_kwargs={"callbacks": callbacks},
    )
    try:
        optimized = gepa.compile(program, trainset=trainset, valset=valset)
        run_id = getattr(optimized, "_optimization_run_id", None)
        sys.stdout.write(f"RESUME_RUN_ID={run_id}\n")
    finally:
        cmpnd.shutdown_exporter()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", required=True)
    ap.add_argument("--api-key", required=True)
    ap.add_argument("--log-dir", default=None)
    ap.add_argument(
        "--phase",
        choices=["both", "crash", "resume", "interrupt", "interrupt-then-resume"],
        default="both",
    )
    args = ap.parse_args()

    if args.phase == "crash":
        _run_compile(args.endpoint, args.api_key, args.log_dir, crash_after=4)
        return 0
    if args.phase == "resume":
        _run_compile(args.endpoint, args.api_key, args.log_dir, crash_after=None)
        return 0
    if args.phase == "interrupt":
        # Non-zero exit with the exception propagating IS the expected outcome: the
        # SDK reports the run interrupted and then gets out of the caller's way.
        _run_compile(args.endpoint, args.api_key, args.log_dir, crash_after=None, raise_after=4)
        return 0

    # The multi-phase drivers run each phase in its own process: `crash` hard-exits
    # the interpreter, and `interrupt` leaves gepa's patched state behind.
    sequences = {
        "both": ("crash", "resume"),
        "interrupt-then-resume": ("interrupt", "resume"),
    }
    log_dir = args.log_dir or tempfile.mkdtemp(prefix="gepa_resume_demo_")
    sys.stdout.write(f"log_dir={log_dir}\n")
    sys.stdout.flush()
    for phase in sequences[args.phase]:
        sys.stdout.write(f"\n===== phase {phase} =====\n")
        sys.stdout.flush()
        rc = subprocess.call(
            [
                sys.executable,
                os.path.abspath(__file__),
                "--endpoint",
                args.endpoint,
                "--api-key",
                args.api_key,
                "--log-dir",
                log_dir,
                "--phase",
                phase,
            ],
        )
        sys.stdout.write(f"[{phase}] exit={rc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
