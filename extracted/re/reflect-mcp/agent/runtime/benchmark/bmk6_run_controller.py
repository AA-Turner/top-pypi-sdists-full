# @scry.bind impl.bmk6-ctrl~00000001 spec.benchmark-set-and-box~5e14ef5c#FR3
# @scry.bind impl.bmk6-ctrl~00000002 spec.benchmark-set-and-box~5e14ef5c#FR4
# @scry.bind impl.bmk6-ctrl~00000003 spec.benchmark-set-and-box~5e14ef5c#FR6
# @scry.bind impl.bmk6-ctrl~00000004 spec.benchmark-set-and-box~5e14ef5c#FR7
# @scry.bind impl.bmk6-ctrl~00000005 spec.benchmark-set-and-box~5e14ef5c#FR8
# @scry.bind impl.bmk6-ctrl~00000006 spec.benchmark-set-and-box~5e14ef5c#FR9
# <!-- @scry.entry
# id: code.benchmark-run-controller~8fcd7cef
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-run"
#   - "benchmark-run"
#   - "S-BMK6"
# summary: >
#   S-BMK6 run controller: serial dispatch loop for the fixed benchmark
#   corpus. Implements the full run protocol (FR3): declare
#   benchmark_run_id, dispatch each deliverable to its owning track on
#   the box, wait for verified-done close (timeout = 2× wall_clock_min,
#   floor 60 min), copy-back scry DB + wake reports, teardown box.
#   Stamps benchmark_id/run_id on deliverable extras post-dispatch (FR7).
#   Also: S-BMK6, bmk6_run_controller, BenchmarkRun, BenchmarkDeliverable,
#   RunResult, run_benchmark, dispatch_deliverable, wait_for_verified_done,
#   copy_back, INV-BMK6-SERIAL, INV-BMK6-BENCHMARK-IDENTITY,
#   INV-BMK6-TEARDOWN, serial dispatch, copy-back, benchmark run protocol.
# rationale: >
#   Implements FR3–FR8 of S-BMK6. Without this module the benchmark
#   runner cannot orchestrate runs against the benchmark box; the
#   provisioner alone is not sufficient to execute a full run.
# applies: >
#   executing a benchmark run against a DO box, dispatching benchmark
#   deliverables serially, waiting for verified-done close, copying back
#   results, tearing down the box after a run
# seeded_questions:
#   - "How does the benchmark run controller work?"
#   - "run_benchmark serial dispatch loop"
#   - "BenchmarkRun BenchmarkDeliverable RunResult"
#   - "copy-back scry DB wake reports benchmark"
#   - "INV-BMK6-SERIAL dispatch one at a time"
#   - "S-BMK6 run controller implementation"
# @scry.entry.end -->
"""S-BMK6 — Benchmark run controller (serial dispatch loop).

Implements spec.benchmark-set-and-box~5e14ef5c FR3–FR9.

Public surface:
  BenchmarkDeliverable   — dataclass: deliverable spec for one corpus item
  BenchmarkRun           — dataclass: run configuration
  RunResult              — dataclass: outcome of a completed run
  dispatch_deliverable   — send inbox directive to owning track on box
  wait_for_verified_done — poll box ledgers for verified-done close
  copy_back              — rsync scry DB + wake reports to main box
  run_benchmark          — full run lifecycle (provision → dispatch → teardown)
  timeout_for            — compute per-deliverable timeout (pure)
  stamp_benchmark_id     — write benchmark_id/run_id to extras after dispatch
"""

from __future__ import annotations

import datetime
import json
import logging
import re
import shlex
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Literal

from agent.runtime.benchmark.bmk6_provisioner import (
    ProvisionedBox,
    TeardownError,
    _get_ssh_key_args,
    provision_box,
    teardown_box,
)
from agent.runtime.benchmark import run_records
from agent.runtime.benchmark.ledger_months import ARCHIVE_DIR
from agent.runtime.benchmark.record_ledger import LEDGER_NAME

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

VERIFIED_DONE_POLL_INTERVAL_S = 30  # check the box's ledgers every 30 seconds
TIMEOUT_FLOOR_S = 3600  # 60 minutes floor
BENCHMARK_RUNS_DIR = "agent/runtime/benchmark-runs"
BENCHMARK_KEY_SECRET = "agent/secrets/benchmark-anthropic-key"


def load_benchmark_key(project_root: Path) -> str:
    """The benchmark Anthropic key, from agent/secrets/benchmark-anthropic-key
    only (INV-BMK6-NO-PRODUCTION-SECRETS). The box's reflect.env gets this
    key and no other."""
    path = Path(project_root) / BENCHMARK_KEY_SECRET
    key = path.read_text(encoding="utf-8").strip() if path.is_file() else ""
    if not key:
        raise FileNotFoundError(f"no benchmark key at {BENCHMARK_KEY_SECRET}")
    return key


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class BenchmarkDeliverable:
    """One item in the fixed benchmark corpus."""
    deliverable_id: str               # e.g. "deliverable.bmk-spec-write~abc123"
    owning_track: str                 # e.g. "reflect-worker"
    directive_text: str               # cold-read inbox directive (no benchmark_id/run_id)
    sandbox_target: Literal["no-side-effect", "fixture-repo", "scratch-worker"]
    estimate_wall_clock_min: float    # used to compute timeout; floor applied
    # fixture-repo fields (only for sandbox_target="fixture-repo")
    fixture_repo_url: str = ""
    fixture_baseline_sha: str = ""
    # The benchmark item this deliverable runs (its run record's item and
    # spec id); the deliverable id stands in when blank.
    item: str = ""
    item_spec_id: str = ""
    # "rebuild": an advanced item read from agent/benchmark-private/<item>/
    # (design.advanced-benchmark-suite~c41949b3); run by rebuild_run.
    item_type: Literal["standard", "rebuild"] = "standard"


@dataclass
class BenchmarkRun:
    """Configuration for one full benchmark run."""
    benchmark_run_id: str             # YYYY-MM-DD-<version>-<model>
    reflect_commit: str               # git SHA under test
    corpus: list[BenchmarkDeliverable]
    project_root: Path
    do_api_token: str
    benchmark_anthropic_key: str
    benchmark_cf_token: "str | None" = None
    image_id: "int | str | None" = None
    # Rebuild runs only (design 5): the run-total builder cap, the per-wake
    # cap on the box, the builder's web access, and the message or followup
    # whose "Spend cap:" line caps the stage 2 grader. Question 213 is open,
    # so the two caps have no default and a rebuild run without them is
    # refused.
    builder_cap_usd: "float | None" = None
    wake_max_usd: "float | None" = None
    web_policy: str = "open"
    grader_directive: "Path | None" = None


@dataclass
class RunResult:
    """Outcome of a completed benchmark run."""
    benchmark_run_id: str
    complete: bool                    # True iff all deliverables closed
    completed_deliverable_ids: list[str] = field(default_factory=list)
    timed_out_deliverable_ids: list[str] = field(default_factory=list)
    output_path: "Path | None" = None
    droplet_id: "int | None" = None
    leaked_droplet_ids: list[int] = field(default_factory=list)
    record: "dict | None" = None      # rebuild runs: the run record written


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------


def timeout_for(deliverable: BenchmarkDeliverable) -> float:
    """FR3: timeout = 2× estimate_wall_clock_min; floor 60 minutes.

    Returns seconds.
    """
    return max(TIMEOUT_FLOOR_S, 2 * deliverable.estimate_wall_clock_min * 60)


# ---------------------------------------------------------------------------
# Sandbox baseline setup
# ---------------------------------------------------------------------------


def init_sandbox_baseline(
    box: ProvisionedBox,
    deliverable: BenchmarkDeliverable,
    *,
    _ssh_fn: "Callable[[str, str, int], str] | None" = None,
) -> None:
    """FR4: initialize sandbox on the box based on target type.

    - no-side-effect: no-op.
    - fixture-repo: clone and checkout at baseline_sha.
    - scratch-worker: not supported until benchmark-cf-token available.
    """
    if deliverable.sandbox_target == "no-side-effect":
        return  # FR4: no external state needed

    if deliverable.sandbox_target == "fixture-repo":
        if not deliverable.fixture_repo_url or not deliverable.fixture_baseline_sha:
            raise ValueError(
                f"fixture-repo deliverable {deliverable.deliverable_id!r} "
                "missing fixture_repo_url or fixture_baseline_sha"
            )
        ssh = _ssh_fn or _ssh_run_on_box
        cmd = (
            f"git clone {deliverable.fixture_repo_url} /fixture-repo && "
            f"cd /fixture-repo && git checkout {deliverable.fixture_baseline_sha}"
        )
        ssh(box.ip_address, cmd, 120)
        return

    if deliverable.sandbox_target == "scratch-worker":
        raise NotImplementedError(
            "scratch-worker sandbox not yet supported: "
            "benchmark-cf-token not available; skip scratch-worker items"
        )


# ---------------------------------------------------------------------------
# Dispatch (FR3b, FR7)
# ---------------------------------------------------------------------------


def dispatch_deliverable(
    box: ProvisionedBox,
    deliverable: BenchmarkDeliverable,
    *,
    _ssh_fn: "Callable[[str, str, int], str] | None" = None,
) -> None:
    """FR3b + FR7 / INV-BMK6-BENCHMARK-IDENTITY: write inbox directive to
    the owning track on the box.

    The directive text MUST NOT contain benchmark_id or benchmark_run_id.
    That is the caller's responsibility (the directive is authored outside
    this function). This function only delivers it.
    """
    # Verify invariant: no benchmark identity in directive
    _assert_no_benchmark_identity(deliverable.directive_text)

    ssh = _ssh_fn or _ssh_run_on_box
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    slug = re.sub(r"[^a-z0-9]+", "-", deliverable.deliverable_id.lower())[:40]
    remote_inbox = (
        f"/reflect/agent/runtime/tracks/{deliverable.owning_track}/inbox/"
        f"{ts}-{slug}.md"
    )

    # Build a minimal inbox message with YAML frontmatter
    msg = (
        f"---\n"
        f"from: benchmarks-runner\n"
        f"to: {deliverable.owning_track}\n"
        f"at: {ts.replace('-', ':', 2).replace('T', 'T')}\n"
        f"kind: request\n"
        f"subject: {deliverable.deliverable_id}\n"
        f"---\n\n"
        + deliverable.directive_text
    )

    # Escape the message for shell injection via heredoc
    escaped = msg.replace("'", "'\\''")
    cmd = f"mkdir -p $(dirname {remote_inbox}) && cat << 'BMKEOF' > {remote_inbox}\n{msg}\nBMKEOF"
    ssh(box.ip_address, cmd, 30)


def _assert_no_benchmark_identity(directive_text: str) -> None:
    """INV-BMK6-BENCHMARK-IDENTITY: directive must not carry benchmark fields."""
    for forbidden in ("benchmark_id", "benchmark_run_id"):
        if forbidden in directive_text:
            raise ValueError(
                f"INV-BMK6-BENCHMARK-IDENTITY: directive text contains "
                f"{forbidden!r} — workers must not know they are on a benchmark run"
            )


def stamp_benchmark_id(
    deliverable_id: str,
    benchmark_id: str,
    benchmark_run_id: str,
    project_root: Path,
) -> bool:
    """FR7: write benchmark_id and benchmark_run_id to deliverable extras
    after dispatch (not before — workers must not see these fields).

    A deliverable with a marker file gets the fields in that file; one
    with no file (current_path NULL, the planning pass's records) gets them
    in a ledger line. Returns True when stamped.
    When it cannot stamp it logs an error and returns False; it never
    raises, because a missing stamp must not stop a run.
    """
    from agent.lib.scry_path import resolve_project_db

    patch = {"benchmark_id": benchmark_id, "benchmark_run_id": benchmark_run_id}
    try:
        db_path = resolve_project_db(project_root)
        if not db_path.exists():
            log.error("stamp_benchmark_id: no scry database at %s; %s not stamped",
                      db_path, deliverable_id)
            return False

        from agent.runtime.benchmark.records import Records

        row = Records.for_db(db_path).get(deliverable_id)
        if row is None:
            log.error("stamp_benchmark_id: no row for %s; not stamped", deliverable_id)
            return False
        current_path = row["current_path"]

        if current_path:
            path = Path(project_root) / current_path
            if path.exists():
                from agent.runtime.benchmark.bmk5_aggregator import (
                    _update_multiple_extras_in_file,
                )
                _update_multiple_extras_in_file(path, patch)
                return True
            log.error("stamp_benchmark_id: %s names %s, which does not exist; "
                      "stamping the record instead", deliverable_id, current_path)
        records = Records.for_db(db_path)
        with records.write() as w:
            row = records.get(deliverable_id)
            if row is None:
                log.error("stamp_benchmark_id: no record for %s; not stamped",
                          deliverable_id)
                return False
            w.update(deliverable_id, {**(row["extras"] or {}), **patch},
                     "benchmark-stamp", "bmk6_run_controller")
        return True
    except Exception as exc:  # noqa: BLE001 - logged, never raised
        log.error("stamp_benchmark_id: could not stamp %s: %s", deliverable_id, exc)
        return False


# ---------------------------------------------------------------------------
# Wait for verified-done (polls the box's ledgers via SSH)
# ---------------------------------------------------------------------------


def wait_for_verified_done(
    box: ProvisionedBox,
    deliverable_id: str,
    timeout_s: float,
    *,
    _check_fn: "Callable[[str, str], bool] | None" = None,
) -> bool:
    """FR3c: poll the box's ledgers for verified_done=True on deliverable_id.

    Returns True if closed within timeout_s, False on timeout.
    """
    deadline = time.monotonic() + timeout_s
    check = _check_fn or (
        lambda ip, did: _query_verified_done_on_box(ip, did)
    )
    while True:
        if check(box.ip_address, deliverable_id):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(VERIFIED_DONE_POLL_INTERVAL_S)


def _query_verified_done_on_box(ip: str, deliverable_id: str) -> bool:
    """SSH into the box and read verified_done from its benchmark ledgers.

    The lines that name the deliverable are copied back and folded here,
    so the box needs no code of this version and no database read.
    """
    from agent.runtime.benchmark.record_ledger import fold

    # The finished months first, then the current files, so lines fold in order.
    cmd = (
        f"cat /reflect/agent/runtime/tracks/*/state/{ARCHIVE_DIR}/*.jsonl "
        f"/reflect/agent/runtime/state/{ARCHIVE_DIR}/*.jsonl "
        f"/reflect/agent/runtime/tracks/*/state/{LEDGER_NAME} "
        f"/reflect/agent/runtime/state/{LEDGER_NAME} 2>/dev/null "
        f"| grep -F -e {shlex.quote(deliverable_id)} || true"
    )
    try:
        lines = []
        for raw in _ssh_run_on_box(ip, cmd, 30).splitlines():
            try:
                line = json.loads(raw)
            except ValueError:
                continue
            if isinstance(line, dict):
                lines.append(line)
        record = fold(lines, verify=False).get(deliverable_id)
        return bool(record and (record.extras or {}).get("verified_done"))
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Copy-back (FR6)
# ---------------------------------------------------------------------------


def copy_back(
    box: ProvisionedBox,
    benchmark_run_id: str,
    project_root: Path,
    *,
    _rsync_fn: "Callable | None" = None,
) -> Path:
    """FR6: rsync scry DB and wake reports from box to main box.

    Returns the output directory path.
    """
    output_dir = project_root / BENCHMARK_RUNS_DIR / benchmark_run_id
    output_dir.mkdir(parents=True, exist_ok=True)

    rsync = _rsync_fn or _do_rsync

    ip = box.ip_address

    # FR6.1 — scry database
    rsync(
        src=f"root@{ip}:/reflect/agent/drivers/@local/scry/project.db",
        dst=str(output_dir / "project.db"),
    )

    # FR6.2 — wake reports
    reports_dir = output_dir / "reports"
    reports_dir.mkdir(exist_ok=True)
    rsync(
        src=f"root@{ip}:/reflect/agent/runtime/tracks/",
        dst=str(reports_dir) + "/",
        extra_args=["--include=*/", "--include=*/reports/**", "--exclude=*"],
    )

    # wakes.tsv — cost, turns, times, model and version of every wake;
    # the run records are summed from it.
    rsync(
        src=f"root@{ip}:/reflect/agent/runtime/wakes.tsv",
        dst=str(output_dir / "wakes.tsv"),
    )

    return output_dir


def _do_rsync(
    src: str,
    dst: str,
    extra_args: "list[str] | None" = None,
) -> None:
    """Run rsync from src to dst."""
    cmd = ["rsync", "-az", "--timeout=60"]
    key = _get_ssh_key_args()
    if key:
        cmd += ["-e", " ".join(["ssh", "-o", "StrictHostKeyChecking=no", *key])]
    if extra_args:
        cmd.extend(extra_args)
    cmd += [src, dst]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if result.returncode != 0:
        raise RuntimeError(
            f"rsync failed (rc={result.returncode}): {src!r} → {dst!r}\n"
            f"stderr: {result.stderr.strip()}"
        )


# ---------------------------------------------------------------------------
# SSH helper used by dispatch, sandbox init, verified-done poll
# ---------------------------------------------------------------------------


def _ssh_run_on_box(ip: str, cmd: str, timeout: int = 60) -> str:
    """Run cmd on box via SSH. Returns stdout. Raises on non-zero exit."""
    result = subprocess.run(
        [
            "ssh",
            "-o", "StrictHostKeyChecking=no",
            "-o", "ConnectTimeout=15",
        ] + _get_ssh_key_args() + [
            f"root@{ip}",
            cmd,
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"SSH failed (rc={result.returncode}): {cmd[:80]!r}\n"
            f"stderr: {result.stderr.strip()}"
        )
    return result.stdout


# ---------------------------------------------------------------------------
# Run records (code.benchmark-run-records~ad3dd27f)
# ---------------------------------------------------------------------------


def base_record(run_config: "BenchmarkRun", d: BenchmarkDeliverable, since: float,
                until: float, output_path: "Path | None") -> dict:
    """The S-BMK fields of one item's run record, cost, turns, minutes,
    model and reflect version summed from the copied-back wakes.tsv over
    the owning track's wakes in [since, until]. passed is left False."""
    run_id = run_config.benchmark_run_id
    try:
        date = datetime.date.fromisoformat(run_id[:10]).isoformat()
    except ValueError:
        date = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    tsv = (Path(output_path) / "wakes.tsv") if output_path else None
    notes = []
    if tsv is not None and tsv.is_file():
        s = run_records.records_from_wakes_tsv(tsv, track=d.owning_track, since=since, until=until)
        if not s["wakes"]:
            notes.append(f"no {d.owning_track} wake in wakes.tsv for this item")
    else:
        s = {"cost_usd": 0.0, "turns": 0, "minutes": 0.0, "model": "", "reflect_version": ""}
        notes.append("wakes.tsv was not copied back; cost, turns and minutes unknown")
    return {
        "run_id": run_id,
        "item": d.item or d.deliverable_id,
        "item_spec_id": d.item_spec_id or None,
        "deliverable_id": d.deliverable_id,
        "model": s["model"] or "unknown",
        "reflect_version": s["reflect_version"] or "unknown",
        "reflect_commit": run_config.reflect_commit,
        "passed": False,
        "cost_usd": s["cost_usd"], "turns": s["turns"], "minutes": s["minutes"],
        "date": date, "source": "controller",
        "notes": "; ".join(notes) or None,
    }


def write_run_records(
    run_config: "BenchmarkRun",
    result: "RunResult",
    timings: "dict[str, tuple[float, float]]",
    *,
    _append_fn: "Callable[[Path, dict], dict] | None" = None,
) -> list[dict]:
    """Append one run record per dispatched deliverable.

    Cost, turns, minutes, model and reflect version are summed from the
    copied-back wakes.tsv over the owning track's wakes that started
    between the item's dispatch and its done (or timeout). passed is True
    when the deliverable closed verified-done inside its timeout. A record
    that cannot be written is logged, never raised.
    """
    append = _append_fn or run_records.append_record
    run_id = run_config.benchmark_run_id
    written: list[dict] = []
    for d in run_config.corpus:
        if d.deliverable_id not in timings:
            continue  # never dispatched
        since, until = timings[d.deliverable_id]
        rec = base_record(run_config, d, since, until, result.output_path)
        rec["passed"] = d.deliverable_id in result.completed_deliverable_ids
        try:
            written.append(append(run_config.project_root, rec))
        except Exception as exc:  # noqa: BLE001 - logged, never raised
            log.error("run record for %s in %s not written: %s", d.deliverable_id, run_id, exc)
    return written


# ---------------------------------------------------------------------------
# Full run lifecycle (FR3 + FR8)
# ---------------------------------------------------------------------------


def run_benchmark(
    run_config: BenchmarkRun,
    *,
    _provision_fn: "Callable | None" = None,
    _teardown_fn: "Callable | None" = None,
    _sandbox_init_fn: "Callable | None" = None,
    _dispatch_fn: "Callable | None" = None,
    _wait_fn: "Callable | None" = None,
    _copy_back_fn: "Callable | None" = None,
    _record_fn: "Callable | None" = None,
) -> RunResult:
    """FR3: execute a full benchmark run (provision → dispatch → teardown).

    INV-BMK6-SERIAL: deliverables dispatched one at a time.
    INV-BMK6-TEARDOWN: teardown always runs (complete or incomplete).
    FR8: failure mid-run triggers best-effort copy-back then teardown.

    A corpus with a rebuild item (item_type="rebuild") goes to
    rebuild_run.run_rebuild, which owns its box and its grading phase.
    """
    if any(d.item_type == "rebuild" for d in run_config.corpus):
        from agent.runtime.benchmark.rebuild_run import run_rebuild
        return run_rebuild(run_config, _provision_fn=_provision_fn, _teardown_fn=_teardown_fn,
                           _dispatch_fn=_dispatch_fn, _record_fn=_record_fn)
    prov = _provision_fn or (
        lambda: provision_box(
            benchmark_run_id=run_config.benchmark_run_id,
            commit_sha=run_config.reflect_commit,
            do_api_token=run_config.do_api_token,
            benchmark_anthropic_key=run_config.benchmark_anthropic_key,
            benchmark_cf_token=run_config.benchmark_cf_token,
            project_root=run_config.project_root,
            image_id=run_config.image_id,
        )
    )
    tear = _teardown_fn or (
        lambda did: teardown_box(did, run_config.do_api_token)
    )
    sandbox_init = _sandbox_init_fn or init_sandbox_baseline
    dispatch = _dispatch_fn or dispatch_deliverable
    wait = _wait_fn or wait_for_verified_done
    copy = _copy_back_fn or (
        lambda box: copy_back(box, run_config.benchmark_run_id, run_config.project_root)
    )

    _write = _record_fn or write_run_records

    def record(cfg: BenchmarkRun, res: RunResult, tm: dict) -> None:
        try:
            _write(cfg, res, tm)
        except Exception as exc:  # noqa: BLE001 - a record never stops teardown
            log.error("run records for %s not written: %s", cfg.benchmark_run_id, exc)

    timings: dict[str, tuple[float, float]] = {}
    box: "ProvisionedBox | None" = None
    result = RunResult(
        benchmark_run_id=run_config.benchmark_run_id,
        complete=False,
    )

    try:
        # Step 1: provision
        box = prov()
        result.droplet_id = box.droplet_id

        # Step 2: serial dispatch (INV-BMK6-SERIAL)
        for deliverable in run_config.corpus:
            sandbox_init(box, deliverable)
            started = time.time()
            timings[deliverable.deliverable_id] = (started, started)
            dispatch(box, deliverable)
            # Stamp benchmark identity post-dispatch (FR7)
            stamp_benchmark_id(
                deliverable.deliverable_id,
                benchmark_id=f"bmk-{deliverable.deliverable_id}",
                benchmark_run_id=run_config.benchmark_run_id,
                project_root=run_config.project_root,
            )
            timed_out = not wait(box, deliverable.deliverable_id, timeout_for(deliverable))
            timings[deliverable.deliverable_id] = (started, time.time())
            if timed_out:
                result.timed_out_deliverable_ids.append(deliverable.deliverable_id)
            else:
                result.completed_deliverable_ids.append(deliverable.deliverable_id)

        result.complete = len(result.timed_out_deliverable_ids) == 0

    except Exception as exc:
        # FR8: failure handling — best-effort copy-back, then teardown
        result.complete = False
        if box is not None:
            try:
                result.output_path = copy(box)
            except Exception:
                pass  # best-effort
        record(run_config, result, timings)
        if box is not None:
            try:
                leaked = tear(box.droplet_id)
                result.leaked_droplet_ids = leaked
            except TeardownError:
                pass  # caller must handle leaked droplet manually
        raise

    else:
        # Normal path: copy-back, then teardown
        try:
            result.output_path = copy(box)
        except Exception:
            pass  # best-effort; teardown still runs
        record(run_config, result, timings)

        if box is not None:
            leaked = tear(box.droplet_id)
            result.leaked_droplet_ids = leaked

    return result
