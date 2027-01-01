# @scry.entry
# id: code.schedule-check-runner~a86aa01a
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:scheduler"
#   - "scheduler"
#   - "topic:schedule-checks"
#   - "schedule-checks"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The runner of a checked schedule (design
#   design.schedule-checks~0a841a52, sections 6 to 9). The tick calls
#   hand_off(), which starts `python -m agent.lib.schedule_check_run
#   <schedule file>` detached; run() there takes a claim, evaluates the
#   check under its time limit, appends the run record, updates the
#   state file under agent/runtime/state/schedule-checks/, emits a
#   schedule.check event and, on a pass, writes the message with its
#   "Why this fired" section; with `notify: originator` it sends a push
#   and an email instead (agent/lib/originator_notify.py) and writes no
#   message. An evaluation is given up 10 seconds after
#   the check's time limit, and a late answer is an error. The claim
#   names each script's process group, so clearing a stale claim kills
#   it too. effective_last_run() is the later of
#   last_fired_at and last_checked_at. Also: claim file, stale claim,
#   last_checked_at, fire_on change, once, dry_run, max_running, load
#   hold, runs.jsonl, "Custom script", EVAL_SPARE_S, orphaned script.
# rationale: >
#   A check can take many seconds or hang, and the dispatcher holds one
#   lock while it waits for its ticks, so a check runs in its own
#   process.
# applies: >
#   debugging a checked schedule that did not fire or fired twice,
#   reading a check's run record, changing what the fired message says,
#   computing when a schedule is next due
# seeded_questions:
#   - "Where does a schedule check run?"
#   - "Why did my checked schedule not send a message?"
#   - "schedule check claim file runs.jsonl state"
#   - "effective_last_run last_checked_at"
# @scry.entry.end
"""Run the check of one schedule file, outside the dispatcher's tick.

State, per checked schedule, keyed ``<track>__<id>``, in
``agent/runtime/state/schedule-checks/`` of the root that holds the
schedule: ``<key>.json``, ``<key>.runs.jsonl``, ``<key>.claim`` and
``<key>.runner.log``.
"""

from __future__ import annotations

import json
import logging
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.lib import schedule_check as sc
from agent.lib import untrusted
from agent.lib.schedule_check_kinds import Context, cursors_of
from agent.lib.secret_redact import redact
from agent.lib.roots import instance_root, shell_instance_env
from agent.lib.roots import code_root

logger = logging.getLogger(__name__)

MODULE = "agent.lib.schedule_check_run"
STATE_REL = Path("agent/runtime/state/schedule-checks")
# A claim older than the check's time limit plus this is cleared.
CLAIM_GRACE_S = 60
# An evaluation is given up this long after the check's deadline, so that
# a script's SIGTERM, five seconds and SIGKILL have run before the exit.
EVAL_SPARE_S = 10


# ---------------------------------------------------------------------------
# files
# ---------------------------------------------------------------------------

def root_of(schedule_file: Path) -> Path:
    """The project root of <root>/agent/runtime/tracks/<t>/schedule/x.yaml."""
    return Path(os.path.abspath(schedule_file)).parents[5]


def key_of(schedule_file: Path) -> str:
    path = Path(os.path.abspath(schedule_file))
    return f"{path.parents[1].name}__{path.stem}"


def state_file(schedule_file: Path, suffix: str) -> Path:
    """One of a schedule's state files: '.json', '.runs.jsonl', '.claim'."""
    return root_of(schedule_file) / STATE_REL / (key_of(schedule_file) + suffix)


def read_state(schedule_file: Path) -> dict:
    try:
        data = json.loads(state_file(schedule_file, ".json").read_text("utf-8"))
    except (OSError, ValueError, IndexError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def _append_run(schedule_file: Path, record: dict) -> None:
    path = state_file(schedule_file, ".runs.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, default=str) + "\n")


def _stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def _when(value: Any) -> datetime | None:
    """A stored time as a naive UTC datetime; None when it is not one."""
    if value is None:
        return None
    try:
        found = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if found.tzinfo is not None:
        found = found.astimezone(timezone.utc).replace(tzinfo=None)
    return found


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def effective_last_run(schedule_file: Path, schedule: dict | None = None) -> str | None:
    """The later of last_fired_at and last_checked_at (design section 7).

    What "due" is computed from: the tick, the doctor's overdue row and
    ``reflect schedule`` all ask here. ``schedule`` is the loaded file,
    when the caller has it.
    """
    if schedule is None:
        import yaml  # noqa: PLC0415

        try:
            schedule = yaml.safe_load(Path(schedule_file).read_text("utf-8")) or {}
        except (OSError, yaml.YAMLError):
            schedule = {}
        if not isinstance(schedule, dict):
            schedule = {}
    fired = schedule.get("last_fired_at")
    fired = None if fired is None else str(fired)
    if "check" not in schedule:
        return fired
    checked = read_state(schedule_file).get("last_checked_at")
    if _when(checked) is None:
        return fired
    if _when(fired) is None or _when(checked) > _when(fired):
        return checked
    return fired


# ---------------------------------------------------------------------------
# claim
# ---------------------------------------------------------------------------

def _start_ticks(pid: int) -> str | None:
    """The start time of a live process, or None when it is not running."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return None
    fields = stat.rpartition(")")[2].split()
    if not fields or fields[0] in ("Z", "X"):
        return None
    return fields[19]


def _read_claim(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text("utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def take_claim(schedule_file: Path, timeout_s: int) -> bool:
    """Create the claim file; False when another process holds it."""
    path = state_file(schedule_file, ".claim")
    path.parent.mkdir(parents=True, exist_ok=True)
    pid = os.getpid()
    claim = {
        "pid": pid,
        "pid_start": _start_ticks(pid),
        "started_at": time.time(),
        "timeout_s": timeout_s,
    }
    # Written whole and then linked, so no reader sees half a claim.
    tmp = path.with_name(path.name + f".{pid}.tmp")
    tmp.write_text(json.dumps(claim), encoding="utf-8")
    try:
        os.link(tmp, path)
    except FileExistsError:
        return False
    finally:
        tmp.unlink(missing_ok=True)
    return True


def _note_script(schedule_file: Path, pid: int) -> None:
    """Add a script's process group to this runner's claim, so that
    clearing the claim stops it too."""
    path = state_file(schedule_file, ".claim")
    claim = _read_claim(path)
    if not claim or claim.get("pid") != os.getpid():
        return
    claim.setdefault("scripts", []).append([pid, _start_ticks(pid)])
    _write_json(path, claim)


def _kill_group(pid: Any, started: Any) -> None:
    """SIGKILL the group a claimed process led, if it is still its group.

    A dead leader's group may still hold its children. A live pid that is
    not the claim's process is someone else's.
    """
    if not isinstance(pid, int) or pid <= 1:
        return
    if _start_ticks(pid) in (None, started):
        try:
            os.killpg(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def _claim_alive(claim: dict) -> bool:
    pid = claim.get("pid")
    return isinstance(pid, int) and _start_ticks(pid) == claim.get("pid_start") is not None


def runner_alive(schedule_file: Path) -> bool:
    """True while a runner holds this schedule's claim."""
    claim = _read_claim(state_file(schedule_file, ".claim"))
    return bool(claim) and _claim_alive(claim)


def clear_stale_claim(schedule_file: Path, now: datetime) -> str:
    """"none", "held" or "cleared".

    A claim is stale when its process is gone or it is older than the
    check's time limit plus a minute. Clearing one kills its process
    group, records an error run and moves last_checked_at, so the next
    due time tries again.
    """
    path = state_file(schedule_file, ".claim")
    claim = _read_claim(path)
    if claim is None:
        return "none"
    alive = _claim_alive(claim)
    age = time.time() - float(claim.get("started_at") or 0)
    if alive and age <= float(claim.get("timeout_s") or 0) + CLAIM_GRACE_S:
        return "held"
    # A runner that just finished removes its claim before it exits.
    if _read_claim(path) != claim:
        return "held"
    _kill_group(claim.get("pid"), claim.get("pid_start"))
    # A script runs in a group of its own.
    for pid, started in claim.get("scripts") or ():
        _kill_group(pid, started)
    reason = (
        "the runner ran past its time and was killed" if alive
        else "the runner ended without recording a result"
    )
    _record(schedule_file, sc.Result(sc.ERROR, reason), now, duration=None)
    path.unlink(missing_ok=True)
    return "cleared"


def runners_alive() -> int:
    """Runner processes alive on this box."""
    count = 0
    want = MODULE.encode()
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return 0
    for pid in pids:
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as fh:
                argv = fh.read().split(b"\0")
        except OSError:
            continue
        if want in argv:
            count += 1
    return count


# ---------------------------------------------------------------------------
# the tick's side
# ---------------------------------------------------------------------------

def runner_command(schedule_file: Path) -> list[str]:
    return [sys.executable, "-m", MODULE, str(schedule_file)]


def hand_off(schedule_file: Path, now: datetime, *, load_held: bool) -> str:
    """What the tick does for a due schedule with a check: no evaluation.

    Returns "started", "held" (a runner has it), "cleared" (a stale
    claim), "load-hold" or "full"; only "started" starts a process.
    """
    schedule_file = Path(os.path.abspath(schedule_file))
    claim = clear_stale_claim(schedule_file, now)
    if claim != "none":
        return claim
    if load_held:
        return "load-hold"
    try:
        limit = sc.load_policy().max_running
    except sc.PolicyError:
        return "full"  # the loader has refused the file already
    if runners_alive() >= limit:
        return "full"
    log = state_file(schedule_file, ".runner.log")
    log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.pop("REFLECT_DISPATCH_WAKE_CAP", None)
    # The runner starts in the code tree, where no walk up finds the instance.
    env.update(shell_instance_env(instance_root(), env))
    with log.open("ab") as out:
        subprocess.Popen(
            runner_command(schedule_file),
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=out,
            # The directory that holds the `agent` package this is.
            cwd=str(code_root()),
            env=env,
            start_new_session=True,
        )
    return "started"


# ---------------------------------------------------------------------------
# record
# ---------------------------------------------------------------------------

def _clean(value: Any) -> Any:
    """`value` with secret values replaced, in every string it holds."""
    if isinstance(value, str):
        return redact(value)[0]
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    return value


def _tree(result: sc.Result) -> dict:
    node: dict[str, Any] = {"result": result.status, "reason": result.reason}
    if result.matched is not None:
        node["matched"] = result.matched
    if result.parts:
        node["parts"] = [_tree(p) for p in result.parts]
    return node


def script_errors(result: sc.Result) -> list[dict]:
    """Exit code and captured standard error of every script part that
    ended in an error."""
    found = []
    matched = result.matched or {}
    if result.status == sc.ERROR and "exit_code" in matched:
        found.append({k: matched.get(k) for k in ("script", "exit_code", "stderr")})
    for part in result.parts:
        found += script_errors(part)
    return found


def _record(
    schedule_file: Path,
    result: sc.Result,
    now: datetime,
    *,
    duration: float | None,
    mode: str = "enforce",
    sent: str | None = None,
    note: str | None = None,
    cursors: dict | None = None,
) -> None:
    """Append the run record, update the state file, emit the event."""
    state = read_state(schedule_file)
    stamp = _stamp(now)
    state["last_checked_at"] = stamp
    state["last_result"] = result.status
    state["last_reason"] = redact(result.reason)[0]
    if result.status == sc.ERROR:
        state["errors_in_a_row"] = int(state.get("errors_in_a_row") or 0) + 1
        state.setdefault("errors_began", stamp)
        # What the message to the holding track quotes.
        state["last_error"] = _clean(script_errors(result))
    else:
        state["errors_in_a_row"] = 0
        state.pop("errors_began", None)
        state.pop("last_error", None)
        # What fire_on: change compares with; an error leaves it.
        state["last_known"] = result.status
        if result.status == sc.PASS:
            state["last_passed_at"] = stamp
    if cursors:
        state.setdefault("cursors", {}).update(cursors)

    record = {
        "at": stamp,
        "schedule": key_of(schedule_file),
        "duration_s": None if duration is None else round(duration, 3),
        "mode": mode,
        "sent": sent is not None,
        "message": sent,
        **_clean(_tree(result)),
    }
    if note:
        record["note"] = note
    _append_run(schedule_file, record)
    _write_json(state_file(schedule_file, ".json"), state)

    try:
        from agent.runtime.events import emit_event  # noqa: PLC0415

        track, _, ident = key_of(schedule_file).partition("__")
        emit_event(
            "schedule.check",
            track=track,
            wake_id="",
            payload={
                "schedule": ident,
                "result": result.status,
                "duration_s": record["duration_s"],
                "sent": record["sent"],
            },
            runtime_root=root_of(schedule_file) / "agent" / "runtime",
        )
    except Exception as e:  # noqa: BLE001
        logger.warning("[schedule-check] event not written: %s", e)


# ---------------------------------------------------------------------------
# the message
# ---------------------------------------------------------------------------

def _count(n: int) -> str:
    return f"{n} second" if n == 1 else f"{n} seconds"


def _age(seconds: int) -> str:
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m" if minutes else _count(secs)


def _sentence(check: sc.Check, recipient: str) -> str:
    return sc.describe(check, recipient=recipient).removeprefix("Waiting for ")


def _matched_lines(check: sc.Check, result: sc.Result, recipient: str) -> list[str]:
    matched = result.matched or {}
    if check.kind == "script" and "stdout" in matched:
        output = matched["stdout"].rstrip("\n")
        return output.split("\n") if output else []
    if check.kind in ("all", "any", "not"):
        lines = []
        # Parts not tried have no result; they come last.
        for child, found in zip(check.parts, result.parts):
            lines.append(
                f"- {_sentence(child, recipient)}: {found.status}"
                + (f" ({found.reason})" if found.reason else "")
            )
            if not found.parts and found.matched is None:
                continue
            lines += ["  " + line for line in _matched_lines(child, found, recipient)]
        return lines
    if check.kind == "path_exists" and matched.get("path"):
        return [f"{matched['path']} (modified {matched['mtime']})"]
    if check.kind in ("path_exists_glob", "new_files") and matched.get("count"):
        count, paths = matched["count"], matched["paths"]
        noun = "file" if check.kind == "new_files" else "path"
        lines = [f"Matched {count} {noun}{'' if count == 1 else 's'}:"]
        lines += [f"- {p}" for p in paths]
        if count > len(paths):
            lines.append(f"(and {count - len(paths)} more)")
        return lines
    if check.kind == "http_status":
        status = matched.get("status")
        return [result.reason if status is None else f"Status: {status}"]
    if check.kind == "no_report_within" and "report" in matched:
        if matched["report"] is None:
            return ["No report."]
        return [f"Newest report: {matched['report']}, {_age(matched['age_s'])} old"]
    return [result.reason] if result.reason else []


def why_section(
    check: sc.Check,
    result: sc.Result,
    *,
    recipient: str,
    at: datetime,
    duration: float,
    mode: str,
    would_send: bool,
) -> str:
    """The "## Why this fired" section (design sections 8 and 8.1)."""
    lines = [
        "## Why this fired",
        "",
        redact(f"Check: {_sentence(check, recipient)}")[0],
        f"Result: {result.status} at {_stamp(at)} ({duration:.1f} s)",
    ]
    if mode == "dry_run":
        other = (
            "would also have been sent" if would_send else "would not have been sent"
        )
        lines.append(
            f"Dry run: the check's result was {result.status}. With "
            f"`check_mode: enforce` this message {other}."
        )
    # Paths, report names and reasons are outside text: one block.
    found = "\n".join(_matched_lines(check, result, recipient))
    if found:
        found = redact(found)[0]
        lines += ["", untrusted.wrap(found, untrusted.new_nonce([found]))]
    return "\n".join(lines) + "\n"


def _set_fired_once(schedule_file: Path) -> None:
    from agent.lib import tick  # noqa: PLC0415

    tick._atomic_update_fields(
        schedule_file, {"enabled": False, "disabled_reason": "fired once"}
    )


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------

def _context(
    schedule_file: Path,
    schedule: dict,
    state: dict,
    now: datetime,
    deadline: float,
    on_process,
) -> Context:
    return Context(
        root=root_of(schedule_file),
        recipient=str(schedule["recipient"]),
        cursors=state.get("cursors") or {},
        now=now.replace(tzinfo=timezone.utc).timestamp(),
        deadline=deadline,
        track=schedule_file.parents[1].name,
        schedule_id=str(schedule["id"]),
        schedule_file=str(schedule_file),
        last_checked_at=str(state.get("last_checked_at") or ""),
        last_fired_at=str(schedule.get("last_fired_at") or ""),
        on_process=on_process,
    )

def _evaluate(check: sc.Check, context: Context, timeout_s: int) -> sc.Result:
    """evaluate(), given up EVAL_SPARE_S after its time limit whatever an
    evaluator does. An answer that comes after the limit is an error."""
    answer: list[sc.Result] = []

    def work() -> None:
        answer.append(sc.evaluate(check, context))

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(timeout_s + EVAL_SPARE_S)
    late = f"the check timed out after {timeout_s} s"
    if not answer:
        return sc.Result(sc.ERROR, late)
    result = answer[0]
    if (result.status != sc.ERROR and context.deadline is not None
            and time.monotonic() > context.deadline):
        return sc.Result(
            sc.ERROR, late, matched=result.matched, parts=result.parts
        )
    return result


def run(schedule_file: Path, *, now: datetime | None = None) -> str:
    """Evaluate one checked schedule and send its message if it fires.

    Returns "sent", "quiet" (evaluated, nothing sent), "claimed" (another
    runner has it) or "idle" (not enabled, not due or not checked).
    """
    from agent.lib import tick  # noqa: PLC0415

    schedule_file = Path(os.path.abspath(schedule_file))
    now = now or _utcnow()
    schedule = tick._load_and_validate_schedule(schedule_file)
    if "check" not in schedule or not schedule.get("enabled", True):
        return "idle"
    options = sc.validate_options(schedule)
    if not take_claim(schedule_file, options.check_timeout_s):
        return "claimed"
    try:
        return _run_claimed(schedule_file, now)
    finally:
        state_file(schedule_file, ".claim").unlink(missing_ok=True)


def _run_claimed(schedule_file: Path, now: datetime) -> str:
    from agent.lib import tick  # noqa: PLC0415

    # Read again under the claim: an earlier runner may just have run it.
    schedule = tick._load_and_validate_schedule(schedule_file)
    if "check" not in schedule or not schedule.get("enabled", True):
        return "idle"
    options = sc.validate_options(schedule)
    last = effective_last_run(schedule_file, schedule)
    created_at = None
    if last is None:
        created_at = datetime.fromtimestamp(
            schedule_file.stat().st_mtime, timezone.utc
        ).replace(tzinfo=None)
    if not tick._is_due({**schedule, "last_fired_at": last}, now, created_at=created_at):
        return "idle"

    recipient = str(schedule["recipient"])
    state = read_state(schedule_file)
    started = time.monotonic()
    context = _context(
        schedule_file, schedule, state, now, started + options.check_timeout_s,
        lambda pid: _note_script(schedule_file, pid),
    )
    result = _evaluate(options.check, context, options.check_timeout_s)
    duration = time.monotonic() - started

    would_send = result.status == sc.PASS and (
        options.fire_on == "pass" or state.get("last_known") != sc.PASS
    )
    send = would_send or options.check_mode == "dry_run"

    sent, note = None, None
    if options.notify:
        # A dry run never reaches the originator's phone or mail.
        send = would_send and options.check_mode != "dry_run"
        if would_send and not send:
            note = "dry run: nothing sent to the originator"
        if send:
            sent, result = _notify(schedule_file, schedule, result, now)
            send = result.status == sc.PASS
    elif send:
        recipient_dir = schedule_file.parents[2] / recipient
        message = tick._scheduled_message(schedule, now)
        if not recipient_dir.is_dir():
            note = f"recipient track '{recipient}' not found; nothing sent"
        elif message is None:
            note = "the template fails frontmatter validation; nothing sent"
        else:
            section = why_section(
                options.check, result, recipient=recipient, at=now,
                duration=duration, mode=options.check_mode,
                would_send=would_send,
            )
            inbox = recipient_dir / "inbox"
            inbox.mkdir(parents=True, exist_ok=True)
            name = f"{now.strftime('%Y-%m-%dT%H-%M-%SZ')}-{schedule['id']}.md"
            tick._atomic_write(
                inbox / name, message.rstrip("\n") + "\n\n" + section
            )
            sent = name

    # A message that could not be sent is owed: leave last_known and the
    # cursors as they were, so the next due time tries again.
    recorded = result
    owed = send and sent is None
    _record(
        schedule_file, recorded, now, duration=duration,
        mode=options.check_mode, sent=sent, note=note,
        cursors=cursors_of(result) if sent else None,
    )
    if owed:
        after = read_state(schedule_file)
        if "last_known" in state:
            after["last_known"] = state["last_known"]
        else:
            after.pop("last_known", None)
        _write_json(state_file(schedule_file, ".json"), after)

    if sent:
        # The message first, then the times: a message may repeat, none
        # is lost.
        tick._atomic_update_last_fired_at(schedule_file, now)
        if options.once:
            _set_fired_once(schedule_file)
        return "sent"
    return "quiet"


def _notify(
    schedule_file: Path, schedule: dict, result: sc.Result, now: datetime
) -> tuple[str | None, sc.Result]:
    """`notify: originator`: send what the script printed. The first line
    is the subject and the rest the body. A script that passes and prints
    nothing is an error."""
    from agent.lib import originator_notify  # noqa: PLC0415

    printed = str((result.matched or {}).get("stdout") or "").strip()
    subject, _, body = printed.partition("\n")
    if not subject:
        return None, sc.Result(
            sc.ERROR, "the script passed but printed no subject",
            matched=result.matched,
        )
    track = schedule_file.parents[1].name
    sent = originator_notify.send(
        root_of(schedule_file), subject.strip(), body.strip(), now=now,
        track=track, ident=str(schedule["id"]),
    )
    return sent, result


def evaluate_now(schedule_file: Path, *, now: datetime | None = None) -> dict:
    """Evaluate one schedule's check in the foreground (design section 10).

    Same time limit as the runner. No claim, no state, no run record, no
    cursor, no message. ``{"result": None}`` when the file has no check.
    Raises ``tick.ScheduleError`` for a file the scheduler refuses.
    """
    from agent.lib import tick  # noqa: PLC0415

    schedule_file = Path(os.path.abspath(schedule_file))
    schedule = tick._load_and_validate_schedule(schedule_file)
    if "check" not in schedule:
        return {"result": None}
    options = sc.validate_options(schedule)
    groups: list[tuple[int, str | None]] = []
    started = time.monotonic()
    context = _context(
        schedule_file, schedule, read_state(schedule_file), now or _utcnow(),
        started + options.check_timeout_s,
        lambda pid: groups.append((pid, _start_ticks(pid))),
    )
    try:
        result = _evaluate(options.check, context, options.check_timeout_s)
    finally:
        # A script runs in a group of its own, which Ctrl-C does not reach.
        for pid, began in groups:
            _kill_group(pid, began)
    recipient = str(schedule["recipient"])
    return {
        "result": result.status,
        "reason": redact(result.reason)[0],
        "duration_s": round(time.monotonic() - started, 3),
        "matched": [
            redact(line)[0]
            for line in _matched_lines(options.check, result, recipient)
        ],
        "script_errors": _clean(script_errors(result)),
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(f"usage: python -m {MODULE} <schedule file>", file=sys.stderr)
        return 2
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s")
    try:
        outcome = run(Path(args[0]))
    except Exception:  # noqa: BLE001
        logger.exception("[schedule-check] %s failed", args[0])
        return 1
    print(f"{_stamp(_utcnow())} {args[0]}: {outcome}")
    return 0


if __name__ == "__main__":
    # The daemon thread of a check that timed out must not be waited for.
    code = main()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
