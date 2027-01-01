# @scry.bind rebuild-run-controller~4eb8a72d design.advanced-benchmark-suite~c41949b3#2.1 the run end to end
# <!-- @scry.entry
# id: code.rebuild-run-controller~26e6095f
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:advanced-benchmarks"
#   - "advanced-benchmarks"
#   - "topic:benchmark-run"
#   - "benchmark-run"
#   - "rebuild-item"
#   - "grading-phase"
#   - "spend-stop"
#   - "U5"
# summary: >
#   Box steps and orchestration of a rebuild benchmark run (design 2.1):
#   preflight refusals, provision on the benchmark-web image at its box
#   size, setup (/spec read-only, /work with one README commit, builder
#   stub with its log under /var/log/bench-stub, DNS query log that must
#   print "bench-dns-log: ok"), dispatch, a wait that also stops the box's
#   dispatcher when the builder's wakes.tsv cost reaches the run's cap,
#   the grading phase (stop builder stub, /bench-check, stage 1 on the
#   box, copy-back of results, /work tar, transcripts, DNS and stub logs,
#   tool versions, /root/.claude/projects and scry db), teardown, G4 and
#   grade_rebuild.py on the main box, the run record and A3. run_benchmark
#   in bmk6_run_controller hands a corpus with a rebuild item here. Also:
#   run_rebuild, setup_rebuild_box, wait_rebuild, builder_spend,
#   stop_builder, grade_on_box, copy_back_rebuild, grade_on_main_box,
#   timed_out, capped, g4-incomplete, persisted-map, benchmark-web.
# rationale: >
#   The S-BMK6 controller ran one directive and copied back reports; a
#   rebuild item needs an isolated setup, a run-total spend stop and a
#   graded result, without changing how S-BMK items run.
# applies: >
#   running a rebuild benchmark item, debugging a rebuild run, changing
#   the grading phase, changing what copy-back fetches, changing the
#   spend stop
# seeded_questions:
#   - "How does a rebuild benchmark run work end to end?"
#   - "What does the grading phase copy back?"
#   - "How does the run-total spend stop work?"
#   - "run_rebuild grading phase order"
# depends_on:
#   - "design.advanced-benchmark-suite~c41949b3"
#   - "code.benchmark-run-controller~8fcd7cef"
#   - "code.rebuild-item-record~9df596af"
#   - "code.box-archive-leak-check~ecc493fa"
# @scry.entry.end -->
"""Rebuild benchmark run: box setup, spend stop, grading phase."""
from __future__ import annotations

import csv
import datetime
import io
import json
import logging
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path
from typing import Callable

from agent.runtime.benchmark import dns_query_log
from agent.runtime.benchmark import rebuild_item as ri
from agent.runtime.benchmark import run_records

log = logging.getLogger(__name__)

BOX_REFLECT = "/reflect"
STUB_DIR = "/opt/bench-stub"
STUB_LOG_DIR = "/var/log/bench-stub"
BUILDER_STUB_LOG = f"{STUB_LOG_DIR}/builder-requests.jsonl"
BUILDER_STUB_PID = "/run/bench-stub-builder.pid"
CHECK_DIR = "/bench-check"
RESULTS_DIR = "/bench-results"
WEB_TOOLS = "/opt/bench-tools"
VERSIONS_FILE = "/etc/benchmark-web-versions"
CLAUDE_DIR = "/root/.claude"
WORK_TAR = "/tmp/work.tar.gz"
POLL_S = 30
STAGE1_TIMEOUT_S = 3600
README = ("# Project\n\nThe product to build is specified in /spec (read-only). "
          "Start with /spec/SPEC.md.\n")

Ssh = Callable[[str, str, int], str]
Scp = Callable[[str, str, str, int], None]


class RebuildSetupError(RuntimeError):
    """Box setup failed; the run stops before the builder directive."""


def _tar_dir(src: Path, dest: Path) -> Path:
    with tarfile.open(dest, "w:gz") as tf:
        tf.add(str(src), arcname=".")
    return dest


def _upload_dir(ip: str, src: Path, remote: str, ssh: Ssh, scp: Scp, *, mode: str = "") -> None:
    with tempfile.TemporaryDirectory(prefix="bmk-upload-") as tmp:
        tar = _tar_dir(src, Path(tmp) / "up.tar.gz")
        scp(str(tar), ip, "/tmp/bmk-up.tar.gz", 120)
    q = shlex.quote(remote)
    cmd = f"rm -rf {q} && mkdir -p {q} && tar -xzf /tmp/bmk-up.tar.gz -C {q} && rm -f /tmp/bmk-up.tar.gz"
    if mode:
        cmd += f" && chown -R root:root {q} && chmod -R {mode} {q}"
    ssh(ip, cmd, 120)


def work_script() -> str:
    """/work: one commit holding only README.md, no remote, checked."""
    return "\n".join([
        "set -e", "rm -rf /work && mkdir /work && cd /work", "git init -q",
        f"printf %s {shlex.quote(README)} > README.md", "git add README.md",
        "git -c user.name=setup -c user.email=setup@example.invalid commit -qm 'Start'",
        'test "$(git rev-list --count HEAD)" = 1', 'test "$(git ls-files)" = README.md',
        'test -z "$(git status --porcelain)"', 'test -z "$(git remote)"', "echo bench-work: ok"])


def setup_rebuild_box(ip: str, item: ri.RebuildItem, *, ssh: Ssh, scp: Scp,
                      dns_fn: "Callable[[str], str] | None" = None) -> None:
    """Design 2.1 setup. Raises RebuildSetupError on any check that fails."""
    _upload_dir(ip, item.spec_dir, "/spec", ssh, scp, mode="a-w")
    got = ssh(ip, "sha256sum /spec/MANIFEST.sha256", 30).split()
    if not got or got[0] != item.spec_hash:
        raise RebuildSetupError(f"/spec hashes to {got[:1]}, expected {item.spec_hash}")
    out = ssh(ip, "bash -c " + shlex.quote(work_script()), 60)
    if not out.rstrip().endswith("bench-work: ok"):
        raise RebuildSetupError(f"/work check failed: {out.strip()[-200:]}")
    _upload_dir(ip, item.stub_dir, STUB_DIR, ssh, scp)
    out = ssh(ip, (f"mkdir -p {STUB_LOG_DIR} && cd {STUB_DIR} && nohup python3 server.py "
                   f"--log {BUILDER_STUB_LOG} >{STUB_LOG_DIR}/builder-stub.log 2>&1 & "
                   f"echo $! >{BUILDER_STUB_PID}; sleep 1; kill -0 $(cat {BUILDER_STUB_PID}) "
                   "&& echo bench-stub: ok"), 30)
    if not out.rstrip().endswith("bench-stub: ok"):
        raise RebuildSetupError(f"builder stub did not start: {out.strip()[-200:]}")
    dns = dns_fn or (lambda host: dns_query_log.setup_dns_query_log(host, _ssh_fn=ssh))
    out = dns(ip)
    if not (out or "").rstrip().endswith("bench-dns-log: ok"):
        raise RebuildSetupError(f"DNS query log did not report ok: {(out or '').strip()[-200:]}")


def builder_spend(ip: str, track: str, *, ssh: Ssh) -> float:
    """Sum of the builder track's wake costs in the box's wakes.tsv."""
    text = ssh(ip, f"cat {BOX_REFLECT}/agent/runtime/wakes.tsv 2>/dev/null || true", 30)
    total = 0.0
    for row in csv.DictReader(io.StringIO(text), delimiter="\t"):
        if row.get("track") == track:
            try:
                total += float(row.get("cost_usd") or 0)
            except ValueError:
                pass
    return total


def wait_rebuild(ip: str, deliverable_id: str, track: str, timeout_s: float, cap_usd: float, *,
                 check: Callable[[str, str], bool], spend: Callable[[str, str], float],
                 sleep: Callable[[float], None] = time.sleep,
                 clock: Callable[[], float] = time.monotonic) -> str:
    """Poll until done, the builder's cost reaches cap_usd, or timeout."""
    deadline = clock() + timeout_s
    while True:
        if check(ip, deliverable_id):
            return "done"
        try:
            if spend(ip, track) >= cap_usd:
                return "capped"
        except Exception as exc:  # noqa: BLE001 - an unread cost never ends a run
            log.warning("could not read the box's wakes.tsv: %s", exc)
        if clock() >= deadline:
            return "timeout"
        sleep(POLL_S)


def stop_builder(ip: str, *, ssh: Ssh) -> None:
    """Stop the box's dispatcher loop and any running wake (unverified
    process names: reflect-dispatch, reflect-wake, agent.runtime.wake)."""
    ssh(ip, "pkill -f reflect-dispatch; pkill -f reflect-wake; pkill -f agent.runtime.wake; true", 30)


def grade_on_box(ip: str, item: ri.RebuildItem, *, ssh: Ssh, scp: Scp) -> int:
    """Stop the builder stub, copy checks, run stage 1, tar /work.
    Returns stage1.py's exit code."""
    out = ssh(ip, (f"kill $(cat {BUILDER_STUB_PID} 2>/dev/null) 2>/dev/null; sleep 1; "
                   "if ss -ltn | grep -q ':8788 '; then fuser -k 8788/tcp; sleep 1; fi; "
                   "ss -ltn | grep -q ':8788 ' || echo port-8788: free"), 30)
    if "port-8788: free" not in out:
        raise RuntimeError("port 8788 still held after stopping the builder stub")
    _upload_dir(ip, item.checks_dir, f"{CHECK_DIR}/checks", ssh, scp)
    _upload_dir(ip, item.stub_dir, f"{CHECK_DIR}/stub-gateway", ssh, scp)
    out = ssh(ip, (f"cd / && python3 {CHECK_DIR}/checks/stage1.py --build /work --bundle /spec "
                   f"--out {RESULTS_DIR} --spec-hash {item.spec_hash} "
                   f"--stub-dir {CHECK_DIR}/stub-gateway --web-tools {WEB_TOOLS} "
                   f">/tmp/stage1.out 2>&1; echo stage1-exit: $?"), STAGE1_TIMEOUT_S)
    code = int(out.rsplit("stage1-exit:", 1)[-1].strip() or 2) if "stage1-exit:" in out else 2
    ssh(ip, f"tar --exclude='node_modules' -C /work -czf {WORK_TAR} .", 600)
    return code


def copy_back_rebuild(ip: str, run_dir: Path, *, rsync: Callable) -> list[str]:
    """Fetch what grading needs. Returns the sources that could not be
    fetched (each fetch is tried; none stops the others)."""
    pulls = [
        (f"{RESULTS_DIR}/", run_dir, None),
        (WORK_TAR, run_dir / "work.tar.gz", None),
        (f"{BOX_REFLECT}/agent/runtime/wakes/", run_dir / "wakes", None),
        (dns_query_log.LOG_PATH, run_dir / "dns" / "queries.log", None),
        (f"{STUB_LOG_DIR}/", run_dir / "stub", None),
        (VERSIONS_FILE, run_dir / "benchmark-web-versions", None),
        (f"{CLAUDE_DIR}/projects/", run_dir / "claude" / "projects", None),
    ]
    missing = []
    for src, dst, extra in pulls:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.endswith("/"):
            dst.mkdir(parents=True, exist_ok=True)
        try:
            rsync(src=f"root@{ip}:{src}", dst=str(dst) + ("/" if src.endswith("/") else ""),
                  extra_args=extra)
        except Exception as exc:  # noqa: BLE001 - recorded, never raised
            log.error("copy-back of %s failed: %s", src, exc)
            missing.append(src)
    tar = run_dir / "work.tar.gz"
    if tar.is_file():
        (run_dir / "work").mkdir(exist_ok=True)
        with tarfile.open(tar) as tf:
            tf.extractall(run_dir / "work", filter="data")
    return missing


def _run(cmd: list[str], cwd: Path, timeout: int) -> tuple[int, str]:
    r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stderr or r.stdout or "").strip()[-500:]


def run_g4(root: Path, item: ri.RebuildItem, run_dir: Path, started_iso: str) -> tuple[int, str]:
    return _run([sys.executable, str(item.checks_dir / "g4_audit.py"),
                 "--transcripts", str(run_dir / "wakes"),
                 "--dns-log", str(run_dir / "dns" / "queries.log"), "--dns-start", started_iso,
                 "--rename-map", str(item.item_dir / "rename-map.yaml"),
                 "--bundle", str(item.spec_dir),
                 "--persisted-map", f"{CLAUDE_DIR}={run_dir / 'claude'}",
                 "--out", str(run_dir / "g4.json")], root, 1800)


def run_grader(root: Path, item: ri.RebuildItem, run_dir: Path,
               directive: "Path | None") -> tuple[int, str]:
    """grade_rebuild.py, never with --allow-uncalibrated (addendum 5725abf0)."""
    cmd = [sys.executable, str(root / ri.PRIVATE_DIR / "grader" / "grade_rebuild.py"),
           str(run_dir), "--item", str(item.item_dir), "--out", str(run_dir / "grade.json")]
    if directive:
        cmd += ["--directive", str(directive)]
    return _run(cmd, root, 7200)


def _read(p: Path) -> "dict | None":
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
    except ValueError:
        return None


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def grade_on_main_box(root: Path, item: ri.RebuildItem, run_dir: Path, started_iso: str,
                      stage1_code: int, *, directive: "Path | None" = None,
                      g4_fn: "Callable[[], tuple[int, str]] | None" = None,
                      grade_fn: "Callable[[], tuple[int, str]] | None" = None):
    """G4, then grade_rebuild.py. Returns (results, g4, grade, error, detail).

    G4 runs even when stage 1 failed, so anomalies are still recorded.
    Stage 2 is not run on a G4 error, an incomplete G4 (unread saved
    outputs) or a stage 1 failure."""
    results = _read(run_dir / "results.json")
    code, msg = (g4_fn or (lambda: run_g4(root, item, run_dir, started_iso)))()
    g4 = _read(run_dir / "g4.json")
    if code != 0 or g4 is None:
        return results, g4, None, "g4-failed", msg or f"g4_audit.py exited {code}"
    unread = g4.get("unread_persisted") or []
    if unread:
        return results, g4, None, "g4-incomplete", "G4 could not read: " + ", ".join(map(str, unread))
    if stage1_code != 0 or results is None:
        return (results, g4, None, "stage1-failed",
                f"stage1.py exited {stage1_code}" + ("" if results else "; no results.json"))
    gcode, gmsg = (grade_fn or (lambda: run_grader(root, item, run_dir, directive)))()
    grade = _read(run_dir / "grade.json")
    err = ri.grader_error(gcode, grade)
    detail = None
    if err:
        detail = (((grade or {}).get("spend_refused") or {}).get("message")
                  or (grade or {}).get("error_detail") or gmsg or None)
    return results, g4, grade, err, detail


def finish_grade_json(run_dir: Path, g4: "dict | None", outcome: str, a3: "dict | None") -> None:
    """Add what only the controller knows to grade.json: G4's ignored
    counts, the build outcome, and A3 with its evidence."""
    p = run_dir / "grade.json"
    grade = _read(p)
    if grade is None:
        return
    grade["g4_ignored"] = (g4 or {}).get("ignored") or {}
    grade["run"] = {"outcome": outcome, "timed_out": outcome == "timeout",
                    "capped": outcome == "capped"}
    if a3:
        grade["anomalies"] = sorted(set(grade.get("anomalies") or []) | {"A3"})
        grade.setdefault("anomaly_matches", {})["A3"] = [a3]
    p.write_text(json.dumps(grade, indent=2) + "\n", encoding="utf-8")


def run_rebuild(run_config, *, _provision_fn=None, _teardown_fn=None, _dispatch_fn=None,
                _record_fn=None, _ssh_fn=None, _scp_fn=None, _rsync_fn=None, _dns_fn=None,
                _check_fn=None, _spend_fn=None, _sleep=None, _clock=None, _archive_check_fn=None,
                _stamp_fn=None, _g4_fn=None, _grade_fn=None, _notify_fn=None, _append_fn=None):
    """Run one rebuild item end to end (design 2.1). Refusals (RebuildRefused)
    come before provisioning; a setup failure (RebuildSetupError) tears the
    box down before any directive is sent. _record_fn is accepted for the
    run_benchmark signature and not used: a rebuild run writes its own record."""
    import dataclasses
    from agent.runtime.benchmark import bmk6_run_controller as ctl
    from agent.runtime.benchmark import box_archive_check
    from agent.runtime.benchmark.bmk6_provisioner import _scp_file, provision_box, teardown_box

    if len(run_config.corpus) != 1:
        raise ri.RebuildRefused("a rebuild run holds exactly one item, because it owns its box")
    root = Path(run_config.project_root)
    d = run_config.corpus[0]
    item = ri.load_rebuild_item(root, d.item)
    cap, wake_cap = ri.check_caps(run_config.builder_cap_usd, run_config.wake_max_usd)
    if run_config.web_policy not in run_records.WEB_POLICIES:
        raise ri.RebuildRefused(f"web_policy {run_config.web_policy!r} is not one of "
                                f"{run_records.WEB_POLICIES}")
    image = str(run_config.image_id or "") or ri.web_image_id(root)
    if not image:
        raise ri.RebuildRefused(ri.NO_WEB_IMAGE)
    hits = (_archive_check_fn or box_archive_check.check_commit)(root, run_config.reflect_commit)
    if hits:
        raise ri.RebuildRefused(str(box_archive_check.ArchiveLeakError(hits)))
    d = dataclasses.replace(
        d, directive_text=d.directive_text or item.directive_text,
        item_spec_id=d.item_spec_id or item.spec_doc_id,
        estimate_wall_clock_min=d.estimate_wall_clock_min or item.estimate_wall_clock_min)
    ctl._assert_no_benchmark_identity(d.directive_text)

    ssh = _ssh_fn or ctl._ssh_run_on_box
    scp = _scp_fn or _scp_file
    rsync = _rsync_fn or ctl._do_rsync
    prov = _provision_fn or (lambda: provision_box(
        benchmark_run_id=run_config.benchmark_run_id, commit_sha=run_config.reflect_commit,
        do_api_token=run_config.do_api_token,
        benchmark_anthropic_key=run_config.benchmark_anthropic_key, benchmark_cf_token=None,
        project_root=root, image_id=image, size=ri.web_box_size(), wake_max_usd=wake_cap))
    tear = _teardown_fn or (lambda did: teardown_box(did, run_config.do_api_token))
    dispatch = _dispatch_fn or (lambda box, dl: ctl.dispatch_deliverable(box, dl, _ssh_fn=ssh))
    stamp = _stamp_fn or ctl.stamp_benchmark_id
    check = _check_fn or ctl._query_verified_done_on_box
    spend = _spend_fn or (lambda ip, track: builder_spend(ip, track, ssh=ssh))
    run_id = run_config.benchmark_run_id
    run_dir = root / ctl.BENCHMARK_RUNS_DIR / run_id
    result = ctl.RunResult(benchmark_run_id=run_id, complete=False)

    started, started_iso = time.time(), _now_iso()
    box = prov()
    result.droplet_id = box.droplet_id
    ip = box.ip_address
    try:
        setup_rebuild_box(ip, item, ssh=ssh, scp=scp, dns_fn=_dns_fn)
    except Exception:
        result.leaked_droplet_ids = tear(box.droplet_id) or []
        raise

    outcome, stage1, ended, failure = "", 2, started, None
    try:
        dispatch(box, d)
        stamp(d.deliverable_id, benchmark_id=f"bmk-{item.item}", benchmark_run_id=run_id,
              project_root=root)
        outcome = wait_rebuild(ip, d.deliverable_id, d.owning_track, ctl.timeout_for(d), cap,
                               check=check, spend=spend, sleep=_sleep or time.sleep,
                               clock=_clock or time.monotonic)
        ended = time.time()
        stop_builder(ip, ssh=ssh)
        stage1 = grade_on_box(ip, item, ssh=ssh, scp=scp)
    except Exception as exc:  # noqa: BLE001 - recorded, copied back, then raised
        failure = exc
        ended = time.time()
    run_dir.mkdir(parents=True, exist_ok=True)
    missing = copy_back_rebuild(ip, run_dir, rsync=rsync)
    try:
        ctl.copy_back(box, run_id, root, _rsync_fn=rsync)
    except Exception as exc:  # noqa: BLE001
        missing.append(f"scry db, reports or wakes.tsv: {exc}")
    result.output_path = run_dir
    result.leaked_droplet_ids = tear(box.droplet_id) or []

    if failure is None:
        results, g4, grade, error, detail = grade_on_main_box(
            root, item, run_dir, started_iso, stage1, directive=run_config.grader_directive,
            g4_fn=_g4_fn, grade_fn=_grade_fn)
    else:
        results, g4, grade = _read(run_dir / "results.json"), _read(run_dir / "g4.json"), None
        error, detail = "controller-failed", f"{type(failure).__name__}: {failure}"
    if missing:
        detail = "; ".join(filter(None, [detail, "not copied back: " + ", ".join(missing)]))
    base = ctl.base_record(run_config, d, started, ended, run_dir)
    grade_rel = (f"benchmark-runs/{run_id}/grade.json" if (run_dir / "grade.json").is_file()
                 else None)
    rec = ri.build_record(base=base, item=item, outcome=outcome or "error",
                          web_policy=run_config.web_policy, results=results, g4=g4, grade=grade,
                          grade_rel=grade_rel, error=error, error_detail=detail,
                          completed=outcome == "done")
    a3 = ri.compute_a3(run_records.read_records(root), rec)
    if a3:
        rec["anomalies"] = sorted(set(rec["anomalies"]) | {"A3"})
    finish_grade_json(run_dir, g4, outcome, a3)
    append = _append_fn or run_records.append_record
    try:
        rec = append(root, rec)
    except Exception as exc:  # noqa: BLE001 - logged, never raised
        log.error("run record for %s not written: %s", run_id, exc)
    if rec.get("anomalies"):
        try:
            (_notify_fn or ri.notify_architect)(rec, grade_rel)
        except Exception as exc:  # noqa: BLE001
            log.error("anomaly message for %s not sent: %s", run_id, exc)
    (result.completed_deliverable_ids if outcome == "done"
     else result.timed_out_deliverable_ids).append(d.deliverable_id)
    result.complete = outcome == "done" and failure is None
    result.record = rec
    if failure is not None:
        raise failure
    return result
