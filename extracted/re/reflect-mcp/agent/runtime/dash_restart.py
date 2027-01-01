# <!-- @scry.entry
# id: code.reflect-dash-restart~5367f4da
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:deploy"
#   - "deploy"
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:voice"
#   - "voice"
#   - "reflect-dash"
#   - "restart"
#   - "react-migration"
#   - "M5"
#   - "ask-restart"
# summary: >
#   The one way to restart the reflect dashboard (bin/reflect-dash-restart,
#   React migration unit M5). Waits until no /voice ask is running, polling
#   every 15 s for up to 5 minutes, then runs systemctl --user restart
#   reflect-dash. Requests that arrive while one is waiting join it: they
#   queue on a flock and exit once a restart issued after their own request
#   time has happened, so several deploys in the same minute cause one
#   restart. If the wait runs out it restarts anyway and sends the
#   originator one message naming each ask it stopped. Called from inside
#   the dashboard (a voice ask or reflect chat), it schedules the restart in
#   its own systemd unit and returns, so the reply is sent first. Also: ask
#   kills itself, exit 143, systemd-run, inside_dashboard, --after, dash restart,
#   restart reflect-dash safely, coalesce restarts, voice-jobs.json running,
#   wait for running asks, deploy restart command, dash-restart.log,
#   last-restart timestamp, restart lost ask.
# rationale: >
#   Back-to-back deploys on 2026-12-16 each killed live voice asks
#   (lesson.reflect-dash-restart-kills-running-voice-asks~519bded5). Several
#   reflect-worker instances deploy in parallel, so waiting and coalescing
#   both matter.
# applies: >
#   restarting reflect-dash after a dashboard change, deploying dashboard or
#   voice code, debugging why a restart waited or was skipped, reading
#   dash-restart.log
# seeded_questions:
#   - "How do I restart reflect-dash without killing voice asks?"
#   - "Can a voice ask restart the dashboard?"
#   - "Why did my reflect-dash-restart exit without restarting?"
#   - "reflect-dash-restart coalesce joined restart"
#   - "Where is the dash restart log?"
# implements:
#   - "design.reflect-dashboard-react-migration~5ce94ef1#10"
# @scry.entry.end -->
"""Restart reflect-dash once no /voice ask is running; coalesce requests.

Algorithm (one call = one request):

1. Note the request time T.
2. Take an exclusive flock on ``dash-restart.lock`` (blocking). While
   another request holds it, this one waits: it has joined that restart.
3. Holding the lock, read ``last-restart``. If a restart was issued at or
   after T, the running dashboard already loaded the code this caller
   landed before asking, so exit: joined.
4. Otherwise poll the running asks every 15 s, up to 5 minutes. When none
   is running, restart. If time runs out, restart anyway and send the
   originator one message naming the asks that were running.
5. Write ``last-restart`` with the time the restart was issued, release.

From inside the dashboard: a voice ask or a reflect chat session runs in
reflect-dash's cgroup, so restarting from there kills the caller before it
replies. Such a call starts a transient systemd unit of its own, which
waits ``DEFER_S`` and then runs this command, and returns at once. The
running ask ends first, because the request waits for running asks.

Live calls: the dashboard keeps its live ElevenLabs session only in
process memory and behind login, and the record has no expiry, so there
is no reliable signal a local caller can read. This command waits on
asks only (design section 10's "where the server can tell" clause).
"""
from __future__ import annotations

from agent.lib.roots import code_root

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

POLL_S = 15.0
MAX_WAIT_S = 300.0
SERVICE = "reflect-dash"
# A chat turn is not in the ask job store; this gives its reply time to go out.
DEFER_S = 20


@dataclass
class Outcome:
    action: str                     # "restarted" | "joined" | "failed"
    waited_s: float = 0.0
    timed_out: bool = False
    stopped: list[dict] = field(default_factory=list)
    log: list[str] = field(default_factory=list)


def _iso(t: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def running_asks(jobs_file: Path) -> list[dict]:
    """Asks with status 'running' in the voice job store. Never raises."""
    try:
        data = json.loads(jobs_file.read_text())
    except (OSError, ValueError):
        return []
    jobs = data.get("jobs", data) if isinstance(data, dict) else data
    if isinstance(jobs, dict):
        jobs = list(jobs.values())
    if not isinstance(jobs, list):
        return []
    return [j for j in jobs if isinstance(j, dict) and j.get("status") == "running"]


def systemctl_restart() -> tuple[bool, str]:
    env = dict(os.environ)
    env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    p = subprocess.run(
        ["systemctl", "--user", "restart", SERVICE],
        env=env, capture_output=True, text=True,
    )
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def own_cgroup() -> str:
    try:
        return Path("/proc/self/cgroup").read_text()
    except OSError:
        return ""


def inside_dashboard(env: dict, cgroup: str) -> bool:
    """True when a restart from this process would kill its own caller."""
    return bool(env.get("REFLECT_ASK_ID")) or any(
        line.rstrip().endswith(f"/{SERVICE}.service") or f"/{SERVICE}.service/" in line
        for line in cgroup.splitlines())


def schedule_outside(root: Path, requester: str) -> tuple[bool, str]:
    """Run this command in a transient unit, outside the dashboard's cgroup."""
    env = dict(os.environ)
    env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    cmd = ["systemd-run", "--user", "--collect", "--no-block", "--quiet",
           f"--unit=reflect-dash-restart-{os.getpid()}-{int(time.time())}"]
    # The unit starts from the user manager's environment. Only who asked
    # goes over; REFLECT_ASK_ID must not.
    cmd += [f"--setenv={k}={env[k]}" for k in ("REFLECT_TRACK", "REFLECT_INSTANCE") if env.get(k)]
    cmd += [f"--setenv=REFLECT_INSTANCE_ROOT={root}"]
    cmd += ["--", str(code_root() / "bin" / "reflect-dash-restart"),
            "--reason", requester, "--after", str(DEFER_S)]
    try:
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
    except OSError as exc:
        return False, str(exc)
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def describe_ask(job: dict) -> str:
    text = " ".join(str(job.get("text") or "").split())
    if len(text) > 160:
        text = text[:157] + "..."
    return (f"- ask {job.get('job_id', '?')}, started {job.get('started_at', '?')}: "
            f"\"{text}\"")


def stopped_message(stopped: list[dict], waited_s: float, requester: str) -> str:
    lines = [
        f"reflect-dash was restarted at {_iso(time.time())} for a deploy "
        f"({requester}) after waiting {int(waited_s)} s for running asks to "
        f"finish. The wait ran out, so these asks were stopped and will show "
        f"as lost. Ask again to rerun any you still need:",
        "",
        *[describe_ask(j) for j in stopped],
    ]
    return "\n".join(lines)


def notify_originator(subject: str, body: str, summary: str) -> None:
    from agent.cli.ops.track import send_to_track  # noqa: PLC0415

    send_to_track(
        "originator", body,
        sender=os.environ.get("REFLECT_TRACK") or "reflect-worker",
        kind="report", subject=subject, summary=summary,
    )


def running_version(root: Path) -> str:
    """The version the restarted dashboard loaded: the checkout's, else the
    installed package's."""
    try:
        import tomllib  # noqa: PLC0415
        return str(tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"])
    except (OSError, KeyError, ValueError):
        pass
    try:
        from importlib.metadata import version  # noqa: PLC0415
        return version("reflect-mcp")
    except Exception:  # noqa: BLE001
        return "unknown"


def record_restart(root: Path, when: str) -> int | None:
    """Close the open dashboard-restart request, if there is one, as done."""
    from agent.cli.ops import action_request_waiters  # noqa: PLC0415
    return action_request_waiters.act_done(
        root, "dashboard-restart", f"{when}, running version {running_version(code_root())}")


def request_restart(
    state_dir: Path,
    jobs_file: Path,
    *,
    requester: str = "",
    poll_s: float = POLL_S,
    max_wait_s: float = MAX_WAIT_S,
    clock: Callable[[], float] = time.time,
    sleep: Callable[[float], None] = time.sleep,
    restart: Callable[[], tuple[bool, str]] = systemctl_restart,
    asks: Callable[[Path], list[dict]] = running_asks,
    notify: Callable[[str, str, str], None] = notify_originator,
    emit: Callable[[str], None] = print,
    record: Callable[[str], int | None] | None = None,
) -> Outcome:
    """One restart request. See the module docstring for the algorithm."""
    state_dir.mkdir(parents=True, exist_ok=True)
    out = Outcome(action="failed")

    def log(msg: str) -> None:
        line = f"{_iso(clock())} [{requester or os.getpid()}] {msg}"
        out.log.append(line)
        emit(line)
        try:
            with open(state_dir / "dash-restart.log", "a") as fh:
                fh.write(line + "\n")
        except OSError:
            pass

    t_req = clock()
    log("restart requested")
    last_file = state_dir / "last-restart"
    with open(state_dir / "dash-restart.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            last = float(last_file.read_text().strip())
        except (OSError, ValueError):
            last = 0.0
        if last >= t_req:
            out.action = "joined"
            log(f"joined: a restart was issued at {_iso(last)}, after this request")
            return out

        t0 = clock()
        running = asks(jobs_file)
        while running and clock() - t0 < max_wait_s:
            log(f"waiting: {len(running)} ask(s) running "
                f"({', '.join(str(j.get('job_id', '?')) for j in running)})")
            sleep(poll_s)
            running = asks(jobs_file)
        out.waited_s = clock() - t0
        if running:
            out.timed_out = True
            out.stopped = running
            log(f"wait ran out after {int(out.waited_s)} s; restarting anyway, "
                f"stopping {len(running)} ask(s)")
        else:
            log(f"no ask running after {int(out.waited_s)} s; restarting")

        issued = clock()
        ok, detail = restart()
        if not ok:
            log(f"restart FAILED: {detail}")
            return out
        last_file.write_text(f"{issued}\n")
        out.action = "restarted"
        log(f"restarted {SERVICE}")

    if record:      # the restart was an act tracks wait on: record it done
        try:
            n = record(f"reflect-dash was restarted at {_iso(issued)}")
            if n:
                log(f"recorded question {n} (dashboard-restart) done")
        except Exception as exc:  # noqa: BLE001 - the restart stands either way
            log(f"could not record the restart on its request: {exc}")

    if out.stopped:
        names = ", ".join(str(j.get("job_id", "?")) for j in out.stopped)
        try:
            notify(
                f"reflect-dash restart stopped {len(out.stopped)} running ask(s)",
                stopped_message(out.stopped, out.waited_s, requester or "deploy"),
                f"A deploy restarted the dashboard after a {int(out.waited_s)} s "
                f"wait, which stopped these asks: {names}. Ask again to rerun any "
                f"you still need.",
            )
            log(f"told the originator about stopped asks: {names}")
        except Exception as exc:  # noqa: BLE001
            log(f"could not message the originator: {exc}")
    return out


def main(argv: list[str] | None = None) -> int:
    from agent.lib.root import resolve_project_root  # noqa: PLC0415

    ap = argparse.ArgumentParser(
        prog="reflect-dash-restart",
        description="Restart reflect-dash once no /voice ask is running. "
        "Polls every 15 s for up to 5 minutes; concurrent requests share "
        "one restart; a timed-out wait messages the originator.",
    )
    ap.add_argument("--reason", default="", help="who or what asked (shown in the log)")
    ap.add_argument("--after", type=float, default=0.0,
                    help="seconds to wait before asking (used by the scheduled restart)")
    args = ap.parse_args(argv)
    root = resolve_project_root()
    state = root / "agent" / "runtime" / "state"
    requester = args.reason or "{}{}".format(
        os.environ.get("REFLECT_TRACK", "manual"),
        f" n{os.environ['REFLECT_INSTANCE']}" if os.environ.get("REFLECT_INSTANCE") else "",
    )
    if inside_dashboard(dict(os.environ), own_cgroup()):
        ask = os.environ.get("REFLECT_ASK_ID")
        who = f"{requester} (ask {ask})" if ask else requester
        ok, detail = schedule_outside(root, who)
        if not ok:
            print(f"could not schedule the restart, and restarting from inside "
                  f"the dashboard would kill this session: {detail}")
            return 1
        print(f"restart scheduled: it starts in {DEFER_S} s, after running asks "
              f"finish. This session runs inside the dashboard, so send your "
              f"reply now and end the turn.")
        return 0
    if args.after > 0:
        time.sleep(args.after)
    out = request_restart(state / "dash-restart", state / "voice-jobs.json",
                          requester=requester,
                          record=lambda when: record_restart(root, when))
    return 0 if out.action in ("restarted", "joined") else 1


if __name__ == "__main__":
    sys.exit(main())
