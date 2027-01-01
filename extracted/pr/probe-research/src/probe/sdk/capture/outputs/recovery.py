"""finish a dead run's capture from another process (`--recover`), report a writer that is gone (`--writer-gone`),
and send a log its helper finished after the close (`--late-log`)."""

from __future__ import annotations
import json
import os
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from ....foundation.durable.run_lock import is_run_held
from ....foundation.os_backend import os_backend as oscompat
from ....generated.held_outputs import NO_LIST, SHARED_FOLDER
from ....generated.run_status import WriterObserver
from ...keep_secrets import set_run_keep_reason
from ...recording_rules import recording_rules as _ignore
from ...settings.hosted import is_same_service
from ..logs import stream as _logstream
from ..logs.handover import _spawn_recovery
from ..logs.logs import read_stats, restore_tail
from ...delivery.ops.ingest_queue import DATA_PENDING_CODE, get_data_pending_points
#: `writer_gone`: a run whose points the server still stores ends only when asked again.
ASK_AGAIN_SECONDS = 120.0
ASK_AGAIN_EVERY_SECONDS = 5.0
#: What `run_command` does for its caller: ``RECOVER_UNSAID`` when nobody has said on the run yet that its outputs are
#: not all stored.
RECOVER, RECOVER_UNSAID = "--recover", "--recover-unsaid"
#: The most that takes: with no network the files are queued all the same, and soon.
SAY_PENDING_SECONDS = 5.0
#: The most the question whether a log is stored takes.
ASK_LOG_SECONDS = 10.0


# -- recovery ------------------------------------------------------------------------------
def get_recovery_budget() -> float:
    """Seconds to inspect files: the close's own, but not its finish timeout, as nobody waits for this."""
    budget = _env_seconds(BUDGET_ENV)
    return CLOSE_BUDGET_SECONDS if budget is None else budget


def _is_offline_queue(journal_dir: str | None) -> bool:
    """Whether ``journal_dir`` is an offline run's queue (it holds the offline manifest)."""
    if not journal_dir:
        return False
    from ...delivery.offline.offline import MANIFEST_NAME

    return (Path(journal_dir) / MANIFEST_NAME).is_file()


def _is_offline_record(record: dict) -> bool:
    """Whether the dead process recorded an offline run: its queue, or its `local:` id."""
    from ...delivery.offline.offline import LOCAL_PREFIX

    return _is_offline_queue(record.get("journal_dir")) or str(record.get("run_id") or "").startswith(LOCAL_PREFIX)


def _find_settings(context: dict, *, env: dict | None = None) -> Any:
    """The server and key a run was opened under. Raises when they are not here. ``env``: in place of this process's."""
    from ...settings.settings import resolve

    if context.get("principal"):
        # The run recorded which credential it wrote with (#2035): the
        # recovery lists and uploads with THAT one, or with none -- never
        # with whatever this process resolves (#2041 review). The same
        # rule the drain applies to the run's queued writes.
        from ...delivery.outbox.drain.credentials import _settings_for_op

        settings = _settings_for_op(context, **({"env": env} if env else {}))
    else:
        settings = resolve(context=context.get("name") or None, **({"env": env} if env else {}))
    recorded = (context.get("base_url") or "").rstrip("/")
    if recorded and not is_same_service(settings.base_url, recorded):
        raise RuntimeError("the run's context now points elsewhere")
    return settings


def _find_queue_folder(record: dict) -> Path | None:
    """Where this machine queues for the run: the job's own queue, or the one of the same name in this machine's outbox
    when another machine's path is not here. None: this machine's outbox."""
    from ...delivery.journal.journal import Journal, default_dir

    folder = record.get("journal_dir")
    if not folder or os.path.isdir(folder) or not _is_from_another_host(record):
        return Path(folder) if folder else None
    return default_dir() / Path(folder).relative_to(Journal(folder).outbox_root)


def _recovery_client(record: dict) -> tuple[Any, Any]:
    """``(client, journal)`` for the context the run was opened under -- never
    whatever context is current where recovery happens to run. When that
    context no longer resolves to the same server, only the journal: the ops
    wait there for a drain under the right credentials."""
    context = record.get("context") or {}
    if _is_offline_record(record):
        # An offline run's own queue: only `probe sync` delivers it, after its server and team
        # checks. Recovery queues into it and never sends; a queue deleted since gets nothing.
        if not _is_offline_queue(record.get("journal_dir")):
            return None, None
        from ...delivery.journal.journal import Journal

        journal = Journal(record.get("journal_dir"), context=context)
        journal.op_ceiling = 0  # as the live offline client: nothing drains it before `probe sync`
        return None, journal
    try:
        from ...client.client import Client

        settings = _find_settings(context)
        from ...delivery.journal.journal import Journal

        from ...delivery.outbox.kept_key import keep_key_while_queued

        journal = Journal(_find_queue_folder(record), context=context)
        keep_key_while_queued(journal, settings)  # what this queues may outlive it, as the run's own writes do
        client = Client(settings=settings, journal=journal)
        return client, journal
    except Exception:  # noqa: BLE001 -- no credentials here: queue for a later drain
        from ...delivery.journal.journal import Journal

        return None, Journal(_find_queue_folder(record), context=context)


def _load_plan(record: dict) -> SweepPlan | None:
    baseline = record.get("baseline")
    return SweepPlan.load(get_plan_path(Path(str(baseline)))) if baseline else None


def _can_have_helper(record: dict, *, should_trust_pid: bool = True) -> bool:
    """Whether a log helper may still list the window's files, or send them. Of one whose lock this container cannot see,
    nobody can tell: then it may until its list is as old as the claim of a recoverer that died. ``should_trust_pid``: a
    record that does not say which container its pids are of is taken for one of this container."""
    at_work = _is_helper_at_work(record)
    if not should_trust_pid and record.get("helper_pid") and "pidns" not in record:
        at_work = None
    if at_work is not None:
        return at_work
    try:
        return time.time() - get_plan_path(Path(str(record.get("baseline")))).stat().st_mtime < CLAIM_STALE_SECONDS
    except OSError:
        return True  # not listed yet


def _is_job_held(entry: Path, record: dict) -> bool:
    """Whether a lock says that the job of a window from elsewhere goes on. Only `probe outbox drain` starts a recovery
    for one of another host name, and has asked more than this (`liveness/other_hosts.py`)."""
    is_held = is_locked(get_life_lock_path(entry))
    if is_held is None and not _is_from_another_host(record):
        return is_run_held(str(record.get("run_id")))
    return bool(is_held)


def _can_recover_here(entry: Path, record: dict, *, has_folder: bool = False, is_asked_for: bool = False) -> bool:
    """Whether a recovery in this container can do anything for a window that may be another container's: that one may still
    be at it, or have the files alone. Without this, one ran, called every file it did not see changed, and dropped the
    list. ``has_folder``: the job's folder was handed to it. ``is_asked_for``: by a person's command, which may learn from
    Probe's server alone that all is stored."""
    if has_folder:  # by the job's own helper, which saw the job die
        return True
    if _has_pids_elsewhere(record) and (_is_job_held(entry, record) or _can_have_helper(record)):
        return False
    if _has_files_here(record):
        return True
    if _is_offline_record(record) and not _is_offline_queue(record.get("journal_dir")):
        return False
    needs_files = record.get("sweeps") and not record.get("is_swept")
    plan = _load_plan(record) if needs_files else None
    is_log_unseen = _is_log_unseen(record)
    if (plan is not None or not needs_files) and is_outbox_elsewhere(record):
        plan = _load_plan(record)
        files = list(plan.files) if plan is not None else []
        has_any = len(files) > len(plan.list_unseen(str(record.get("root")), files)) if plan is not None else False
        return is_asked_for or has_any or os.path.exists(record.get("log_path") or "")
    if not is_log_unseen and (plan is None or record.get("log_path")):
        return True
    unsent = plan.list_unsent(str(record["run_id"])) if plan is not None else []
    if not unsent:
        return not is_log_unseen
    return len(plan.list_unseen(str(record.get("root")), unsent)) < len(unsent)


def _claim_if_useful(entry: Path, record: dict, has_folder: bool, is_asked_for: bool) -> bool:
    return _can_recover_here(entry, record, has_folder=has_folder, is_asked_for=is_asked_for) and _claim(entry)


def recover(entry_path: str, *, should_say_pending: bool = False) -> dict | None:
    """Finish the capture of a run whose process died: queue its log, send the
    files its plan names (`RecoveryPlanMixin._open_plan`), deliver what can be
    delivered.

    Started by the log helper once it has listed what the dead process left. Runs
    in a fresh interpreter with the run's own environment."""
    entry = Path(entry_path)
    folder_fd = take_folder_fd()
    try:
        record = json.loads(entry.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or not _claim_if_useful(entry, record, folder_fd is not None, should_say_pending):
        return None
    if not entry.exists():  # another recovery ended it between the read and the claim
        release_claim(entry)
        return None
    client, journal = _recovery_client(record)
    if should_say_pending and journal is not None and record.get("sweeps") and not record.get("is_close_over"):
        from ...delivery.transport.deadlines import deadline_scope

        with deadline_scope(time.monotonic() + SAY_PENDING_SECONDS):
            _say_outputs_pending(client, entry, record, journal=journal)
    baseline_file = Path(record["baseline"]) if record.get("baseline") else None
    is_over = False  # nothing is left that a later recovery could do
    is_unlisted = False
    plan: SweepPlan | None = None
    unseen: dict[str, tuple[int, int]] = {}
    is_log_unseen = folder_fd is None and _is_log_unseen(record)
    is_elsewhere, is_log_lost = is_outbox_elsewhere(record), False
    is_swept = bool(record.get("is_swept")) and not (is_elsewhere and _load_plan(record) is not None)
    until = time.monotonic() + get_recovery_budget()
    try:
        if client is None and journal is None:
            is_over = True
            return None  # an offline run whose queue was deleted: nothing to queue into
        # As the run opened: it covers the log, and the files of a job that died before it swept.
        set_run_keep_reason(record["run_id"], record.get("keep_secrets"))
        capture = OutputCapture(
            client,
            record["run_id"],
            record["root"],
            tee=False,
            launcher=bool(record.get("launcher")),
            journal=journal,
            recovery=True,
            ignore=_ignore.from_record(record.get("ignore")),
            # The attempt the dead process wrote under: the recovered log's `meta.write_epoch`.
            writer=record.get("writer") or ({"write_epoch": record["write_epoch"]} if record.get("write_epoch") else None),
        )
        capture._entry = entry
        capture._key = entry.stem  # the dead window's: its sweep and this one are one to a reader
        capture.log_name = str(record.get("log_name") or LOG_NAME)
        capture._baseline_file = baseline_file
        capture.sweeps = bool(record.get("sweeps"))
        if is_elsewhere:
            known = capture._known_elsewhere()
            is_log_unseen = is_log_lost = _is_log_lost(record, known, capture)
        if is_swept:
            capture._log_done = capture._sweep_done = True  # only the sending was left
        elif capture.sweeps:
            capture._folder_fd = folder_fd
            capture._plan = plan = capture._open_plan()
            if plan is None:
                capture._unlisted_because = SHARED_FOLDER if record.get("shared_with") else NO_LIST
                is_unlisted = True
            else:
                if is_elsewhere:
                    capture._plan = plan = capture._take_over_queue(plan, known, until)
                if folder_fd is None and not _has_files_here(record):
                    names = plan.list_unseen(capture.root, plan.list_unsent(record["run_id"]))
                    unseen = {rel: plan.files[rel] for rel in names}
                    capture._plan = replace(plan, files={rel: facts for rel, facts in plan.files.items() if rel not in unseen})
                capture._logged = plan.logged
                set_run_keep_reason(record["run_id"], plan.keep_reason)  # a script may set it after the run opened
                if plan.is_opaque_blocked:
                    os.environ[OPAQUE_POLICY_ENV] = "block"
        log_path = record.get("log_path") if not is_log_unseen else None
        if log_path:
            restore_tail(log_path)  # the helper died too: the log's ending is in the tail's copy (C-13)
        summary = capture.finalize(
            log_path=log_path, log_stats=read_stats(log_path) if log_path else None, budget=get_recovery_budget()
        )
        if log_path:
            # The live stream's last lines -- often the crash itself -- from
            # where the dead process's shipper stopped.
            _logstream.drain_spool(
                client,
                record["run_id"],
                log_path,
                capture.log_name,
                budget=_logstream.FINAL_FLUSH_SECONDS,
                stream=record.get("log_stream") or None,
                write_epoch=record.get("write_epoch"),
            )
        has_unseen = bool(unseen) or is_log_unseen
        is_over = _end_recovery(capture, has_unseen=has_unseen) and (is_unlisted or not is_log_lost)
        if has_unseen and plan is not None:
            _leave_unseen(capture, plan, unseen, is_log_unseen=is_log_unseen)
            if is_elsewhere:  # as it was: the rest may be in that outbox alone
                capture._rewrite_record(journal_dir=record.get("journal_dir"), outbox_id=record.get("outbox_id"))
        if client is not None:
            try:
                client.flush(run_ref=record["run_id"])
            except Exception:  # noqa: BLE001 -- left queued for the drainer
                client._kick_drainer(force=True)
        return summary
    finally:
        # With files of a plan left, or its last word, the machine's next run starts this again.
        has_plan = baseline_file is not None and get_plan_path(baseline_file).exists()
        is_kept = not is_over and (has_plan or is_unlisted or is_log_lost)
        for path in [] if is_kept else list_window_files(entry, record):
            path.unlink(missing_ok=True)
        release_claim(entry)


def _is_log_lost(record: dict, known: KnownFiles, capture: OutputCapture) -> bool:
    """The job drops its log once it is queued: is it in an outbox that is not here alone? On the job's own machine that
    outbox is gone, and nobody can send it any more."""
    log_path = record.get("log_path")
    return (bool(log_path) and not os.path.exists(log_path) and not _has_files_here(record)
            and (capture.log_name, record.get("log_total_bytes") or -1) not in known.logs
            and not _is_log_stored(record, capture))


def _is_log_stored(record: dict, capture: OutputCapture) -> bool:
    """Whether the server has the whole log the dead process queued. Its file lists leave saved logs out, so only the log
    read can say it; no answer counts as no. A process that joined the same attempt writes under the same name: the bytes
    printed tell them apart."""
    from ....generated.enums import LogSourceKind
    from ...delivery.transport.deadlines import deadline_scope

    total, epoch = record.get("log_total_bytes"), capture._log_write_epoch()
    if not total or capture.client is None:
        return False  # an older package's record says no number
    stream = capture.log_name.rsplit("/", 1)[-1].removesuffix(".log")
    try:
        with deadline_scope(time.monotonic() + ASK_LOG_SECONDS):
            log = capture.client.get_run_logs(capture.run_id, stream=stream, write_epoch=epoch, tail_bytes=1)
        is_whole = log.get("source") == LogSourceKind.saved and log.get("complete") is True
        is_its_attempt = epoch is not None or log.get("current_write_epoch") == 1  # not a later attempt's
        return is_whole and is_its_attempt and log.get("total_bytes") == total
    except Exception:  # noqa: BLE001 -- no network, or no such log
        return False


def _leave_unseen(
    capture: OutputCapture, plan: SweepPlan, unseen: dict[str, tuple[int, int]], *, is_log_unseen: bool
) -> None:
    """The window goes on with the files and the log this container does not see, and nothing else that another recovery
    here could do: one for each run opened on this machine would."""
    if capture._sweep_done and not capture._has_left:
        replace(plan, files=unseen).save(get_plan_path(capture._baseline_file))
    if capture._log_done and not is_log_unseen:
        capture._rewrite_record(log_path=None)


def _end_recovery(capture: OutputCapture, *, has_unseen: bool = False) -> bool:
    """The run's last word on its outputs, and whether a later recovery would have nothing to do. Not that they are over
    because this one ran: a file neither sent nor named keeps the run's outputs pending. With no plan nothing more can
    follow, and the row says why."""
    if not capture.sweeps:
        return True
    is_done = capture._sweep_done and not capture._has_left and not has_unseen
    if capture._unlisted_because is not None or is_done:
        return capture._say_sweep_over()
    capture._say_if_unsaid()
    return False


def send_late_log(request_path: str) -> dict | None:
    """The whole log a close sent only the head of (T21): its helper finished it late and hands
    over the close's request (``<log>.late``). Sent once, as the log's next version with
    ``log_incomplete`` false, through the run's journal; the local copy is then removed."""
    request = Path(request_path)
    try:
        record = json.loads(request.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or not _claim(request):
        return None
    log_path = str(record.get("log_path") or "")
    try:
        stats = read_stats(log_path) if log_path else None
        if stats is None:
            return None  # never finished: the head stays the run's log
        client, journal = _recovery_client(record)
        if client is None and journal is None:
            return None
        set_run_keep_reason(record["run_id"], record.get("keep_secrets"))
        capture = OutputCapture(
            client,
            record["run_id"],
            str(record.get("root") or os.path.dirname(log_path)),
            tee=False,
            launcher=bool(record.get("launcher")),
            journal=journal,
            recovery=True,
        )
        capture.log_name = str(record.get("log_name") or LOG_NAME)
        meta = {
            **dict(record.get("meta") or {}),
            **{k: v for k, v in stats.items() if k in ("total_bytes", "omitted_bytes")},
            "log_incomplete": False,
        }
        raw = Path(log_path).read_bytes()
        queued = bool(raw) and bool(capture._queue_log_bytes(raw, meta, log_path))
        if queued:
            _discard_local_log(log_path)
            if client is not None:
                from ...delivery.transport.deadlines import deadline_scope

                try:
                    with deadline_scope(time.monotonic() + AFTER_FINISH_SEND_SECONDS):
                        client._drain_for_close(record["run_id"], lock_timeout=AFTER_FINISH_SEND_SECONDS)
                except Exception:  # noqa: BLE001 -- left queued for the drainer
                    pass
                client._kick_drainer(force=True)  # a no-op when nothing is left
        return {"queued": queued}
    except OSError:
        return None
    finally:
        request.unlink(missing_ok=True)
        release_claim(request)


def _gone_path(entry: Path) -> Path:
    return Path(str(entry) + ".gone")


def _process_start(pid: int) -> str | None:
    """The kernel's start time of ``pid`` (/proc/<pid>/stat field 22, in clock
    ticks since boot), or None where /proc cannot say. With the pid, it names
    ONE process: a pid the kernel reused for another process has another."""
    try:
        stat = Path(f"/proc/{int(pid)}/stat").read_text()
    except (OSError, ValueError):
        return None
    # The command name (field 2) may hold spaces and parentheses: split after
    # its LAST ")".
    fields = stat.rsplit(")", 1)[-1].split()
    return fields[19] if len(fields) > 19 else None


def mark_forked_writer(entry: Path | str, pid: int) -> None:
    """A forked child of the run's process is writing the run (see
    `Run._note_forked_writer`): ``ENTRY.writer-<pid>``, holding the child's
    start time so a later check cannot mistake a reused pid for it."""
    marker = Path(f"{entry}.writer-{int(pid)}")
    marker.touch(mode=0o600, exist_ok=True)
    start = _process_start(pid)
    if start is not None:
        try:
            marker.write_text(start)
        except OSError:
            pass


def _forked_writer_alive(entry: Path) -> int | None:
    """The pid of a forked child still writing this record's run, or None.
    Same host by construction: the registry is per host. A marker whose pid
    now names ANOTHER process (a different start time: the pid was reused)
    counts as gone (review of #2049)."""
    for marker in entry.parent.glob(f"{entry.name}.writer-*"):
        try:
            pid = int(marker.name.rsplit("-", 1)[1])
            oscompat.probe_pid(pid)
        except (ValueError, ProcessLookupError):
            marker.unlink(missing_ok=True)
            continue
        except PermissionError:
            continue  # another user's process: never this run's forked writer
        except OSError:
            continue
        try:
            recorded = marker.read_text().strip()
        except OSError:
            recorded = ""
        if recorded and _process_start(pid) not in (None, recorded):
            marker.unlink(missing_ok=True)  # the pid now names another process
            continue
        return pid
    return None


def writer_gone(entry_path: str) -> dict | None:
    """Report that this record's writer process is gone (SDK reliability 2.2).

    Started by the log helper the moment the run's process is reparented away
    from it -- a SIGKILL, the OOM killer, a segfault -- so the server can end a
    sole-writer run within seconds instead of after the reaper's 900 s. One
    reporter per record (``ENTRY.gone``, created exclusively, then holding the
    outcome). Only to a server that declares ``run_writer_gone``; one retry on
    a transient failure, then the op is queued for the drainer. A server that
    still stores the run's points is asked again for `ASK_AGAIN_SECONDS`. The server
    decides whether the report is the whole story (sole writer, same epoch),
    so a report is never a verdict on its own.
    """
    entry = Path(entry_path)
    gone = _gone_path(entry)
    try:
        fd = os.open(str(gone), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
    except OSError:
        return None  # already reported (or cannot be claimed): once is enough
    outcome: dict = {"sent": False}
    try:
        try:
            record = json.loads(entry.read_text())
        except (OSError, ValueError):
            outcome["reason"] = "no_record"
            return outcome
        writer = (record.get("writer") if isinstance(record, dict) else None) or {}
        run_id = record.get("run_id") if isinstance(record, dict) else None
        if not run_id or not writer.get("session_id") or writer.get("write_epoch") is None:
            outcome["reason"] = "no_writer"
            return outcome
        body = {
            "session_id": str(writer["session_id"]),
            "write_epoch": int(writer["write_epoch"]),
            "observed_by": WriterObserver.OUTPUT_HELPER,
            "host": record.get("host"),
            "pid": record.get("pid"),
            "sole_writer": bool(writer.get("sole_writer")),
        }
        survivor = _forked_writer_alive(entry)
        if survivor is not None:
            # A daemonizing script: the process that opened the run forked and
            # exited, and its child carries the run on (review of #2049).
            outcome["reason"] = "writer_continues"
            outcome["pid"] = survivor
            return outcome
        if record.get("is_close_over"):
            # The close ended without its capture (Ctrl-C in it): the run's end is said, or queued. Not a death.
            outcome["reason"] = "closed"
            return outcome
        client, journal = _recovery_client(record)

        def queue() -> dict:
            # Queued for the drainer: a partition must not lose the report
            # (review of #2049). Non-blocking, so a server that turns out to
            # lack the route dead-letters it without holding anything, and the
            # server still judges it when it lands (a late report on a run a
            # relaunch reopened is `stale_epoch`, a no-op).
            try:
                journal.append_http(
                    "POST",
                    f"/v1/runs/{run_id}/writer-gone",
                    body,
                    run_ref=str(run_id),
                    blocking=False,
                    # Admitted: the `.gone` marker allows one report, so a busy lock must not
                    # drop it (review of #6098); this helper is not a training loop.
                    admitted=True,
                )
                if client is not None:
                    client._kick_drainer(force=True)
                outcome["queued"] = True
            except Exception:  # noqa: BLE001 -- the reaper still ends the run
                pass
            return outcome

        def say_pending(asked: Any) -> None:
            """Before the report: the run is then `crashed`."""
            if record.get("sweeps"):
                _say_outputs_pending(asked, entry, record, journal=journal)

        if client is None:
            outcome["reason"] = "no_client"
            say_pending(None)
            return queue()
        try:
            if not client.supports_feature("run_writer_gone"):
                outcome["reason"] = "unsupported"
                return outcome
        except Exception:  # noqa: BLE001 -- unreachable now; the drainer retries
            outcome["reason"] = "unreachable"
            say_pending(None)
            return queue()
        from ... import errors as _errors

        say_pending(client)
        until, failures = time.monotonic() + ASK_AGAIN_SECONDS, 0
        while failures < 2:
            try:
                answer = client.report_writer_gone(str(run_id), body) or {}
                outcome.update(answer, sent=True)
                is_pending = answer.get("reason") == DATA_PENDING_CODE
            except (_errors.TransportError, _errors.ServerError) as exc:
                outcome["error"] = type(exc).__name__
                is_pending = get_data_pending_points(exc) is not None
                failures += not is_pending
                if failures < 2 and not is_pending:
                    time.sleep(1.0)
            except Exception as exc:  # noqa: BLE001 -- a refusal is final
                outcome["error"] = type(exc).__name__
                return outcome
            else:
                if not is_pending:
                    return outcome
            if is_pending:
                if time.monotonic() >= until:
                    return outcome if outcome["sent"] else queue()  # reported: the server's own sweep ends the run
                time.sleep(ASK_AGAIN_EVERY_SECONDS)
        return queue()
    finally:
        try:
            _write_json(gone, outcome)
        except OSError:
            pass


def _recover_stale_logs() -> None:
    """Records whose process died and whose helper could not recover them (the
    whole process group was killed, or log capture was off). A sweep that had
    begun left its plan, so its files are known. Else only the LOG is sent:
    sweeping a folder long after the run would attribute other runs' files to
    it. A record whose helper still runs is its helper's to recover, and one of another container only what
    this one can do for it (`_can_recover_here`)."""
    try:
        registry = _registry()
        entries = _entries()
    except OSError:
        return
    left = {path: record for path, record in entries if is_left_to_outbox(record)}
    drop_sent_windows(left)
    entries = [(path, record) for path, record in entries if path not in left]
    for path, record in entries:
        if _has_pids_elsewhere(record):
            if not _claim_fresh(path) and _can_recover_here(path, record):
                _spawn_recovery(str(path))
            continue
        if _record_alive(record) or _helper_alive(record) or _claim_fresh(path) or not _can_recover_here(path, record):
            continue
        try:
            baseline = record.get("baseline")
            if baseline and not os.path.lexists(get_plan_path(Path(str(baseline)))):
                Path(str(baseline)).unlink(missing_ok=True)
                record["baseline"] = None  # log only
                _write_json(path, record)
        except (OSError, TypeError, ValueError):
            continue
        _spawn_recovery(str(path))
    _prune(registry)


def _default_signals() -> None:
    """The log helper that starts a recovery ignores nearly every signal, and
    ignored signals survive exec: a recovery (and the drainer it starts) that
    inherited them could be stopped by nothing short of SIGKILL."""
    import signal

    from ..logs.logs import _IGNORED_SIGNALS

    for name in _IGNORED_SIGNALS:
        signum = getattr(signal, name, None)
        if signum is None or name == "SIGPIPE":
            continue  # Python keeps SIGPIPE ignored; so does this
        try:
            signal.signal(signum, signal.default_int_handler if name == "SIGINT" else signal.SIG_DFL)
        except (OSError, ValueError, RuntimeError):
            pass
from probe.sdk.capture.outputs.host_registry import _entries, _helper_alive, _has_files_here, _has_pids_elsewhere, _is_from_another_host, _is_helper_at_work, _is_log_unseen, _record_alive, _registry, _write_json, is_outbox_elsewhere  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.liveness.claims import CLAIM_STALE_SECONDS, _claim, _claim_fresh, _claim_path, release_claim  # noqa: E402, F401 -- `_claim_path`: the front door serves it from here
from probe.sdk.capture.outputs.liveness.left_windows import drop_sent_windows, is_left_to_outbox, list_window_files  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.liveness.liveness import get_life_lock_path, is_locked  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.log import AFTER_FINISH_SEND_SECONDS, LOG_NAME, _discard_local_log, _prune  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.sweep import BUDGET_ENV  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.plan import OPAQUE_POLICY_ENV, SweepPlan, get_plan_path, take_folder_fd  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.unfinished import KnownFiles, _say_outputs_pending  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.outputs import CLOSE_BUDGET_SECONDS, OutputCapture, _env_seconds  # noqa: E402 -- pieces need each other; the front door loads this one first


def run_command(argv: list[str]) -> None:
    """`python -m probe.sdk.outputs --recover|--writer-gone <entry>`: the log helper's call after a hard kill."""
    if len(argv) == 2 and argv[0] in (RECOVER, RECOVER_UNSAID):
        _default_signals()
        recover(argv[1], should_say_pending=argv[0] == RECOVER_UNSAID)
    elif len(argv) == 2 and argv[0] == "--writer-gone":
        _default_signals()
        writer_gone(argv[1])
    elif len(argv) == 2 and argv[0] == "--late-log":
        _default_signals()
        send_late_log(argv[1])
