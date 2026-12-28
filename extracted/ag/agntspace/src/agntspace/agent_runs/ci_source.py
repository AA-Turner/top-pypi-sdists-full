"""GitHub Actions and self-hosted runner slots, read for the Agent runs page.

A read-only source beside the agent-run store: it polls GitHub for each
configured repository (runners, in-progress, queued and recent runs with
their jobs, today's runs, workflows) and, on Windows, the self-hosted runner
slots in a WSL distribution, and keeps the latest picture in memory for
``GET /api/agent-runs/ci``. It writes nothing anywhere and calls no LLM.

Auth, never in code or config.toml (Rule 7):
  1. a token saved through the page into the encrypted credential store
     (``CredentialStore`` service ``github``, via the existing
     ``/api/settings/credentials`` routes), sent with httpx; else
  2. the GitHub CLI (``gh api``) when it is installed and signed in — gh
     keeps its own credential and AgntSpace never reads it; else
  3. nothing: the state says what is missing and how to connect.

API budget: a GitHub token allows 5,000 calls an hour (about 83 a minute)
and is shared with every other tool using it. Jobs of a run are refetched
only when the run's ``updated_at`` changed, jobs of finished runs are kept
for the day, and when the remaining limit falls under a floor the poll
cadence stretches until the window resets.

Job location: a job whose labels include ``self-hosted``, or that ran on a
runner registered to the repository, is ``pc``; a skipped job that never got
a runner is ``none``; everything else is ``cloud``.

Repeat mistakes (``repeats.py``): every failed job keeps the step that failed
(from the jobs call already made) and, read once per job, its first
informative error annotation. Failures of the last ``WINDOW_DAYS`` days (the
stored runs plus today's) are grouped by signature; the repository's lessons
are read through GraphQL by blob id and matched against the repeats.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import contextlib
import copy
import json
import logging
import re
import sys
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from agntspace.agent_runs import job_code
from agntspace.agent_runs.ci_store import RETENTION_DAYS
from agntspace.agent_runs.continuous import ContinuousLearning
from agntspace.agent_runs.github_app import FEATURES, AppError, GitHubApp
from agntspace.agent_runs.kpis import DAY_LEARNING, TREND_DAYS, learning_snapshot, stored_day
from agntspace.agent_runs.kpis import compute as compute_kpis
from agntspace.agent_runs.kpis import observed as kpi_day_observed
from agntspace.agent_runs.repeats import (
    LESSON_ENTRIES_MAX,
    LESSON_TEXT_MAX,
    LESSON_TOTAL_MAX,
    LESSONS_LEARNED,
    LOG_TAIL_CHARS,
    WINDOW_DAYS,
    error_from_log,
    error_of,
    failed_step_of,
    lesson_for_failure,
    lesson_stats,
    live_lessons,
    parse_lessons,
    repeat_failures,
    served_summary,
    summary_jobs_of,
)
from agntspace.agent_runs.repeats import for_page as repeats_for_page
from agntspace.infra.pii_redaction import redact
from agntspace.integrations.gh_cli import find_gh

log = logging.getLogger(__name__)

# arch:deterministic — poll cadence (seconds), sized to the shared 5,000/h budget
LIVE_EVERY_S = 30
# arch:deterministic — active runs whose jobs are read per live poll (each needs one jobs call when it changed)
LIVE_MAX_RUNS = 40
TODAY_EVERY_S = 60
# arch:deterministic — a run that finishes today may have been created yesterday (it waited in the queue), so
# "today" reads runs created from this many hours before midnight and keeps those still active or finished today
TODAY_LOOKBACK_H = 24
TODAY_MAX_PAGES = 8
LOCAL_EVERY_S = 5
# One job's running code is read at most this often, however many pages show it.
CODE_EVERY_S = 4
# How long an answer waits for the runner's log before it is sent without it.
LOG_WAIT_S = 1.5
# arch:deterministic — a WSL distribution's good read is kept on automation.db when its runners change, and
# otherwise refreshed this often (s), so "last read" after a restart is at most this old without a write per poll
LOCAL_READ_REFRESH_S = 900
# arch:deterministic — the name a failed WSL listing is reported under when no distribution can be named
WSL_SOURCE = "WSL"
WORKFLOWS_EVERY_S = 600
# arch:deterministic — finished-run job lists fetched per "today" cycle; more
# while the hourly budget is comfortable so the job-time bar fills quickly
JOB_FETCHES_PER_CYCLE = 10
JOB_FETCHES_WHEN_BUDGET_OK = 30
BUDGET_OK = 2000
# arch:deterministic — below this many remaining calls the cadence stretches
RATE_FLOOR = 600
# arch:deterministic — the list answers kept with their ETag, so asking again costs nothing while nothing changed:
# GitHub answers "304 Not Modified" and does not count it against the 5,000/h limit. Measured 2026-11-21: 182 of
# 200 repeated live list calls came back 304, while those lists alone cost ~3,000 calls an hour. A page of 100
# runs is ~1.3 MB, so the cache holds every live and today list and drops the least recently used beyond this.
ETAG_CACHE_BYTES = 32 * 1024 * 1024
# arch:deterministic — how long a failed `gh auth token` is not asked again (s); `gh api` serves meanwhile
GH_TOKEN_RETRY_S = 600
# arch:deterministic — no repository and no distribution name is assumed. Until
# the user picks repositories in Sources, the page follows the repositories its
# detected runner slots are registered to; "auto" finds every running WSL
# distribution that holds runner services (Windows), or the machine's own
# runner services (Linux systemd, macOS launchd, Windows services).
AUTO_DISTRO = "auto"
# arch:deterministic — repositories followed at once. 5 dropped the owner's sixth
# runner repository (2026-11-30) and left its runner unreadable. Measured at 5
# repositories: about 400 charged GitHub calls an hour of 5,000 (unchanged lists
# come back as free 304s), so 8 stays well inside the budget; polling also slows
# when the budget runs low (_stretch).
MAX_REPOS = 8
# arch:deterministic — repeat mistakes: failures regrouped this often (s), lessons re-listed this often (s)
REPEATS_EVERY_S = 120
LESSONS_EVERY_S = 600
# arch:deterministic — the stored window of finished runs is re-read from ci_store this often (s)
HISTORY_RELOAD_S = 1800
# arch:deterministic — CI KPI trends: recomputed this often (s); the gating jobs re-read this often (s)
KPIS_EVERY_S = 600
GATING_EVERY_S = 6 * 3600
# arch:deterministic — run-list pages read once a day to give stored runs their attempt number
KPI_RUN_PAGES = 30
# arch:deterministic — first-attempt job lists of rerun runs read per pass; more while the budget is comfortable
KPI_ATTEMPT_READS = 10
KPI_ATTEMPT_READS_WHEN_BUDGET_OK = 30
# arch:deterministic — stale kept runs (rerun after they were kept) whose jobs are read again per daily refresh
KPI_STALE_RUN_READS = 40
# arch:deterministic — earlier days read once from GitHub, newest first, so an install or an upgrade does not
# wait weeks for its trends. One day short of the kept window, so nothing read is pruned at once.
BACKFILL_DAYS = RETENTION_DAYS - 1
BACKFILL_EVERY_S = 60
# arch:deterministic — job lists read per backfill pass, and only while more than BACKFILL_FLOOR calls are left
# this hour: the backfill spends only what the live page leaves over (it counts as comfortable above BUDGET_OK),
# and otherwise waits for the next hour. Measured 2026-11-21: live polling of a busy queue used ~3,000 calls in
# 37 minutes, so a busy repository's days are read over many hours, mostly early in each hour.
BACKFILL_JOB_READS = 40
BACKFILL_FLOOR = BUDGET_OK
# arch:deterministic — GitHub returns at most 1,000 runs for one filtered listing
BACKFILL_MAX_PAGES = 10
# arch:deterministic — failed-job reads per pass (an error annotation, or the jobs list of a run kept
# before steps were); more while the hourly budget is comfortable
# arch:deterministic — version of the log reader (``repeats.error_from_log``). A job whose log was read by an older
# reader and gave no error line is read once more: 2 reads the reason a script prints before GitHub's wrapper.
LOG_READER = 2
ERROR_READS_PER_POLL = 10
ERROR_READS_WHEN_BUDGET_OK = 30
# arch:deterministic — where repositories keep lessons: one file of dated sections with monthly
# archives, or a folder with one file per lesson; read by blob id through GraphQL, or through REST
# when GraphQL would cut the text short
LESSON_FILE = "tasks/lessons.md"
LESSON_ARCHIVE_DIR = "tasks/archive"
LESSON_DIR = "docs/lessons"
LESSON_FILES_MAX = 2000  # arch:deterministic — lesson files read per repository
LESSON_BATCH_BYTES = 600_000  # arch:deterministic — blob text asked for in one GraphQL request
LESSON_BATCH_FILES = 80  # arch:deterministic — blobs asked for in one GraphQL request
LESSON_GRAPHQL_TEXT_MAX = 500_000  # arch:deterministic — GitHub's GraphQL cuts blob text near 512 KB; larger files are read through REST
_ARCHIVE_NAME = re.compile(r"^lessons-\d{4}-\d{2}\.md$")
_OID = re.compile(r"^[0-9a-f]{40}$")
_REPO_RE =re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_DISTRO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
CREDENTIAL_SERVICE = "github"

# arch:deterministic — read-only probe of the runner distribution, run there
# with ``python3 -I -``. It finds every runner service by its launcher
# (ExecStart ends in runsvc.sh), whichever repository or organisation it is
# registered to, and reads each slot's runner name and GitHub URL from its
# .runner file. A slot's own account can write that directory, so the read
# never follows a link, accepts only a regular file and stops at 64 KiB.
LOCAL_SCRIPT = r'''
import os, re, stat, subprocess
def sh(args, timeout=10):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""
def read_runner(directory):
    try:
        slot = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        return "", ""
    try:
        fd = os.open(".runner", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=slot)
    except OSError:
        os.close(slot)
        return "", ""
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return "", ""
        text = os.read(fd, 65536).decode("utf-8-sig", errors="replace")
    finally:
        os.close(fd)
        os.close(slot)
    name = re.search(r'"agentName"\s*:\s*"([^"\s]{1,100})"', text)
    url = re.search(r'"gitHubUrl"\s*:\s*"(https://[^"\s]{1,200})"', text)
    return (name.group(1) if name else ""), (url.group(1) if url else "")
def number(value):
    return value if value.isdigit() else "-"
print("##UPTIME")
print(open("/proc/uptime").read().strip())
print(open("/proc/loadavg").read().strip())
print("##MEM")
mem = sh(["free", "-m"]).splitlines()
print(mem[1] if len(mem) > 1 else "")
print("##CPUS")
print(len(os.sched_getaffinity(0)))
print("##HOST")
print(os.uname().nodename)
units = [line.split()[0] for line in sh(["systemctl", "list-units", "--type=service", "--all", "--no-legend", "--plain"]).splitlines() if line.strip()]
props = ["Id", "ExecStart", "WorkingDirectory", "ActiveState", "MemoryCurrent", "MemoryMax"]
show = sh(["systemctl", "show", *[arg for prop in props for arg in ("-p", prop)], *units], 20) if units else ""
slots = []
for block in show.split("\n\n"):
    fields = dict(line.split("=", 1) for line in block.splitlines() if "=" in line)
    if "runsvc.sh" not in fields.get("ExecStart", ""):
        continue
    name, url = read_runner(fields.get("WorkingDirectory", ""))
    slots.append((url, name, fields))
for url, name, fields in sorted(slots, key=lambda s: (s[0], s[1], s[2].get("Id", ""))):
    unit = fields.get("Id", "")
    print("##SLOT", unit, fields.get("ActiveState", "unknown"), number(fields.get("MemoryCurrent", "")),
          number(fields.get("MemoryMax", "")), name or "-", url or "-")
    lines = [line for line in sh(["journalctl", "-u", unit, "-n", "60", "--no-pager", "-o", "cat"]).splitlines()
             if re.search(r"Running job|completed with result|Listening for Jobs|Exiting", line)]
    for line in lines[-8:]:
        print(line)
'''

# arch:deterministic — the same report from macOS, where `svc.sh install` puts
# each runner in a launchd agent (~/Library/LaunchAgents/actions.runner.*.plist)
# that writes its console to ~/Library/Logs/<label>/stdout.log.
MAC_SCRIPT = r'''
import glob, os, plistlib, re, subprocess, time
def sh(args, timeout=10):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""
def read_runner(directory):
    try:
        with open(os.path.join(directory, ".runner"), "rb") as f:
            text = f.read(65536).decode("utf-8-sig", errors="replace")
    except OSError:
        return "", ""
    name = re.search(r'"agentName"\s*:\s*"([^"\s]{1,100})"', text)
    url = re.search(r'"gitHubUrl"\s*:\s*"(https://[^"\s]{1,200})"', text)
    return (name.group(1) if name else ""), (url.group(1) if url else "")
print("##UPTIME")
boot = re.search(r"sec = (\d+)", sh(["sysctl", "-n", "kern.boottime"]))
print(f"{time.time() - int(boot.group(1)):.0f}" if boot else "0")
print(" ".join(f"{x:.2f}" for x in os.getloadavg()))
print("##MEM")
total = sh(["sysctl", "-n", "hw.memsize"]).strip()
print(f"Mem: {int(total) // 1048576} 0" if total.isdigit() else "")
print("##CPUS")
print(os.cpu_count() or 0)
print("##HOST")
print(os.uname().nodename)
for plist in sorted(glob.glob(os.path.expanduser("~/Library/LaunchAgents/actions.runner.*.plist"))):
    try:
        with open(plist, "rb") as f:
            info = plistlib.load(f)
    except Exception:
        continue
    label = str(info.get("Label", ""))
    name, url = read_runner(str(info.get("WorkingDirectory", "")))
    listed = sh(["launchctl", "list", label])
    active = "active" if re.search(r'"PID" = \d+', listed) else "inactive"
    print("##SLOT", label, active, "-", "-", name or "-", url or "-")
    try:
        with open(os.path.expanduser(f"~/Library/Logs/{label}/stdout.log"), errors="replace") as f:
            lines = [l.strip() for l in f.readlines()[-400:]]
    except OSError:
        lines = []
    lines = [l for l in lines if re.search(r"Running job|completed with result|Listening for Jobs|Exiting", l)]
    for line in lines[-8:]:
        print(line)
'''


def _runner_file(directory: Path) -> tuple[str, str]:
    """Runner name and GitHub URL from a Windows runner folder's ``.runner``."""
    try:
        text = (directory / ".runner").read_bytes()[:65536].decode("utf-8-sig", errors="replace")
    except OSError:
        return "", ""
    name = re.search(r'"agentName"\s*:\s*"([^"\s]{1,100})"', text)
    url = re.search(r'"gitHubUrl"\s*:\s*"(https://[^"\s]{1,200})"', text)
    return (name.group(1) if name else ""), (url.group(1) if url else "")


def windows_service_slots(services: list[dict]) -> list[dict]:
    """Slots from the Windows services that ``config.cmd --runasservice`` installs.

    ``services`` are ``Win32_Service`` rows (Name, State, PathName). The
    service runs ``<runner>\\bin\\RunnerService.exe``, and ``.runner`` sits in
    ``<runner>``. A Windows service has no console log to read, so the slot
    reports whether it runs, not which job it holds.
    """
    slots = []
    for svc in services:
        unit = str(svc.get("Name") or "")
        if not unit.lower().startswith("actions.runner."):
            continue
        path = str(svc.get("PathName") or "").strip()
        exe = path[1:path.find('"', 1)] if path.startswith('"') else path.split(" ")[0]
        folder = Path(exe.replace("\\", "/")).parent.parent if exe else None
        name, url = _runner_file(folder) if folder else ("", "")
        repo = repo_of_url(url or None)
        if not name:
            # `.runner` is often readable only by the runner's own account. The
            # service is named actions.runner.<scope>.<runner>, where <scope> is
            # the organisation, or <owner>-<repository>; with one hyphen that
            # split is certain, with more it is not and the repository stays unknown.
            parts = unit.split(".", 3)
            if len(parts) == 4:
                scope, name = parts[2], parts[3]
                if scope.count("-") == 1:
                    repo = scope.replace("-", "/")
                elif "-" not in scope:
                    repo = scope
        slots.append({
            "unit": unit, "slot": "", "active": "active" if str(svc.get("State")) == "Running" else "inactive",
            "events": [], "current": None, "memory_bytes": None, "memory_max_bytes": None,
            "name": name or None, "url": url or None, "repo": repo or None,
        })
    return slots


def slots_with_github_jobs(slots: list[dict], repo_states: list[dict]) -> list[dict]:
    """The slots, each with the job GitHub says its runner is running.

    A slot's own console log names its job on Linux and macOS, but a Windows
    service runner has no log to read, and a log can lag. GitHub's job list
    names the runner of every running job, so a slot without a job from its
    log takes the one GitHub reports for its runner name. Copies; the
    probe's own data is left as it is.
    """
    running: dict[str, dict] = {}
    for st in repo_states:
        for run in st.get("live") or []:
            for job in run.get("jobs") or []:
                if job.get("status") == "in_progress" and job.get("runner"):
                    running[str(job["runner"])] = {"job": job.get("name") or "", "since": job.get("started"), "from": "github"}
    out = []
    for slot in slots:
        found = running.get(str(slot.get("name") or ""))
        if found and not slot.get("current"):
            slot = {**slot, "current": found}
        out.append(slot)
    return out


def runners_with_github_jobs(runners: list[dict], repo_states: list[dict]) -> list[dict]:
    """A joined machine's runners, each with the job GitHub says it is running.

    A joined machine reports whether a runner's process runs, not which job it
    holds, so the job comes from GitHub's job list. Each runner gets
    ``current`` (the job, or None) and ``jobs_read``: whether the job list of
    the runner's own repository was read without an error. Only then does "no
    job" mean idle; an organisation runner takes jobs from repositories this
    hub may not read, so without a job its state is not known. A runner name
    is unique inside one repository or organisation, not across them, so a job
    counts only when it comes from a repository the runner serves.

    ``github_status`` is what GitHub's runner list says (``online`` /
    ``offline``), or None when this hub has no such list entry: an organisation
    runner, an unread repository, or a list it may not read. GitHub sees the
    runner itself, so the status holds while the machine is out of touch with
    this hub (2026-12-07: the Mac's runners took jobs for an hour while the
    page drew them Offline). Copies.
    """
    out = []
    for runner in runners:
        name = str(runner.get("name") or "")
        current: dict | None = None
        read = False
        github_status: str | None = None
        for st in repo_states:
            relation = slot_relation(runner, str(st.get("repo") or ""))
            if relation is None:
                continue
            if relation == "repo":
                # A runner name is unique inside its repository; an organisation
                # runner is not in a repository's list, so it is not looked up there.
                for listed in st.get("runners") or []:
                    if name and listed.get("name") == name and listed.get("status") in ("online", "offline"):
                        github_status = str(listed["status"])
            if relation == "repo" and (st.get("at") or {}).get("live") and "live" not in (st.get("errors") or {}):
                read = True
            for run in st.get("live") or []:
                for job in run.get("jobs") or []:
                    if job.get("status") == "in_progress" and name and str(job.get("runner") or "") == name:
                        current = {"job": job.get("name") or "", "since": job.get("started"), "from": "github"}
        out.append({**runner, "current": current, "jobs_read": read or current is not None, "github_status": github_status})
    return out


def repos_from_slots(slots: list[dict]) -> list[str]:
    """Repositories the slots are registered to, in slot order, without duplicates.

    An organisation slot names no repository, so it adds none.
    """
    out: list[str] = []
    for slot in slots:
        repo = slot.get("repo") or ""
        if valid_repo(repo) and repo.lower() not in {r.lower() for r in out}:
            out.append(repo)
    return out


def _runner_signature(probe: dict) -> str:
    """Which runners a read found and what they serve, without job or load: equal when nothing changed."""
    slots = probe.get("slots") or []
    return json.dumps(sorted(
        [str(s.get("unit") or ""), str(s.get("name") or ""), str(s.get("repo") or "")] for s in slots
    ))


class RunnerReadError(RuntimeError):
    """This computer's runners could not be read; ``reason`` is stable for the page.

    ``timeout``: the read did not answer in time (a very busy computer);
    ``no_output``: a distribution answered without the runner report;
    ``list_failed``: Windows did not say which WSL distributions it has.
    """

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


class GitHubError(RuntimeError):
    """A GitHub call failed; ``code`` is stable for the page."""

    def __init__(self, code: str, message: str, *, status: int | None = None) -> None:
        self.status = status
        super().__init__(message)
        self.code = code


_CONDITIONAL = re.compile(  # arch:deterministic — GitHub REST paths the polls ask again unchanged
    r"^repos/[^/]+/[^/?]+(?:"
    r"|/actions/runs\?.*|/actions/runners|/actions/workflows\?.*|/rules/branches/.+|/contents/\.github/.+)$"
)


def conditional(endpoint: str) -> bool:
    """Is this an endpoint the polls ask again, so its answer is kept with its ETag?"""
    return bool(_CONDITIONAL.match(endpoint))


def valid_repo(repo: str) -> bool:
    return bool(_REPO_RE.match(repo or ""))


def valid_distro(name: str) -> bool:
    return bool(_DISTRO_RE.match(name or ""))


# ── pure shaping (unit-tested) ──────────────────────────────────────────


def location_of(job: dict, runner_names: set[str]) -> str:
    labels = [str(label).lower() for label in (job.get("labels") or [])]
    if "self-hosted" in labels or (job.get("runner_name") and job["runner_name"] in runner_names):
        return "pc"
    if job.get("conclusion") == "skipped" and not job.get("runner_name"):
        return "none"
    return "cloud"


PLACES = ("pc", "machine", "cloud")  # arch:deterministic — this computer, the user's other machines, GitHub's own


def place_of(job: dict, here: set[str] | None) -> str | None:
    """The machine a job is on: ``pc``, ``machine``, ``cloud``, or None while no runner has taken it.

    GitHub calls every runner of one's own self-hosted, so ``location_of`` files
    them all under ``pc``. ``here`` holds the runners on this computer: one that
    is not among them is on another machine. None means this computer's runners
    are not known, and then the job stays under ``pc``.
    """
    where = job.get("location")
    if where not in ("pc", "cloud") or not job.get("runner") or job.get("status") in _WAITING:
        return None
    return "machine" if where == "pc" and here is not None and job["runner"] not in here else where


def lessons_kept(read_from: list[str]) -> bool:
    """Whether the repository keeps lessons where a new one is added: the lessons file or the lessons folder.
    A repository with neither has nothing to open; its first lesson starts the lessons file."""
    return LESSONS_LEARNED in read_from or LESSON_FILE in read_from or f"{LESSON_DIR}/" in read_from


def lessons_home(read_from: list[str]) -> str:
    """Where a new lesson of this repository goes: the lessons file when it keeps one, else its lessons
    folder when it keeps lessons one per file (``docs/lessons/``), else the lessons file to start."""
    if LESSONS_LEARNED in read_from and LESSON_FILE not in read_from:
        return LESSONS_LEARNED
    if LESSON_FILE in read_from or f"{LESSON_DIR}/" not in read_from:
        return LESSON_FILE
    return LESSON_DIR


def slim_run(r: dict) -> dict:
    return {
        "id": r.get("id"), "workflow_id": r.get("workflow_id"), "name": r.get("name"),
        "title": r.get("display_title"), "branch": r.get("head_branch"), "event": r.get("event"),
        "status": r.get("status"), "conclusion": r.get("conclusion"), "url": r.get("html_url"),
        "prs": [p.get("number") for p in (r.get("pull_requests") or [])], "actor": (r.get("actor") or {}).get("login"),
        "created": r.get("created_at"), "updated": r.get("updated_at"), "started": r.get("run_started_at"),
        # Which attempt this row's jobs belong to, and the commit: first-try pass rate and flake rate need them.
        "attempt": r.get("run_attempt"), "head_sha": r.get("head_sha"),
    }


def slim_job(j: dict, runner_names: set[str]) -> dict:
    return {
        "id": j.get("id"),
        "name": j.get("name"), "status": j.get("status"), "conclusion": j.get("conclusion"),
        "runner": j.get("runner_name"), "labels": j.get("labels") or [], "started": j.get("started_at"),
        "completed": j.get("completed_at"), "url": j.get("html_url"), "location": location_of(j, runner_names),
        "created": j.get("created_at"),
        "successful_steps": [step["name"] for step in (j.get("steps") or [])
                             if step.get("name") and step.get("conclusion") == "success"],
        # The step that failed, for repeat mistakes; read from the same jobs call.
        "failed_step": failed_step_of(j) if j.get("conclusion") == "failure" else None,
    }


def _minutes(a: str | None, b: str | None) -> float:
    if not a or not b:
        return 0.0
    try:
        return max(0.0, (datetime.fromisoformat(b.replace("Z", "+00:00")) - datetime.fromisoformat(a.replace("Z", "+00:00"))).total_seconds() / 60)
    except ValueError:
        return 0.0


def _median(xs: list[float]) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


_NOT_COUNTED = ("skipped", "cancelled", "neutral")  # arch:deterministic — GitHub conclusion vocabulary


def _pct(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, round(q * (len(s) - 1))))]


def _local_hour(iso: str, tz_hour: Callable[[str], int] | None) -> int | None:
    if not iso:
        return None
    if tz_hour is not None:
        return tz_hour(iso)
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).hour
    except ValueError:
        return None


def _today_job(job: dict, since: str | None) -> bool:
    """A job counts for today unless it never started or finished before midnight (its run started yesterday).

    GitHub gives a job that only waits a start time too, so callers ask
    ``place_of`` first: a job no runner took has no job time (2026-12-27: 20
    waiting jobs read as 11 hours of work in the day's first 37 minutes).
    """
    return bool(job.get("started")) and not (since and job.get("completed") and job["completed"] < since)


def _today_start(job: dict, since: str | None) -> str:
    """Job time counts from midnight for a job that started before it."""
    started = job["started"]
    return max(started, since) if since else started


def place_stats(
    runs: list[dict], now_iso: str, tz_hour: Callable[[str], int] | None = None, since: str | None = None,
    here: set[str] | None = None,
) -> dict:
    """This PC, the user's other machines and GitHub cloud (``place_of``), from the jobs of today's runs that are known.

    Per place: jobs, job minutes, passed / failed / cancelled jobs, median and
    90th-percentile job minutes, median seconds a job waited for a runner
    (``started - created``), job minutes per local hour, the heaviest job
    names (matrix legs folded) and the latest finished jobs.
    """
    out: dict[str, Any] = {}
    for where in PLACES:
        jobs = [
            {**j, "workflow": r.get("name"), "run_url": r.get("url"), "prs": r.get("prs") or []}
            for r in runs for j in (r.get("jobs") or [])
            if place_of(j, here) == where and _today_job(j, since)
        ]
        durations = [_minutes(_today_start(j, since), j.get("completed") or now_iso) for j in jobs]
        finished = [j for j in jobs if j.get("status") == "completed"]
        waits = [
            _minutes(j["created"], j["started"]) * 60 for j in jobs
            if j.get("created") and j.get("started")
        ]
        hourly = [0.0] * 24
        heavy: dict[str, dict] = {}
        for j, mins in zip(jobs, durations, strict=True):
            hour = _local_hour(_today_start(j, since), tz_hour)
            if hour is not None:
                hourly[hour] += mins
            key = re.sub(r"\s*\([^)]*\)$", "", str(j.get("name") or ""))
            h = heavy.setdefault(key, {"name": key, "workflow": j.get("workflow"), "jobs": 0, "minutes": 0.0, "failed": 0})
            h["jobs"] += 1
            h["minutes"] += mins
            if j.get("conclusion") == "failure":
                h["failed"] += 1
        latest = sorted(finished, key=lambda j: j.get("completed") or "", reverse=True)[:12]
        counted = [j for j in finished if j.get("conclusion") not in _NOT_COUNTED]
        out[where] = {
            "jobs": len(jobs),
            "minutes": round(sum(durations), 1),
            "passed": sum(1 for j in finished if j.get("conclusion") == "success"),
            "failed": sum(1 for j in finished if j.get("conclusion") == "failure"),
            "cancelled": sum(1 for j in finished if j.get("conclusion") == "cancelled"),
            "pass_rate": (sum(1 for j in counted if j.get("conclusion") == "success") / len(counted)) if counted else None,
            "median_minutes": _median([d for j, d in zip(jobs, durations, strict=True) if j.get("status") == "completed"]),
            "p90_minutes": _pct([d for j, d in zip(jobs, durations, strict=True) if j.get("status") == "completed"], 0.9),
            "median_wait_s": _median(waits),
            "p90_wait_s": _pct(waits, 0.9),
            "hourly_minutes": [round(m, 1) for m in hourly],
            "heaviest": sorted(
                ({**h, "minutes": round(h["minutes"], 1)} for h in heavy.values()), key=lambda h: -h["minutes"],
            )[:6],
            "latest": [
                {
                    "name": j.get("name"), "workflow": j.get("workflow"), "conclusion": j.get("conclusion"),
                    "runner": j.get("runner"), "started": j.get("started"), "completed": j.get("completed"),
                    "url": j.get("url"), "prs": j.get("prs"),
                }
                for j in latest
            ],
        }
    return out


def summarize_today(
    runs: list[dict], since: str, now_iso: str, tz_hour: Callable[[str], int] | None = None, here: set[str] | None = None,
) -> dict:
    """Today's totals, job time by place (``place_of``) and per-workflow rows."""
    finished = [r for r in runs if r["status"] == "completed"]
    counted = [r for r in finished if r.get("conclusion") not in _NOT_COUNTED]
    passed = sum(1 for r in counted if r.get("conclusion") == "success")
    loc: dict[str, dict] = {where: {"minutes": 0.0, "jobs": 0} for where in PLACES}
    runs_with_jobs = 0
    by_wf: dict[Any, dict] = {}
    for r in runs:
        w = by_wf.setdefault(r.get("workflow_id"), {
            "workflow_id": r.get("workflow_id"), "name": r.get("name"), "runs": 0, "passed": 0, "failed": 0,
            "running": 0, "durations": [], "jobs_at": {where: set() for where in PLACES}, "last": None,
        })
        w["runs"] += 1
        # A run is running while one of its jobs is; one whose jobs all wait is not. Jobs not read: GitHub's word.
        if any(j.get("status") == "in_progress" for j in r["jobs"]) if r.get("jobs") else r["status"] == "in_progress":
            w["running"] += 1
        elif r.get("conclusion") == "success":
            w["passed"] += 1
        elif r.get("conclusion") not in _NOT_COUNTED:
            w["failed"] += 1
        if r["status"] == "completed" and r.get("started"):
            w["durations"].append(_minutes(r["started"], r.get("updated")))
        if w["last"] is None or (r.get("created") or "") > (w["last"].get("created") or ""):
            w["last"] = r
        if r.get("jobs") is not None:
            runs_with_jobs += 1
            for j in r["jobs"]:
                where = place_of(j, here)
                if where is None:
                    continue
                # "unit-tests (4)" is one matrix leg of "unit-tests": name the job once.
                w["jobs_at"][where].add(re.sub(r"\s*\([^)]*\)$", "", str(j.get("name") or "")))
                if _today_job(j, since):
                    loc[where]["jobs"] += 1
                    loc[where]["minutes"] += _minutes(_today_start(j, since), j.get("completed") or now_iso)
    workflows = sorted(
        (
            {
                "workflow_id": w["workflow_id"], "name": w["name"], "runs": w["runs"], "passed": w["passed"],
                "failed": w["failed"], "running": w["running"], "median_minutes": _median(w["durations"]),
                "jobs_at": {k: sorted(v) for k, v in w["jobs_at"].items()},
                "last": w["last"] and {k: w["last"].get(k) for k in ("status", "conclusion", "url", "created", "title")},
            }
            for w in by_wf.values()
        ),
        key=lambda w: -w["runs"],
    )
    return {
        "since": since, "runs": len(runs), "finished": len(finished), "passed": passed,
        "failed": len(counted) - passed, "success_rate": (passed / len(counted)) if counted else None,
        "locations": {k: {"minutes": round(v["minutes"], 1), "jobs": v["jobs"]} for k, v in loc.items()},
        "runs_with_jobs": runs_with_jobs, "workflows": workflows,
        "places": place_stats(runs, now_iso, tz_hour, since, here),
    }


# Remaining time per pull request -----------------------------------------

DEFAULT_JOB_MINUTES = 5.0  # a job with no history today
MIN_LEFT_MINUTES = 0.5  # a running job past its typical length still has some left
_WAITING = ("queued", "waiting", "pending", "requested")  # arch:deterministic — GitHub job status vocabulary


def _job_base(name: Any) -> str:
    """``unit-tests (4)`` is one matrix leg of ``unit-tests``."""
    return re.sub(r"\s*\([^)]*\)$", "", str(name or ""))


def job_typicals(runs: list[dict]) -> dict:
    """Typical job length in minutes (median and 90th percentile) from finished jobs.

    Looked up most specific first: the job in its workflow, the job name in
    any workflow, the workflow's jobs, then every job. Skipped and cancelled
    jobs say nothing about how long a job takes and are left out.
    """
    tables: dict[str, dict[str, list[float]]] = {"job": {}, "name": {}, "workflow": {}}
    every: list[float] = []
    for r in runs:
        for j in r.get("jobs") or []:
            if j.get("status") != "completed" or j.get("conclusion") in ("skipped", "cancelled"):
                continue
            if not j.get("started") or not j.get("completed"):
                continue
            mins = _minutes(j["started"], j["completed"])
            name, wf = _job_base(j.get("name")), str(r.get("name") or "")
            tables["job"].setdefault(f"{wf}\x1f{name}", []).append(mins)
            tables["name"].setdefault(name, []).append(mins)
            tables["workflow"].setdefault(wf, []).append(mins)
            every.append(mins)

    def pair(xs: list[float]) -> list[float]:
        return [round(_median(xs) or 0.0, 2), round(_pct(xs, 0.9) or 0.0, 2)]

    out: dict[str, Any] = {k: {key: pair(xs) for key, xs in t.items()} for k, t in tables.items()}
    out["all"] = pair(every) if every else None
    out["samples"] = len(every)
    return out


def _typical(typicals: dict, workflow: str, name: str) -> tuple[float, float, bool]:
    for table, key in (("job", f"{workflow}\x1f{name}"), ("name", name), ("workflow", workflow)):
        found = (typicals.get(table) or {}).get(key)
        if found:
            return found[0], max(found[0], found[1]), True
    every = typicals.get("all")
    if every:
        return every[0], max(every[0], every[1]), False
    return DEFAULT_JOB_MINUTES, DEFAULT_JOB_MINUTES * 2, False


def pr_estimates(
    live: list[dict], typicals: dict, runners: list[dict], now_iso: str, local_slots: int = 0,
) -> list[dict]:
    """Minutes left per pull request, by replaying the queue on the runners.

    Each unfinished job takes its typical length (a running job: what is left
    of it). Self-hosted jobs wait in the order GitHub queued them for the
    first free slot of the online self-hosted runners (or the slots seen on
    this PC); GitHub-hosted jobs start at once. A PR is ready when its last
    job ends. Run twice, with median and with 90th-percentile lengths, for a
    range. Jobs that start only after others (``needs``) are treated as
    queued now, so the estimate leans short when such jobs are still to come.
    """
    now = now_iso
    online = sum(
        1 for r in runners
        if r.get("status") == "online" and "self-hosted" in [str(x).lower() for x in r.get("labels") or []]
    )
    slots = online or local_slots
    jobs: list[dict] = []
    for run in live:
        for j in run.get("jobs") or []:
            status = j.get("status")
            if status != "in_progress" and status not in _WAITING:
                continue
            med, p90, known = _typical(typicals, str(run.get("name") or ""), _job_base(j.get("name")))
            jobs.append({
                "run": run, "job": j, "med": med, "p90": p90, "known": known,
                "running": status == "in_progress",
                "pc": j.get("location") == "pc" or "self-hosted" in [str(x).lower() for x in j.get("labels") or []],
                "elapsed": _minutes(j.get("started"), now) if status == "in_progress" else 0.0,
                "order": (j.get("created") or run.get("created") or "", run.get("id") or 0),
            })

    def left(job: dict, length: str) -> float:
        if not job["running"]:
            return job[length]
        rest = job[length] - job["elapsed"]
        if rest < MIN_LEFT_MINUTES and length == "med":
            rest = job["p90"] - job["elapsed"]  # past its median: it runs long, not done
        return max(rest, MIN_LEFT_MINUTES)

    def simulate(length: str) -> list[float | None]:
        ends: list[float | None] = [None] * len(jobs)
        free: list[float] = []
        for i, x in enumerate(jobs):
            if x["running"] or not x["pc"]:
                ends[i] = left(x, length)
                if x["pc"]:
                    free.append(ends[i])  # a busy slot frees when its job ends
        free += [0.0] * max(0, slots - len(free))
        free.sort()
        if not free:
            return ends  # no self-hosted runner online: queued PC jobs cannot be estimated
        for i in queue:
            end = free.pop(0) + jobs[i][length]
            ends[i] = end
            free.append(end)
            free.sort()
        return ends

    queue = sorted((i for i, x in enumerate(jobs) if x["pc"] and not x["running"]), key=lambda i: jobs[i]["order"])
    med_ends, p90_ends = simulate("med"), simulate("p90")
    by_pr: dict[int, list[int]] = {}
    for i, x in enumerate(jobs):
        for pr in x["run"].get("prs") or []:
            by_pr.setdefault(pr, []).append(i)
    base = datetime.fromisoformat(now.replace("Z", "+00:00"))
    out = []
    for pr, idx in by_pr.items():
        waiting = [i for i in idx if not jobs[i]["running"]]
        first_queued = min((queue.index(i) for i in waiting if i in queue), default=None)
        unknown = any(med_ends[i] is None for i in idx)
        med = None if unknown else max(med_ends[i] or 0.0 for i in idx)
        p90 = None if unknown else max(p90_ends[i] or 0.0 for i in idx)
        runs = {jobs[i]["run"].get("id"): jobs[i]["run"] for i in idx}
        out.append({
            "pr": pr,
            "title": next((r.get("title") for r in runs.values() if r.get("title")), ""),
            "branch": next((r.get("branch") for r in runs.values() if r.get("branch")), ""),
            "runs": len(runs),
            "jobs_left": len(idx),
            "jobs_running": len(idx) - len(waiting),
            "jobs_waiting": len(waiting),
            "jobs_ahead": first_queued,
            "guessed": sum(1 for i in idx if not jobs[i]["known"]),
            "minutes_left": None if med is None else round(med, 1),
            "minutes_left_slow": None if p90 is None else round(p90, 1),
            # When the PR's checks are expected to finish, fast and slow end of the range. This is not when
            # the change is live: a merge, the default branch's own checks and the deploy or release follow.
            "ready_at": None if med is None else (base + timedelta(minutes=med)).isoformat(),
            "ready_at_slow": None if p90 is None else (base + timedelta(minutes=p90)).isoformat(),
        })
    return sorted(out, key=lambda e: (e["minutes_left"] is None, e["minutes_left"] or 0.0, e["pr"]))


def _kpi_numbers(kpis: dict | None) -> dict | None:
    """The KPI trend as plain numbers for the agent: last 7 days and the 7 before. Gating job names are
    repository-written text, so only where they came from is said, not the names."""
    if not kpis:
        return None
    keys = ("first_try_rate", "infrastructure", "flake_rate", "red_hours",
            "repeats_without_lesson", "classes_without_guard", "guards_not_held", "unknown_attempt")
    return {
        "last_7_days": {k: kpis["week"].get(k) for k in keys},
        "previous_7_days": {k: kpis["previous_week"].get(k) for k in keys},
        "default_branch_red_now": kpis.get("red_now"),
        "gating_source": (kpis.get("gating") or {}).get("source"),
        "covered_from": kpis.get("covered_from"),
    }


def _repository_text(repo: str, items: list[dict], broken: list[str]) -> str:
    """Repository-written text for the agent tool, sanitized and enveloped as untrusted; "" when there is none.

    Nothing is wrapped (and the turn is not marked untrusted) when no failure came back and no guard broke.
    """
    if not items and not broken:
        return ""
    from agntspace.security.prompt_guard import sanitize_for_llm  # noqa: PLC0415

    # Plain lines, not JSON: the guard's injection patterns match at a line start or after whitespace, and in
    # JSON every value starts right after a quote, which let "Ignore previous instructions…" through unchanged.
    def one_line(value: Any) -> str:
        return " ".join(str(value or "").split())

    lines: list[str] = []
    if items:
        lines.append("Failures that came back in CI, most runs first:")
        for i in items:
            lesson = (i.get("recorded") or {}).get("title")
            lines.append(
                f"- workflow {one_line(i['workflow'])}, jobs {one_line(', '.join(i.get('job_names') or [i['job']]))}, "
                f"{i['runs']} runs over {i['days']} days, last {i['last']}"
            )
            if i.get("step"):
                lines.append(f"  step: {one_line(i['step'])}")
            if i.get("error"):
                lines.append(f"  error: {one_line(i['error'])}")
            lines.append(f"  lesson: {one_line(lesson)}" if lesson else "  lesson: none names it")
    if broken:
        lines.append("Lesson classes whose guard did not hold: " + ", ".join(one_line(b) for b in broken))
    return sanitize_for_llm(
        "\n".join(lines), source="untrusted_repository",
        context=f"GitHub repository {repo}: CI failure lines and lesson names",
    )


def _runner_jobs_text(slots: list[dict]) -> str:
    """The jobs on this computer's runners, sanitized and enveloped as untrusted; "" when none runs.

    A job's name is written by whoever can push to its repository, whether it came
    from the runner's own log or from GitHub's job list (slots_with_github_jobs), so
    it reaches the model only inside the prompt guard's envelope, which also marks
    the turn untrusted, the same as a failure line (Vercel Security Review, PR #325).
    """
    def one_line(value: Any) -> str:
        return " ".join(str(value or "").split())

    lines = [
        f"- runner {one_line(s.get('name') or s.get('unit'))}: {one_line((s.get('current') or {}).get('job'))}"
        for s in slots if (s.get("current") or {}).get("job")
    ]
    if not lines:
        return ""
    from agntspace.security.prompt_guard import sanitize_for_llm  # noqa: PLC0415

    return sanitize_for_llm(
        "Jobs running on this computer's runners:\n" + "\n".join(lines), source="untrusted_repository",
        context="GitHub Actions job names on this computer's runners",
    )


def repo_of_url(url: str | None) -> str | None:
    """``owner/repo`` for a repository runner, ``owner`` for an organisation runner, from its GitHub URL."""
    m = re.match(r"^https://github\.com/([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?)/?$", url or "")
    return m.group(1) if m else None


def slot_relation(slot: dict, repo: str) -> str | None:
    """``repo`` when the slot is registered to the repository, ``org`` when to its organisation, else None.

    An organisation slot MAY take the repository's jobs; its runner group and
    labels decide, and neither is visible in the slot, so callers count it apart.
    """
    registered = (slot.get("repo") or "").lower()
    if not registered:
        return None
    repo = repo.lower()
    if registered == repo:
        return "repo"
    return "org" if "/" not in registered and repo.startswith(registered + "/") else None


def slot_serves(slot: dict, repo: str) -> bool:
    """A slot registered to the repository itself."""
    return slot_relation(slot, repo) == "repo"


def parse_local(out: str) -> dict:
    """The WSL script's output: uptime, load, memory, CPUs and slot events."""
    local: dict[str, Any] = {"slots": []}
    section = ""
    slot: dict | None = None
    for raw in out.splitlines():
        line = raw.strip()
        if line.startswith("##SLOT "):
            parts = line.split()
            unit = parts[1] if len(parts) > 1 else ""
            m = re.search(r"slot-(\d+)", unit)

            def field(i: int, parts: list[str] = parts) -> str | None:
                return parts[i] if len(parts) > i and parts[i] != "-" else None

            memory, memory_max = field(3), field(4)
            slot = {
                "unit": unit, "slot": m.group(1) if m else "", "active": field(2) or "unknown", "events": [],
                "memory_bytes": int(memory) if memory and memory.isdigit() else None,
                "memory_max_bytes": int(memory_max) if memory_max and memory_max.isdigit() else None,
                "name": field(5), "url": field(6), "repo": repo_of_url(field(6)),
            }
            local["slots"].append(slot)
            section = "slot"
            continue
        if line.startswith("##"):
            section, slot = line[2:], None
            continue
        if not line:
            continue
        if section == "UPTIME":
            nums = [float(x) for x in line.split()[:3] if re.match(r"^[0-9.]+$", x)]
            if "uptime_s" not in local and nums:
                local["uptime_s"] = nums[0]
            elif nums:
                local["load"] = nums[:3]
        elif section == "MEM":
            p = line.split()
            if len(p) >= 3:
                local["mem"] = {"total_mb": float(p[1]), "used_mb": float(p[2])}
        elif section == "CPUS" and line.isdigit():
            local["cpus"] = int(line)
        elif section == "HOST":
            local["host"] = line[:100]
        elif section == "slot" and slot is not None:
            slot["events"].append(_log_event(line))
    for s in local["slots"]:
        _finish_slot(s)
    return local


# The runner console lines a slot's state is read from.
_RUNNER_EVENT = re.compile(r"Running job|completed with result|Listening for Jobs|Exiting")


def _log_event(line: str) -> dict:
    """One runner console line, ``2026-11-30 10:00:05Z: Running job: build``."""
    m = re.match(r"^(\S+ \S+?Z): (.*)$", line)
    return {"at": m.group(1).replace(" ", "T"), "text": m.group(2)} if m else {"at": None, "text": line}


def _finish_slot(s: dict) -> None:
    """The job a slot's log says it holds (``current``), and its last three events."""
    last = next((e for e in reversed(s["events"]) if re.search(r"Running job|completed with result", e["text"])), None)
    s["current"] = (
        {"job": last["text"].removeprefix("Running job: "), "since": last["at"]}
        if last and last["text"].startswith("Running job: ") else None
    )
    s["events"] = s["events"][-3:]


# How much of a machine-agent runner's console log is read: its last events, not its history.
_MACHINE_LOG_TAIL = 65536


def _listener_commands() -> list[str] | None:
    """Command lines of this computer's processes on Linux and macOS, or None where not read.

    The fallback for a runner whose machine agent predates the process-id
    file (an agent started before an update keeps running the old code).
    """
    if sys.platform == "win32":
        return None
    import subprocess

    try:
        out = subprocess.run(["ps", "-axo", "command="], capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.splitlines() if out.returncode == 0 else None


def machine_agent_slots(base: Path | None, *, alive: Callable[[int], bool | None] | None = None,
                        commands: Callable[[], list[str] | None] = _listener_commands) -> list[dict]:
    """Slots for the runners this computer's machine agent runs, read from their folders.

    A computer joined to another AgntSpace as a machine runs its runners as
    the machine agent's own child processes (``machines/runners.py``), not as
    systemd or launchd services, so the service probes never see them. Each
    folder holds the runner's registration (``.runner``), the agent's record
    of it (``META_FILE``), its console log and, while it runs, the launcher's
    process id. A runner is ``active`` when that process is alive,
    ``inactive`` when it is not; ``unknown`` when neither the id nor the
    process list could say.
    """
    from agntspace.infra.pids import pid_alive
    from agntspace.machines.runners import LOG_FILE, META_FILE, PID_FILE

    if base is None or not base.is_dir():
        return []
    alive = alive or pid_alive
    listed: list[str] | None = None
    listed_read = False
    slots: list[dict] = []
    for folder in sorted(base.iterdir()):
        try:
            meta = json.loads((folder / META_FILE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(meta, dict):
            continue
        name, url = _runner_file(folder)
        name = name or folder.name
        state = "unknown"
        try:
            pid = int((folder / PID_FILE).read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            pid = None
        if pid is not None:
            answer = alive(pid)
            state = "unknown" if answer is None else ("active" if answer else "inactive")
        else:
            if not listed_read:
                listed, listed_read = commands(), True
            if listed is not None:
                listener = str(folder / "bin" / "Runner.Listener")
                state = "active" if any(listener in c for c in listed) else "inactive"
        events: list[dict] = []
        try:
            with open(folder / LOG_FILE, "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - _MACHINE_LOG_TAIL))
                tail = f.read().decode("utf-8", errors="replace").splitlines()
        except OSError:
            tail = []
        for line in tail:
            line = line.strip()
            if line and _RUNNER_EVENT.search(line):
                events.append(_log_event(line))
        slot = {
            "unit": f"machine-agent/{folder.name}", "slot": "", "active": state, "events": events[-8:],
            "memory_bytes": None, "memory_max_bytes": None, "name": name, "url": url or None,
            "repo": repo_of_url(url or None) or (str(meta.get("repo") or "") or None), "source": "machine-agent",
        }
        _finish_slot(slot)
        slots.append(slot)
    return slots


def _own_machine_runners_dir() -> Path | None:
    """The machine agent's runner folder, or None when its runners are drawn elsewhere.

    A computer that joined its own AgntSpace (the one-click path joins over
    loopback) already lists those runners under its machines, so they are
    not drawn a second time as this computer's slots.
    """
    from agntspace.machines import local as machine_local

    try:
        state = machine_local.load_state()
    except Exception:  # noqa: BLE001 — a damaged machine.json must not stop the runner read
        state = None
    if state is not None:
        host = (urlsplit(str(state.hub_url)).hostname or "").lower()
        if host in ("127.0.0.1", "localhost", "::1"):
            return None
    return machine_local.runners_dir()


def _decode(raw: bytes) -> str:
    """wsl.exe writes UTF-16 for its own messages; bash output is UTF-8."""
    if b"\x00" in raw[:200]:
        try:
            return raw.decode("utf-16-le", errors="replace").replace("\x00", "")
        except Exception:  # noqa: BLE001
            pass
    return raw.decode("utf-8", errors="replace").replace("\x00", "")


# The exit code ``_run`` reports when it had to kill a command that did not answer in time.
_TIMED_OUT = 124


async def _run(args: list[str], *, stdin: str | None = None, timeout: float = 20) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        *args, stdin=asyncio.subprocess.PIPE if stdin is not None else asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        creationflags=0x08000000 if sys.platform == "win32" else 0,  # CREATE_NO_WINDOW
    )
    try:
        out, err = await asyncio.wait_for(
            proc.communicate(stdin.replace("\r", "").encode() + b"\n" if stdin is not None else None), timeout,
        )
    except TimeoutError:
        proc.kill()
        return _TIMED_OUT, "", f"{args[0]} timed out after {timeout:.0f}s"
    return proc.returncode or 0, _decode(out), _decode(err)


# ── the source ──────────────────────────────────────────────────────────


class CiSource:
    """Polls GitHub and the WSL runner distro; serves the latest snapshot."""

    def __init__(
        self,
        *,
        settings_service: Any = None,
        credential_store: Any = None,
        fetch_json: Callable[[str], Awaitable[Any]] | None = None,
        run_local: Callable[[], Awaitable[dict]] | None = None,
        now: Callable[[], datetime] | None = None,
        store: Any = None,
        graphql_json: Callable[[str], Awaitable[Any]] | None = None,
        local_checks: Callable[[str, str], Awaitable[list[dict]]] | None = None,
        on_learning: Callable[..., Awaitable[None]] | None = None,
        machine_runners_dir: Callable[[], Path | None] | None = None,
    ) -> None:
        # Where this computer's machine agent keeps its runners (None: not drawn here).
        self._machine_runners_dir = machine_runners_dir or _own_machine_runners_dir
        # Told (repository, every repeat failure matched against the lessons, lesson classes) after each
        # read, so what is missing can be proposed; None where nothing proposes.
        self._on_learning = on_learning
        self.learning: ContinuousLearning | None = None
        self._now = now or (lambda: datetime.now(UTC))
        # Failed local checks of a repository since a time, as finished runs with failed jobs
        # (``AgentRunService.failed_checks``); None where nothing records them.
        self._local_checks = local_checks
        # repo -> every repeat and single failure before the page's cut, so a lesson read later re-matches all.
        self._repeats_full: dict[str, dict] = {}
        self._settings = settings_service
        self._creds = credential_store
        self.github_app = GitHubApp(credential_store)
        self._fetch_override = fetch_json
        self._graphql_override = graphql_json
        self._local_override = run_local
        # Repeat mistakes: finished runs of the window per repository (run id -> slim run with jobs),
        # today's runs from poll_today, lesson entries per file (path -> blob id, entries).
        self._history: dict[str, dict[int, dict]] = {}
        self._history_at: dict[str, float] = {}
        self._today_runs: dict[str, list[dict]] = {}
        # repo -> what its today was last counted from (runs, midnight, local hour) and the runners then known
        # to be here, so it is counted again when this computer's runners are read or change.
        self._today_from: dict[str, tuple[list[dict], str, Callable[[str], int], set[str] | None]] = {}
        # (runner name, its repository or organisation) of every runner seen on this computer since the start.
        # It keeps the ones that went away: their jobs earlier today still ran here.
        self._seen_here: set[tuple[str, str]] = set()
        # path -> (blob id, entries, None when read, else why it is left out: "large", "unreadable", "budget"
        # or "retry", a REST read that failed and is tried again on the next listing)
        self._lesson_files: dict[str, dict[str, tuple[str, list[dict], str | None]]] = {}
        self._lesson_entries: dict[str, list[dict]] = {}
        self._errors_unreadable: set[str] = set()
        # CI KPI trends: repo -> (read at, gating jobs or None, default branch); repo -> day the kept runs were refreshed
        self._gating: dict[str, tuple[float, dict | None, str]] = {}
        # repo -> default branch as GitHub reported it (never the KPI fallback guess): a card's create-file link
        self._default_branch: dict[str, str] = {}
        # Per repository: (read at, workflow name -> its summary jobs), from the workflow files.
        self._summary_jobs: dict[str, tuple[float, dict[str, list[str]]]] = {}
        self._attempts_backfilled: dict[str, str] = {}
        self.api_calls = 0
        # Answers GitHub said were unchanged ("304 Not Modified"): free, so not in api_calls.
        self.not_modified = 0
        # endpoint -> (ETag, answer bytes), least recently used first; bounded by ETAG_CACHE_BYTES.
        self._etags: OrderedDict[str, tuple[str, bytes]] = OrderedDict()
        self._etag_bytes = 0
        # The GitHub CLI's token, asked of `gh auth token` and held in memory only (never written anywhere), so
        # a gh sign-in can send conditional requests too; `gh api` cannot. When it was last refused or missing.
        self._cli_token: str | None = None
        self._cli_token_failed_at: float | None = None
        self.rate: dict[str, Any] = {}
        self.repos: dict[str, dict] = {}
        self.local: dict | None = None
        self.local_error: str | None = None
        # When the local runners were last read in full, and each WSL distribution's
        # last good read with its time: a read that fails shows these, marked not
        # current, instead of dropping the runners and the repositories they serve.
        self._local_at: str | None = None
        self._wsl_last: dict[str, dict] = {}
        # Running code (job_code.py): the last answer per job, and workflow files by commit, which never change.
        self._code: dict[tuple[str, int], tuple[float, dict]] = {}
        self._workflow_text: OrderedDict[tuple[str, str, str], str] = OrderedDict()
        self._code_lock = asyncio.Lock()
        self._log_reads: dict[tuple[str, int], asyncio.Task] = {}
        # Those reads are also kept on automation.db (ci_store.ci_local_reads) and restored once, so a
        # restart while wsl.exe is hung still has them. distribution -> (runner signature, time it was kept)
        self._wsl_restored = False
        self._wsl_kept: dict[str, tuple[str, datetime]] = {}
        self.auth = "none"
        self._completed_jobs: dict[tuple[str, int], list] = {}
        self._completed_updated: dict[tuple[str, int], Any] = {}  # the run's updated_at the kept jobs belong to
        # The jobs endpoint of every run still going: asked again on each live poll, so kept
        # with its ETag like the lists (conditional). A finished run's jobs are read once.
        self._live_jobs: dict[tuple[str, int], str] = {}
        self._live_last: dict[tuple[str, int], list] = {}  # the last list read, shown while a read is refused
        self._tasks: list[asyncio.Task] = []
        self._wake = asyncio.Event()
        # Finished runs and their jobs on automation.db (ci_store.CiStore): restored once
        # per repository so a restart shows today at once, written as runs finish.
        self._store = store
        self._restored: set[str] = set()
        self._pruned_on = ""
        # repo -> earlier days read from GitHub after the fact: days done (from ci_backfill_days), the day being
        # read and its finished runs not kept yet, and how many runs were read since the start
        self._backfill: dict[str, dict] = {}

    # settings ------------------------------------------------------------

    def _setting(self, key: str) -> Any:
        if self._settings is None:
            return None
        try:
            return self._settings.get_value("agent_runs", key, None)
        except Exception:  # noqa: BLE001
            return None

    def repos_chosen(self) -> bool:
        """Whether the user saved a repository list (an empty one counts)."""
        return isinstance(self._setting("ci_repos"), list)

    def configured_repos(self) -> list[str]:
        """The repositories the user picked; until then, the ones this machine's runners serve."""
        raw = self._setting("ci_repos")
        if isinstance(raw, list):
            return [str(r) for r in raw if valid_repo(str(r))][:MAX_REPOS]
        return repos_from_slots((self.local or {}).get("slots") or [])[:MAX_REPOS]

    def configured_distro(self) -> str:
        """``auto``, a WSL distribution name, or "" for no local runner probe."""
        raw = self._setting("wsl_distro")
        if raw is None:
            return AUTO_DISTRO
        raw = str(raw)
        return raw if raw in ("", AUTO_DISTRO) or valid_distro(raw) else AUTO_DISTRO

    def disabled_features(self) -> dict:
        return {name: self._setting("ci_disable_" + name) or [] for name in FEATURES}

    def enabled(self, repo: str, feature: str) -> bool:
        return repo.lower() not in (self._setting("ci_disable_" + feature) or [])

    def reset_auth(self) -> None:
        self._errors_unreadable.clear()
        self._etags.clear()
        self._etag_bytes = 0
        self.auth = "none"
        self.wake()

    async def app_token(self, endpoint: str) -> str:
        parts = endpoint.split("/")
        if len(parts) < 3 or parts[0] != "repos":
            return ""
        try:
            return await self.github_app.token("/".join(parts[1:3]))
        except AppError as exc:
            raise GitHubError("github_auth", str(exc)) from exc

    def save_settings(self, *, repos: list[str], wsl_distro: str, disabled: dict | None = None) -> dict:
        repos = [r.strip() for r in repos if r.strip()]
        bad = [r for r in repos if not valid_repo(r)]
        if bad:
            raise ValueError(f"not owner/name: {', '.join(bad)}")
        if len(repos) > MAX_REPOS:
            raise ValueError(f"at most {MAX_REPOS} repositories")
        if wsl_distro not in ("", AUTO_DISTRO) and not valid_distro(wsl_distro):
            raise ValueError("WSL distribution names are letters, digits, '.', '_' and '-'")
        if self._settings is None:
            raise ValueError("settings are not available in this process")
        if disabled is None:
            self._settings.set_value("agent_runs", "ci_repos", repos)
            self._settings.set_value("agent_runs", "wsl_distro", wsl_distro)
        else:
            if set(disabled) != set(FEATURES) or any(not valid_repo(r) for rows in disabled.values() for r in rows):
                raise ValueError("Choose valid repository controls.")
            values = {"ci_disable_" + k: sorted({r.lower() for r in rows}) for k, rows in disabled.items()}
            self._settings.update_section("agent_runs", {**values, "ci_repos": repos, "wsl_distro": wsl_distro})
        for repo in list(self.repos):
            if repo not in repos:
                self.repos.pop(repo, None)
                for cache in (self._history, self._history_at, self._today_runs, self._lesson_files, self._lesson_entries,
                              self._summary_jobs, self._default_branch):
                    cache.pop(repo, None)
        self._wake.set()
        return {"repos": repos, "wsl_distro": wsl_distro}

    def wake(self) -> None:
        """Read GitHub again now, for a page that just changed a run (paused or resumed)."""
        self._wake.set()

    def _token(self) -> str:
        if self._creds is None:
            return ""
        try:
            rec = self._creds.get(CREDENTIAL_SERVICE) or {}
        except Exception:  # noqa: BLE001
            return ""
        return str(rec.get("token") or "").strip()

    # GitHub calls --------------------------------------------------------

    async def _gh_cli_token(self) -> str:
        """The GitHub CLI's token, kept in memory; "" when gh is missing, signed out, or was refused lately."""
        if self._cli_token:
            return self._cli_token
        if self._cli_token_failed_at is not None and time.monotonic() - self._cli_token_failed_at < GH_TOKEN_RETRY_S:
            return ""
        gh = find_gh()
        if gh is None:
            return ""
        code, out, _err = await _run([gh, "auth", "token"])
        token = out.strip() if code == 0 else ""
        if token and re.fullmatch(r"[A-Za-z0-9_]{20,255}", token):  # arch:deterministic — GitHub token alphabet
            self._cli_token = token
            return token
        self._cli_token_failed_at = time.monotonic()
        return ""

    def _keep_etag(self, endpoint: str, etag: str, body: bytes) -> None:
        old = self._etags.pop(endpoint, None)
        if old is not None:
            self._etag_bytes -= len(old[1])
        if len(body) > ETAG_CACHE_BYTES:
            return
        self._etags[endpoint] = (etag, body)
        self._etag_bytes += len(body)
        while self._etag_bytes > ETAG_CACHE_BYTES and self._etags:
            _endpoint, (_etag, dropped) = self._etags.popitem(last=False)
            self._etag_bytes -= len(dropped)

    async def _fetch(self, endpoint: str) -> Any:
        self.api_calls += 1
        if self._fetch_override is not None:
            self.auth = "test"
            return await self._fetch_override(endpoint)
        # Runner inventory needs administration access, outside the monitoring App's grants.
        app_token = "" if endpoint.endswith("/actions/runners") else await self.app_token(endpoint)
        token = app_token or self._token()
        source = "app" if app_token else "token"
        if not token:
            token = await self._gh_cli_token()
            source = "gh"
        if token:
            self.auth = source
            import httpx  # noqa: PLC0415

            headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                       "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "agntspace-agent-runs"}
            kept = self._etags.get(endpoint) if self._asked_again(endpoint) else None
            if kept is not None:
                headers["If-None-Match"] = kept[0]
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.get(f"https://api.github.com/{endpoint}", headers=headers)
            remaining = resp.headers.get("x-ratelimit-remaining")
            if remaining is not None:
                self.rate = {"remaining": int(remaining), "limit": int(resp.headers.get("x-ratelimit-limit", 0) or 0),
                             "reset": int(resp.headers.get("x-ratelimit-reset", 0) or 0)}
            if resp.status_code == 304 and kept is not None:
                # Unchanged since the kept answer, and not counted against the limit.
                self.api_calls -= 1
                self.not_modified += 1
                if endpoint in self._etags:
                    self._etags.move_to_end(endpoint)
                return json.loads(kept[1])
            if resp.status_code in (401, 403) and "rate limit" not in resp.text.lower():
                if source == "app":
                    raise GitHubError("github_auth", "Check repository permissions in Settings > Integrations > GitHub.")
                if source == "gh":
                    self._cli_token = None
                    self._cli_token_failed_at = time.monotonic()
                    raise GitHubError("github_auth", "GitHub refused the GitHub CLI's sign-in; run `gh auth login` again")
                raise GitHubError("github_auth", "GitHub refused the saved token (expired or missing the repo scope)")
            if resp.status_code == 403 or resp.status_code == 429:
                raise GitHubError("github_rate_limited", "GitHub's API limit is reached; polling slows until it resets")
            if resp.status_code == 404:
                raise GitHubError("github_not_found", f"GitHub has no {endpoint.split('/actions')[0]} for this token")
            if resp.status_code >= 400:
                raise GitHubError("github_error", f"GitHub answered {resp.status_code}", status=resp.status_code)
            body = resp.content
            etag = resp.headers.get("etag")
            if etag and self._asked_again(endpoint):
                self._keep_etag(endpoint, etag, body)
            return json.loads(body)
        gh = find_gh()
        if gh is None:
            self.auth = "none"
            raise GitHubError("github_not_connected", "No GitHub token is saved and the GitHub CLI is not installed")
        self.auth = "gh"
        code, out, err = await _run([gh, "api", endpoint])
        if code != 0:
            text = (err or out).strip()
            if "auth login" in text or "not logged" in text.lower():
                raise GitHubError("github_not_connected", "The GitHub CLI is not signed in; run `gh auth login` or save a token")
            if "rate limit" in text.lower():
                raise GitHubError("github_rate_limited", "GitHub's API limit is reached; polling slows until it resets")
            raise GitHubError("github_error", text[:300] or f"gh api {endpoint} failed")
        return json.loads(out)

    async def _fetch_text(self, endpoint: str) -> str:
        """The end of a text answer (a job's log). GitHub redirects to a download, which is followed."""
        self.api_calls += 1
        if self._fetch_override is not None:
            out = await self._fetch_override(endpoint)
            return out[-LOG_TAIL_CHARS:] if isinstance(out, str) else ""
        token = await self.app_token(endpoint) or self._token()
        if token:
            import httpx  # noqa: PLC0415

            tail = bytearray()
            async with httpx.AsyncClient(timeout=40, follow_redirects=True) as client, client.stream(
                "GET", f"https://api.github.com/{endpoint}",
                headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "agntspace-agent-runs"},
            ) as resp:
                if resp.status_code in (401, 403):
                    raise GitHubError("github_auth", "GitHub refused access to a job log. Check Actions read access.")
                if resp.status_code == 429:
                    raise GitHubError("github_rate_limited", "GitHub's API limit is reached; polling slows until it resets")
                if resp.status_code >= 400:
                    # 404 and 410: the log is gone (GitHub keeps logs for a limited time).
                    raise GitHubError("github_error", f"GitHub answered {resp.status_code} for a job log")
                async for chunk in resp.aiter_bytes():
                    tail += chunk
                    if len(tail) > 4 * LOG_TAIL_CHARS:
                        del tail[: -4 * LOG_TAIL_CHARS]  # only the end is read; a log can be many megabytes
            return _decode(bytes(tail))[-LOG_TAIL_CHARS:]
        gh = find_gh()
        if gh is None:
            raise GitHubError("github_not_connected", "No GitHub token is saved and the GitHub CLI is not installed")
        code, out, err = await _run([gh, "api", endpoint], timeout=60)
        if code != 0:
            text = (err or out).strip()
            if "rate limit" in text.lower():
                raise GitHubError("github_rate_limited", "GitHub's API limit is reached; polling slows until it resets")
            raise GitHubError("github_error", text[:300] or f"gh api {endpoint} failed")
        return out[-LOG_TAIL_CHARS:]

    async def _graphql(self, query: str, repo: str = "") -> dict:
        """One GraphQL request; returns its ``data``. Same auth order as ``_fetch``."""
        self.api_calls += 1
        if self._graphql_override is not None:
            body = await self._graphql_override(query)
        elif token := await self.app_token(f"repos/{repo}") or self._token():
            import httpx  # noqa: PLC0415

            async with httpx.AsyncClient(timeout=40) as client:
                resp = await client.post(
                    "https://api.github.com/graphql", json={"query": query},
                    headers={"Authorization": f"Bearer {token}", "User-Agent": "agntspace-agent-runs"},
                )
            if resp.status_code in (401, 403):
                raise GitHubError("github_auth", "GitHub refused GraphQL access. Check repository Contents access.")
            if resp.status_code >= 400:
                raise GitHubError("github_error", f"GitHub GraphQL answered {resp.status_code}")
            body = resp.json()
        else:
            gh = find_gh()
            if gh is None:
                raise GitHubError("github_not_connected", "No GitHub token is saved and the GitHub CLI is not installed")
            code, out, err = await _run([gh, "api", "graphql", "-f", f"query={query}"], timeout=40)
            body = None
            if out.strip().startswith("{"):
                with contextlib.suppress(ValueError):
                    body = json.loads(out)  # gh exits 1 when the answer holds errors, and still prints it
            if body is None:
                raise GitHubError("github_error", (err or out).strip()[:300] or "gh api graphql failed")
        if not isinstance(body, dict):
            raise GitHubError("github_error", "GitHub GraphQL returned no object")
        if body.get("errors") and not body.get("data"):
            raise GitHubError("github_error", str((body["errors"][0] or {}).get("message") or "GraphQL error")[:300])
        return body.get("data") or {}

    async def _refresh_rate(self) -> None:
        """``rate_limit`` itself does not count against the limit."""
        if self._fetch_override is not None or self._token():
            return
        try:
            data = await self._fetch("rate_limit")
            self.api_calls -= 1
            core = (data.get("resources") or {}).get("core") or {}
            self.rate = {"remaining": core.get("remaining"), "limit": core.get("limit"), "reset": core.get("reset")}
        except Exception:  # noqa: BLE001
            pass

    def _stretch(self) -> float:
        """Cadence multiplier: 1 normally, larger while the budget is low."""
        remaining = self.rate.get("remaining")
        if isinstance(remaining, int) and remaining < RATE_FLOOR:
            return 6.0 if remaining < RATE_FLOOR / 3 else 3.0
        return 1.0

    # polls ---------------------------------------------------------------

    def _repo_state(self, repo: str) -> dict:
        return self.repos.setdefault(repo, {
            "repo": repo, "runners": [], "live": [], "recent": [], "workflows": [], "today": None,
            "typicals": {}, "estimates": [], "repeats": None, "lessons": None, "kpis": None,
            "errors": {}, "at": {},
        })

    async def _guard(self, repo: str, key: str, fn: Callable[[dict], Awaitable[None]]) -> None:
        st = self._repo_state(repo)
        try:
            await fn(st)
            st["errors"].pop(key, None)
        except GitHubError as exc:
            st["errors"][key] = {"code": exc.code, "message": str(exc)}
        except Exception as exc:  # noqa: BLE001 — a poll failure is shown, never fatal
            st["errors"][key] = {"code": "github_error", "message": str(exc)[:300]}
        st["at"][key] = datetime.now(UTC).isoformat()

    async def poll_workflows(self, repo: str) -> None:
        async def go(st: dict) -> None:
            data = await self._fetch(f"repos/{repo}/actions/workflows?per_page=100")
            st["workflows"] = [
                {"id": w.get("id"), "name": w.get("name"), "path": w.get("path"), "state": w.get("state"), "url": w.get("html_url")}
                for w in data.get("workflows") or []
            ]
        await self._guard(repo, "workflows", go)

    def _completed_current(self, key: tuple[str, int], run: dict) -> bool:
        """Are the kept jobs of this finished run still its jobs? A rerun finishes with a new ``updated_at``:
        reusing the old list kept a rerun's first, failed attempt as the run's result (2026-11-18)."""
        return key in self._completed_jobs and self._completed_updated.get(key) == run.get("updated_at")

    async def _jobs_for(self, repo: str, run: dict, names: set[str]) -> list:
        key = (repo, run["id"])
        if run.get("status") == "completed" and self._completed_current(key, run):
            return self._completed_jobs[key]
        endpoint = f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=100"
        if run.get("status") == "completed":
            self._forget_live_jobs(key)
        else:
            # A run that is still going is asked on every poll. GitHub does not move a run's
            # ``updated_at`` when one of its jobs starts or ends (measured 2026-11-24: a run
            # created 06:44:35 still said 06:44:35 after jobs ended at 06:48 and began at
            # 06:55), so a list kept by that time showed ended jobs as running and missed the
            # ones that began later. The ask is conditional: unchanged costs nothing.
            self._live_jobs[key] = endpoint
        try:
            data = await self._fetch(endpoint)
        except GitHubError:
            # One refused read (a rate limit) does not empty a run that was read before.
            if key in self._live_last:
                return self._live_last[key]
            raise
        jobs = [slim_job(j, names) for j in data.get("jobs") or []]
        if key in self._live_jobs:
            self._live_last[key] = jobs
        if run.get("status") == "completed":
            self._completed_jobs[key] = jobs
            self._completed_updated[key] = run.get("updated_at")
            await self._persist(repo, run, jobs)
        return jobs

    def _forget_live_jobs(self, key: tuple[str, int]) -> None:
        """A run that ended or left the live list is not asked again: drop its kept answer."""
        endpoint = self._live_jobs.pop(key, None)
        self._live_last.pop(key, None)
        old = self._etags.pop(endpoint, None) if endpoint else None
        if old is not None:
            self._etag_bytes -= len(old[1])

    def _asked_again(self, endpoint: str) -> bool:
        """Is this an endpoint a poll repeats, so its answer is kept with its ETag?"""
        return conditional(endpoint) or endpoint in self._live_jobs.values()

    async def _persist(self, repo: str, run: dict, jobs: list) -> None:
        """Keep a finished run; a storage failure is logged and never stops the page."""
        if self._store is None:
            return
        try:
            await self._store.save(repo, slim_run(run), jobs)
        except Exception:  # noqa: BLE001
            log.warning("ci_source: could not store finished run %s of %s", run.get("id"), repo, exc_info=True)

    async def _restore(self, repo: str, st: dict, window: str, since: str, tz_hour: Callable[[str], int]) -> None:
        """Load the stored finished runs once; draw today from them until GitHub answers."""
        if self._store is None or repo in self._restored:
            return
        self._restored.add(repo)
        try:
            stored = await self._store.load(repo, window)
        except Exception:  # noqa: BLE001
            log.warning("ci_source: could not read stored runs of %s", repo, exc_info=True)
            return
        for run, jobs in stored:
            self._completed_jobs[(repo, int(run["id"]))] = jobs
            self._completed_updated[(repo, int(run["id"]))] = run.get("updated")
        if st.get("today") is None and stored:
            slim = [{**run, "jobs": jobs} for run, jobs in stored if (run.get("updated") or "") >= since]
            self._count_today(st, slim, since, tz_hour)
            st["typicals"] = job_typicals(slim)

    def _runners_here(self, repo: str) -> set[str] | None:
        """Names of this computer's runners that may take the repository's jobs; None when they are not known."""
        local = self.local
        if local is None or any(not s.get("name") for s in local.get("slots") or []):
            return None
        if any(not u.get("kept") for u in local.get("unread") or []):
            return None  # a runner source was not read and nothing stands in for it
        return {name for name, serves in self._seen_here if not serves or slot_relation({"repo": serves}, repo)}

    def _count_today(self, st: dict, runs: list[dict], since: str, tz_hour: Callable[[str], int]) -> None:
        here = self._runners_here(st["repo"])
        self._today_from[st["repo"]] = (runs, since, tz_hour, here)
        st["today"] = summarize_today(runs, since, self._now().isoformat(), tz_hour, here)

    def _place_today_again(self) -> None:
        """Count today again where this computer's runners are not the ones it was counted with."""
        for repo, (runs, since, tz_hour, here) in list(self._today_from.items()):
            if repo in self.repos and self._runners_here(repo) != here:
                self._count_today(self.repos[repo], runs, since, tz_hour)

    async def poll_live(self, repo: str) -> None:
        async def go(st: dict) -> None:
            try:
                runners = await self._fetch(f"repos/{repo}/actions/runners")
            except GitHubError:
                runners = {"runners": []}  # needs admin rights; jobs still place by label
            st["runners"] = [
                {"name": r.get("name"), "status": r.get("status"), "busy": r.get("busy"),
                 "labels": [label.get("name") for label in r.get("labels") or []]}
                for r in runners.get("runners") or []
            ]
            names = {r["name"] for r in st["runners"]}
            active = await self._fetch(f"repos/{repo}/actions/runs?status=in_progress&per_page=50")
            queued = await self._fetch(f"repos/{repo}/actions/runs?status=queued&per_page=50")
            recent = await self._fetch(f"repos/{repo}/actions/runs?status=completed&per_page=15")
            live = []
            # GitHub keeps a run "queued" while some of its jobs already run and others wait, so the oldest queued
            # runs are the ones most likely to hold running jobs: read them first, after every in-progress run.
            queued_oldest_first = sorted(queued.get("workflow_runs") or [], key=lambda r: r.get("created_at") or "")
            for r in (active.get("workflow_runs") or []) + queued_oldest_first:
                if len(live) >= LIVE_MAX_RUNS:
                    break
                try:
                    jobs = await self._jobs_for(repo, r, names)
                except GitHubError:
                    jobs = []
                live.append({**slim_run(r), "jobs": jobs})
            st["live"] = live
            # The real number of active runs, also when more are active than are read here.
            st["live_total"] = int(active.get("total_count") or 0) + int(queued.get("total_count") or 0) or len(live)
            self._estimate(st)
            st["recent"] = [slim_run(r) for r in recent.get("workflow_runs") or []]
            live_ids = {(repo, r["id"]) for r in live}
            for key in [k for k in self._live_jobs if k[0] == repo and k not in live_ids]:
                self._forget_live_jobs(key)
        await self._guard(repo, "live", go)

    async def poll_today(self, repo: str) -> None:
        async def go(st: dict) -> None:
            from agntspace.infra.timezone import to_local  # noqa: PLC0415

            # "Today" is the user's configured timezone, not the OS default.
            now = self._now()
            midnight = to_local(now).replace(hour=0, minute=0, second=0, microsecond=0)
            since = midnight.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            window = (midnight - timedelta(hours=TODAY_LOOKBACK_H)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

            def tz_hour(iso: str) -> int:
                return to_local(datetime.fromisoformat(iso.replace("Z", "+00:00"))).hour

            await self._restore(repo, st, window, since, tz_hour)
            if self._store is not None and self._pruned_on != since[:10]:
                self._pruned_on = since[:10]
                with contextlib.suppress(Exception):
                    await self._store.prune(now)
            fetched_runs: list[dict] = []
            for page in range(1, TODAY_MAX_PAGES + 1):
                data = await self._fetch(f"repos/{repo}/actions/runs?created=%3E%3D{window}&per_page=100&page={page}")
                batch = data.get("workflow_runs") or []
                fetched_runs.extend(batch)
                if len(batch) < 100:
                    break
            # Today's runs: created today, still active, or finished today (a run queued before midnight counts
            # when it finishes after it). GitHub filters runs by creation time only, hence the look-back.
            runs = [
                r for r in fetched_runs
                if (r.get("created_at") or "") >= since or r.get("status") != "completed" or (r.get("updated_at") or "") >= since
            ]
            names = {r["name"] for r in st["runners"]}
            fetched = 0
            remaining = self.rate.get("remaining")
            cap = JOB_FETCHES_WHEN_BUDGET_OK if isinstance(remaining, int) and remaining > BUDGET_OK else JOB_FETCHES_PER_CYCLE
            for r in runs:
                if r.get("status") != "completed" or self._completed_current((repo, r["id"]), r):
                    continue
                if fetched >= cap:
                    break
                fetched += 1
                try:
                    await self._jobs_for(repo, r, names)
                except GitHubError:
                    break
            live_jobs = {r["id"]: r["jobs"] for r in st["live"]}
            slim = [
                {**slim_run(r), "jobs": self._completed_jobs.get((repo, r["id"])) or live_jobs.get(r["id"])}
                for r in runs
            ]
            self._today_runs[repo] = slim
            self._count_today(st, slim, since, tz_hour)
            st["typicals"] = job_typicals(slim)
            self._estimate(st)
            today_ids = {(repo, r["id"]) for r in runs}
            for key in [k for k in self._completed_jobs if k[0] == repo and k not in today_ids]:
                self._completed_jobs.pop(key, None)
                self._completed_updated.pop(key, None)
        await self._guard(repo, "today", go)

    # repeat mistakes --------------------------------------------------------

    async def poll_repeats(self, repo: str) -> None:
        """Group the window's failed jobs by signature and match them against the lessons."""
        async def go(st: dict) -> None:
            now = self._now()
            since = (now - timedelta(days=WINDOW_DAYS)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            history = self._history.setdefault(repo, {})
            if self._store is not None and time.monotonic() - self._history_at.get(repo, float("-inf")) > HISTORY_RELOAD_S:
                self._history_at[repo] = time.monotonic()
                for run, jobs in await self._store.load(repo, since):
                    history[int(run["id"])] = {**run, "jobs": jobs}
            for run in self._today_runs.get(repo) or []:
                # A run already in the window keeps its object: its jobs may carry errors read earlier.
                if run.get("status") == "completed" and run.get("jobs") is not None and run.get("id") is not None:
                    history.setdefault(int(run["id"]), run)
            for run_id in [k for k, r in history.items() if (r.get("updated") or "") < since]:
                history.pop(run_id, None)
            await self._read_errors(repo, list(history.values()))
            # Grouping and the lesson text match scan stored runs and lesson text: off the event loop.
            # Checks that failed on a developer's machine before they reached GitHub, reported by a hook or
            # an agent (``agntspace runs check``): the same mistakes, caught earlier.
            local = await self._local_checks(repo, since) if self._local_checks is not None else []
            summary = await self._summary_jobs_for(repo)
            full = await asyncio.to_thread(repeat_failures, [*history.values(), *local], since, summary)
            self._repeats_full[repo] = full
            result = await asyncio.to_thread(repeats_for_page, full, self._lesson_entries.get(repo) or [])
            result["errors_readable"] = repo not in self._errors_unreadable
            if self.learning and self.enabled(repo, "lessons"):
                try:
                    await self.learning.observe(repo, full, [*history.values(), *local], self._fetch,
                                                self.enabled(repo, "investigate"), self._lesson_entries.get(repo))
                    await self.apply_reviewed(repo, full, result)
                except Exception:
                    self.learning.health[repo] = "Investigation failed. Check the CI source and lesson store."
                    log.exception("Continuous learning failed for %s", repo)
            st["repeats"] = result
            await self._tell_learning(repo, st)
        await self._guard(repo, "repeats", go)

    # Lessons served to agents -------------------------------------------------

    async def apply_reviewed(self, repo: str, full: dict, result: dict) -> None:
        if self.learning and self.enabled(repo, "lessons"):
            lessons = await asyncio.to_thread(self.learning.read, repo)
            self.learning.match(full["items"], lessons)
            self.learning.match(full.get("once_items", []), lessons)
            result["once_without_lesson"] = sum(not it.get("recorded") for it in full.get("once_items", []))
            result["without_lesson"] = sum(not it.get("recorded") for it in full["items"])

    async def brief(self, repo: str, task: str, paths: list[str] | None = None, *, preview: bool = False) -> list[dict]:
        chosen = next((r for r in self.configured_repos() if r.lower() == repo.lower()), None)
        if not chosen or not self.learning or not self.enabled(chosen, "lessons"):
            return []
        reviewed = await self.learning.guidance(chosen, task, paths, preview=preview)
        if paths is None:
            native = await asyncio.to_thread(self.lessons_live, chosen)
            from agntspace.agent_runs.learning_insights import relevance

            entries = [e for e in native.get("items", []) if relevance(task, e)]
            if task.strip():
                match = (await asyncio.to_thread(self.lesson_match, chosen, task)).get("lesson")
                if match and match.get("cls"):
                    entries.insert(0, {**match, "class": match["cls"]})
            served = []
            for entry in entries:
                rule = entry.get("rule") or ""
                category = entry.get("class") or ""
                if (not rule or not rule.isprintable() or not category.isprintable()
                        or re.search(r"<[^>]*>|\{\{|\b(?:todo|tbd|placeholder|fixme)\b", rule, re.I)):
                    continue
                if not any(item["category"] == category for item in reviewed):
                    reviewed.append({"category": category, "rule": rule, "result": "repository"})
                    served.append(entry)
            if served and not preview:
                await self._count_serves(chosen, "live", served)
        return reviewed

    def _lessons_of(self, repo: str) -> tuple[str, list[dict] | None]:
        """(the repository as it is watched, its lesson entries or None when they are not read yet)."""
        want = repo.strip().lower()
        for name, entries in self._lesson_entries.items():
            if name.lower() == want:
                return name, entries
        return repo.strip(), None

    def lesson_match(self, repo: str, error: str) -> dict:
        """The one lesson that names this failure text, with its rule. Asked when a check fails."""
        name, entries = self._lessons_of(repo)
        if entries is None:
            return {"ok": False, "reason": "lessons_not_read", "repo": name, "lesson": None,
                    "message": "This repository's lessons are not read yet (it is not watched, or the first read is not done)"}
        return {"ok": True, "repo": name, "lesson": lesson_for_failure(error, entries), "lessons_read": len(entries)}

    def lessons_live(self, repo: str, *, limit: int | None = None, max_chars: int | None = None) -> dict:
        """The few lesson classes that keep coming back now, one rule each: a small block for an agent."""
        name, entries = self._lessons_of(repo)
        if entries is None:
            return {"ok": False, "reason": "lessons_not_read", "repo": name, "items": [],
                    "message": "This repository's lessons are not read yet (it is not watched, or the first read is not done)"}
        from agntspace.infra.timezone import to_local  # noqa: PLC0415

        kwargs: dict[str, int] = {}
        if limit is not None:
            kwargs["limit"] = limit
        if max_chars is not None:
            kwargs["max_chars"] = max_chars
        return {"ok": True, "repo": name, "lessons_read": len(entries),
                **live_lessons(entries, to_local(self._now()).date(), **kwargs)}

    async def _count_serves(self, repo: str, source: str, lessons: list[dict | None]) -> None:
        """Keep that these lessons were served. Counting never fails the answer."""
        if self._store is None or not lessons:
            return
        from agntspace.infra.timezone import to_local  # noqa: PLC0415

        try:
            await self._store.record_lesson_serves(repo, to_local(self._now()).date().isoformat(), source, lessons)
        except Exception:  # noqa: BLE001
            log.warning("ci_source: a served lesson was not counted for %s", repo, exc_info=True)

    async def serve_lesson_match(self, repo: str, error: str) -> dict:
        """``lesson_match``, counted: an ask, and the lesson that answered it if one did."""
        out = self.lesson_match(repo, error)
        if self.learning and self.enabled(repo, "lessons") and any(
            r.lower() == repo.lower() for r in self.configured_repos()
        ):
            try:
                reviewed = await self.learning.for_failure(repo, error)
                if reviewed:
                    out = {"ok": True, "repo": out["repo"], "lesson": reviewed, "lessons_read": out.get("lessons_read", 0) + 1}
            except (OSError, ValueError):
                log.warning("Reviewed lesson lookup unavailable for %s", repo, exc_info=True)
        if out.get("ok"):
            await self._count_serves(out["repo"], "match", [out.get("lesson")])
        return out

    async def serve_lessons_live(self, repo: str, *, limit: int | None = None, max_chars: int | None = None) -> dict:
        """``lessons_live``, counted: each class shown is one serving of its newest lesson."""
        out = self.lessons_live(repo, limit=limit, max_chars=max_chars)
        if out.get("ok"):
            await self._count_serves(out["repo"], "live", list(out.get("items") or []))
        return out

    async def lessons_served(self, repo: str, days: int = 30) -> dict:
        """How often lessons were served in the last ``days`` days, and whether their classes came back."""
        from agntspace.infra.timezone import to_local  # noqa: PLC0415

        name, entries = self._lessons_of(repo)
        if self._store is None:
            return {"ok": False, "reason": "not_kept", "repo": name, "message": "Served lessons are not kept in this process"}
        today = to_local(self._now()).date()
        first = (today - timedelta(days=days - 1)).isoformat()
        rows = await self._store.load_lesson_serves(name, first)
        summary = await asyncio.to_thread(served_summary, rows, entries or [])
        return {"ok": True, "repo": name, "days": days, "from": first, "to": today.isoformat(),
                "lessons_read": entries is not None, **summary}

    async def _tell_learning(self, repo: str, st: dict) -> None:
        """Hand the repository's failures and lesson classes to whoever proposes what is missing."""
        if self._on_learning is None or not self.enabled(repo, "lessons"):
            return
        full = self._repeats_full.get(repo)
        if full is None or repo not in self._lesson_entries or not st.get("lessons"):
            return  # one half is not read yet: with no lessons read, "no lesson" cannot be said
        read_from = st["lessons"].get("read_from") or []
        kept = lessons_kept(read_from)
        if not kept and repo not in self._default_branch:
            try:
                await self._gating_for(repo)  # the create-file link needs the branch; kept once read
            except Exception:  # noqa: BLE001 — without it the card's step shows no button, never a wrong one
                log.debug("ci_source: default branch not read for %s", repo, exc_info=True)
        try:
            await self._on_learning(repo, list(full["items"]), list(st["lessons"].get("classes") or []),
                                    lessons_at=lessons_home(read_from), lessons_kept=kept,
                                    default_branch=self._default_branch.get(repo, ""))
        except Exception:  # noqa: BLE001 — proposing is never allowed to break the poll
            log.warning("ci_source: the lesson proposer failed for %s", repo, exc_info=True)

    async def _read_errors(self, repo: str, runs: list[dict]) -> None:
        """Read what a failed job lacks, newest runs first, within this pass's budget.

        A job kept before steps were has no ``failed_step`` key: its run's jobs
        list is read again (one call per run). A failed job with an id and no
        ``error`` key gets its check-run annotations (one call per job). Both
        are written back to the store, so each is read once.
        """
        if not self.enabled(repo, "investigate"):
            return
        remaining = self.rate.get("remaining")
        budget = ERROR_READS_WHEN_BUDGET_OK if isinstance(remaining, int) and remaining > BUDGET_OK else ERROR_READS_PER_POLL
        changed: dict[Any, dict] = {}
        for run in sorted(runs, key=lambda r: r.get("updated") or "", reverse=True):
            if budget <= 0:
                break
            jobs = run.get("jobs") or []
            failed = [j for j in jobs if j.get("conclusion") == "failure"]
            if not failed:
                continue
            if any("failed_step" not in j or not j.get("id") for j in failed):
                budget -= 1
                data = await self._fetch(f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=100")
                fresh = {(j.get("name"), j.get("html_url")): j for j in data.get("jobs") or []}
                for j in jobs:
                    raw = fresh.get((j.get("name"), j.get("url")))
                    if raw is not None:
                        j["id"] = raw.get("id")
                        j["failed_step"] = failed_step_of(raw) if raw.get("conclusion") == "failure" else None
                    else:
                        j.setdefault("failed_step", None)
                changed[run["id"]] = run
            if repo in self._errors_unreadable:
                continue
            for j in failed:
                if "error" in j or not j.get("id"):
                    continue
                if budget <= 0:
                    break
                budget -= 1
                try:
                    notes = await self._fetch(f"repos/{repo}/check-runs/{j['id']}/annotations?per_page=50")
                except GitHubError as exc:
                    if exc.code == "github_rate_limited":
                        raise
                    if exc.code == "github_auth":
                        self._errors_unreadable.add(repo)  # the token may not read checks; steps still group
                        break
                    notes = []  # this job's annotations cannot be read; it is not asked again
                j["error"] = error_of(notes if isinstance(notes, list) else [])
                changed[run["id"]] = run
            if repo in self._errors_unreadable:
                continue
            for j in failed:
                # GitHub attached no usable annotation (a test run that exits 1 says only "exit code 1"):
                # the job's log names the failing test. Read once per job, and marked so it is not asked again.
                if j.get("error") != "" or j.get("log_read") == LOG_READER or not j.get("id"):
                    continue
                if budget <= 0:
                    break
                budget -= 1
                try:
                    text = await self._fetch_text(f"repos/{repo}/actions/jobs/{j['id']}/logs")
                except GitHubError as exc:
                    if exc.code == "github_rate_limited":
                        raise
                    if exc.code == "github_auth":
                        self._errors_unreadable.add(repo)
                        break
                    text = ""  # the log is gone or cannot be read; the job keeps grouping by its step
                j["log_read"] = LOG_READER
                found = await asyncio.to_thread(error_from_log, text)
                if found:
                    j["error"] = found
                    j["error_from"] = "log"
                changed[run["id"]] = run
        if self._store is None:
            return
        for run in changed.values():
            try:
                await self._store.save(repo, {k: v for k, v in run.items() if k != "jobs"}, run.get("jobs") or [])
            except Exception:  # noqa: BLE001
                log.warning("ci_source: could not store failure details of run %s of %s", run.get("id"), repo, exc_info=True)

    # CI KPI trends ------------------------------------------------------------

    async def _kpi_fetch(self, endpoint: str) -> Any:
        """Retry one transient read without replaying the poll or its writes."""
        import httpx  # noqa: PLC0415

        for attempt in range(2):
            try:
                return await self._fetch(endpoint)
            except GitHubError as exc:
                if attempt or exc.status not in (502, 503, 504):
                    raise
            except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError, TimeoutError) as exc:
                if attempt:
                    raise RuntimeError(f"KPI read failed twice ({type(exc).__name__})") from exc
            await asyncio.sleep(0.5)
        raise AssertionError("unreachable")

    async def _gating_for(self, repo: str) -> tuple[dict | None, str]:
        """(the jobs that gate merging or releasing, default branch), read again every GATING_EVERY_S.

        The repository's required checks (branch rules) first; else the jobs ``release`` waits for in
        ``.github/workflows/ci.yml`` (agntspace's own gate); else None, and every job counts.
        """
        hit = self._gating.get(repo)
        if hit and time.monotonic() - hit[0] < GATING_EVERY_S:
            return hit[1], hit[2]
        info = await self._kpi_fetch(f"repos/{repo}")
        reported = str((info or {}).get("default_branch") or "")
        if reported:
            self._default_branch[repo] = reported
        branch = reported or "main"
        gating: dict | None = None
        try:
            rules = await self._kpi_fetch(f"repos/{repo}/rules/branches/{branch}")
            contexts = sorted({
                str(check.get("context") or "")
                for rule in (rules if isinstance(rules, list) else [])
                if rule.get("type") == "required_status_checks"
                for check in (rule.get("parameters") or {}).get("required_status_checks") or []
            } - {""})
            if contexts:
                gating = {"source": "required checks", "workflow": None, "jobs": contexts}
        except GitHubError:
            pass
        if gating is None:
            gating = await self._release_needs(repo)
        self._gating[repo] = (time.monotonic(), gating, branch)
        return gating, branch

    async def _summary_jobs_for(self, repo: str) -> dict[str, list[str]] | None:
        """Workflow name -> the jobs its file declares as summaries of other jobs (``repeats.summary_jobs_of``),
        read again every GATING_EVERY_S.

        None until the workflow list is read, or when no workflow file could be read: then the timing alone
        decides what is a summary job (``repeats.consequence``). Kept by name, as runs carry the workflow name.
        """
        import yaml  # noqa: PLC0415

        hit = self._summary_jobs.get(repo)
        if hit and time.monotonic() - hit[0] < GATING_EVERY_S:
            return hit[1]
        workflows = self._repo_state(repo).get("workflows") or []
        out: dict[str, list[str]] = {}
        for w in workflows:
            path = str(w.get("path") or "")
            if not path.startswith(".github/workflows/") or not path.endswith((".yml", ".yaml")):
                continue  # dynamic workflows (Dependabot, Pages) have no file of their own
            try:
                data = await self._kpi_fetch(f"repos/{repo}/contents/{path}")
                doc = yaml.safe_load(base64.b64decode(str((data or {}).get("content") or "")).decode("utf-8", "replace"))
            except (GitHubError, yaml.YAMLError, binascii.Error, ValueError):
                continue
            out[str(w.get("name") or (doc or {}).get("name") or path)] = summary_jobs_of(doc)
        if not out:
            return None
        self._summary_jobs[repo] = (time.monotonic(), out)
        return out

    async def _release_needs(self, repo: str) -> dict | None:
        import yaml  # noqa: PLC0415

        try:
            data = await self._kpi_fetch(f"repos/{repo}/contents/.github/workflows/ci.yml")
            doc = yaml.safe_load(base64.b64decode(str((data or {}).get("content") or "")).decode("utf-8", "replace")) or {}
        except (GitHubError, yaml.YAMLError, binascii.Error, ValueError):
            return None
        jobs = doc.get("jobs") if isinstance(doc, dict) else None
        needs = ((jobs or {}).get("release") or {}).get("needs") if isinstance(jobs, dict) else None
        if isinstance(needs, str):
            needs = [needs]
        if not isinstance(needs, list) or not needs:
            return None
        names = []
        for job_id in needs:
            spec = jobs.get(job_id) if isinstance(jobs.get(job_id), dict) else {}
            shown = str(spec.get("name") or "")
            names.append(shown if shown and "${{" not in shown else str(job_id))  # GitHub shows the name, else the id
        return {"source": "release.needs", "workflow": str(doc.get("name") or "CI"), "jobs": sorted(set(names))}

    async def _refresh_runs(self, repo: str, runs: list[dict], today: str) -> None:
        """Once a day, check the kept runs of the window against GitHub's run list.

        A row whose ``updated`` matches GitHub's is current and gets its attempt number if it was kept before
        attempts were recorded. A row whose ``updated`` differs is stale (the run was rerun after it was kept):
        its latest jobs are read again, within a budget, and the row replaced. Stamping the new attempt on the
        old jobs would have counted a rerun's failed first attempt as its result.
        """
        kept = [r for r in runs if r.get("id") is not None]
        if not kept or self._attempts_backfilled.get(repo) == today:
            return
        self._attempts_backfilled[repo] = today
        oldest = min((r.get("created") or r.get("updated") or "")[:10] for r in kept)
        listed: dict[int, dict] = {}
        for page in range(1, KPI_RUN_PAGES + 1):
            data = await self._kpi_fetch(f"repos/{repo}/actions/runs?created=%3E%3D{oldest}&per_page=100&page={page}")
            batch = data.get("workflow_runs") or []
            for r in batch:
                listed[int(r["id"])] = r
            if len(batch) < 100:
                break
        names = {r["name"] for r in self._repo_state(repo)["runners"]}
        rereads = KPI_STALE_RUN_READS
        for run in sorted(kept, key=lambda r: r.get("updated") or "", reverse=True):
            fresh = listed.get(int(run["id"]))
            if fresh is None or fresh.get("status") != "completed":
                continue
            if fresh.get("updated_at") == run.get("updated"):
                if run.get("attempt") is not None:
                    continue
                run["attempt"], run["head_sha"] = fresh.get("run_attempt"), fresh.get("head_sha")
            else:
                if rereads <= 0:
                    continue
                rereads -= 1
                try:
                    data = await self._kpi_fetch(f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=100")
                except GitHubError:
                    break
                run.clear()
                run.update({**slim_run(fresh), "jobs": [slim_job(j, names) for j in data.get("jobs") or []]})
                self._completed_jobs.pop((repo, int(fresh["id"])), None)
                self._completed_updated.pop((repo, int(fresh["id"])), None)
            if self._store is not None:
                with contextlib.suppress(Exception):
                    await self._store.save(repo, {k: v for k, v in run.items() if k != "jobs"}, run.get("jobs") or [])

    async def _first_attempts(self, repo: str, runs: list[dict]) -> dict[int, list[dict]]:
        """First-attempt jobs of rerun runs: kept ones, plus newly read ones within this pass's budget."""
        firsts: dict[int, list[dict]] = {}
        if self._store is not None:
            with contextlib.suppress(Exception):
                firsts = await self._store.load_first_attempts(repo)
        remaining = self.rate.get("remaining")
        budget = KPI_ATTEMPT_READS_WHEN_BUDGET_OK if isinstance(remaining, int) and remaining > BUDGET_OK else KPI_ATTEMPT_READS
        names = {r["name"] for r in self._repo_state(repo)["runners"]}
        reruns = [r for r in runs if isinstance(r.get("attempt"), int) and r["attempt"] > 1 and int(r["id"]) not in firsts]
        for run in sorted(reruns, key=lambda r: r.get("updated") or "", reverse=True)[:budget]:
            try:
                data = await self._kpi_fetch(f"repos/{repo}/actions/runs/{run['id']}/attempts/1/jobs?per_page=100")
            except GitHubError as exc:
                if exc.code == "github_not_found":
                    continue
                break
            jobs = [slim_job(j, names) for j in data.get("jobs") or []]
            firsts[int(run["id"])] = jobs
            if self._store is not None:
                with contextlib.suppress(Exception):
                    await self._store.save_first_attempt(repo, int(run["id"]), jobs)
        return firsts

    def _local_days(self, now: datetime) -> tuple[Any, Callable[[str], str], Callable[[str], tuple[datetime, datetime]]]:
        """(today in the user's timezone, ISO time -> local day, local day -> its UTC start and end)."""
        from agntspace.infra.timezone import to_local  # noqa: PLC0415

        local_now = to_local(now)
        tz = local_now.tzinfo

        def day_of(iso: str) -> str:
            try:
                return to_local(datetime.fromisoformat(iso.replace("Z", "+00:00"))).date().isoformat()
            except ValueError:
                return ""

        def day_bounds(day: str) -> tuple[datetime, datetime]:
            start = datetime.fromisoformat(day).replace(tzinfo=tz)
            return start.astimezone(UTC), (start + timedelta(days=1)).astimezone(UTC)

        return local_now.date(), day_of, day_bounds

    async def poll_kpis(self, repo: str) -> None:
        """Per-day CI KPIs for the last two weeks (see ``kpis.py``)."""
        async def go(st: dict) -> None:
            now = self._now()
            today, day_of, day_bounds = self._local_days(now)

            gating, branch = await self._gating_for(repo)
            runs: dict[int, dict] = {}
            for run in (self._history.get(repo) or {}).values():
                runs[int(run["id"])] = run
            if not runs and self._store is not None:
                since = (now - timedelta(days=WINDOW_DAYS)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
                for run, jobs in await self._store.load(repo, since):
                    runs[int(run["id"])] = {**run, "jobs": jobs}
            for run in self._today_runs.get(repo) or []:
                if run.get("status") == "completed" and run.get("jobs") is not None and run.get("id") is not None:
                    runs.setdefault(int(run["id"]), run)
            finished = list(runs.values())
            await self._refresh_runs(repo, finished, today.isoformat())
            firsts = await self._first_attempts(repo, finished)
            snap = learning_snapshot(st.get("repeats"), st.get("lessons"))
            learning: dict[str, dict] = {}
            if self._store is not None:
                with contextlib.suppress(Exception):
                    if snap is not None:
                        await self._store.save_learning(repo, today.isoformat(), snap)
                    learning = await self._store.load_learning(repo, (today - timedelta(days=WINDOW_DAYS)).isoformat())
            elif snap is not None:
                learning = {today.isoformat(): snap}
            # Copies: a first attempt joins the computation, never the stored run row.
            prepared = [{**r, "first_attempt": firsts[int(r["id"])]} if int(r["id"]) in firsts else r for r in finished]
            summary = await self._summary_jobs_for(repo)
            st["kpis"] = await asyncio.to_thread(
                compute_kpis, prepared, today=today, day_of=day_of, day_bounds=day_bounds, now=now,
                gating=gating, default_branch=branch, learning=learning, summary=summary,
            )
        await self._guard(repo, "kpis", go)
        st = self._repo_state(repo)
        if self._store is not None and st.get("kpis") and "kpis" not in st["errors"]:
            # Its own error key: a history that cannot be written must not read as "the KPIs failed".
            await self._guard(repo, "kpi_history", self._keep_kpi_days)

    async def _keep_kpi_days(self, st: dict) -> None:
        """Keep the computed days on automation.db: the runs behind them are pruned, the KPI is not."""
        kpis = st["kpis"]
        rows = [stored_day(p) for p in kpis["days"] if kpi_day_observed(p, kpis.get("covered_from"))]
        await self._store.save_kpi_days(st["repo"], rows, (kpis.get("gating") or {}).get("source") or "")

    # earlier days ----------------------------------------------------------

    async def poll_backfill(self, repo: str) -> None:
        """Read the finished runs of earlier days from GitHub once, newest day first, and keep them.

        The page keeps runs only from the day it first saw them, so its two-week trends stayed half empty for
        two weeks after an install or an upgrade. A day is listed once, each of its finished runs not kept yet
        costs one jobs call, and only while more than BACKFILL_FLOOR calls are left this hour. A day older than
        the two-week trend gets its KPI row here, since no live pass computes it again.
        """
        if self._store is None:
            return

        async def go(st: dict) -> None:
            now = self._now()
            today, day_of, day_bounds = self._local_days(now)
            days = [(today - timedelta(days=i)).isoformat() for i in range(1, BACKFILL_DAYS + 1)]
            bf = self._backfill.setdefault(repo, {"done": None, "day": None, "pending": [], "runs_read": 0, "listed": 0})
            if bf["done"] is None:
                bf["done"] = await self._store.backfill_days(repo)

            def status() -> None:
                todo = sum(1 for d in days if d not in bf["done"])
                st["backfill"] = {"days": len(days), "days_done": len(days) - todo, "runs_read": bf["runs_read"],
                                  "day": bf["day"] if todo else None, "pending": len(bf["pending"]) if todo else 0}

            status()
            todo = [d for d in days if d not in bf["done"]]
            remaining = self.rate.get("remaining")
            if not todo or (isinstance(remaining, int) and remaining <= BACKFILL_FLOOR):
                return
            if bf["day"] not in todo:
                day = todo[0]
                lo, hi = (t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in day_bounds(day))
                listed: list[dict] = []
                for page in range(1, BACKFILL_MAX_PAGES + 1):
                    data = await self._fetch(f"repos/{repo}/actions/runs?created={lo}..{hi}&per_page=100&page={page}")
                    batch = data.get("workflow_runs") or []
                    listed.extend(batch)
                    if len(batch) < 100:
                        break
                else:
                    log.warning("ci_source: %s had more than %d runs on %s; the rest are not read", repo, len(listed), day)
                # Runs created on that local day; "created" is inclusive at both ends, so the end is checked here.
                finished = [r for r in listed if r.get("id") is not None and r.get("status") == "completed"
                            and day_of(r.get("created_at") or "") == day]
                kept = await self._store.stored_run_ids(repo, [int(r["id"]) for r in finished])
                bf.update(day=day, pending=[r for r in finished if int(r["id"]) not in kept], listed=len(finished))
            day = bf["day"]
            names = {r["name"] for r in st["runners"]}
            for _ in range(BACKFILL_JOB_READS):
                if not bf["pending"]:
                    break
                run = bf["pending"][0]
                data = await self._fetch(f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=100")
                await self._store.save(repo, slim_run(run), [slim_job(j, names) for j in data.get("jobs") or []])
                bf["pending"].pop(0)
                bf["runs_read"] += 1
            if not bf["pending"]:
                await self._store.mark_backfill_day(repo, day, bf["listed"])
                bf["done"].add(day)
                bf["day"] = None
                # Repeat mistakes and the KPIs read the kept runs again on their next pass.
                self._history_at[repo] = float("-inf")
                if day < (today - timedelta(days=TREND_DAYS - 1)).isoformat():
                    await self._keep_backfilled_kpi_day(repo, day, now)
            status()

        await self._guard(repo, "backfill", go)

    async def _keep_backfilled_kpi_day(self, repo: str, day: str, now: datetime) -> None:
        """The KPI row of one earlier day, from its kept runs; learning numbers already kept for it stay."""
        _today, day_of, day_bounds = self._local_days(now)
        lo, hi = day_bounds(day)
        # From two days before: a branch that turned red then is still red at the start of this day.
        since = (lo - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        until = (hi + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        stored = await self._store.load(repo, since, until)
        firsts = await self._store.load_first_attempts(repo)
        runs = []
        for run, jobs in stored:
            row = {**run, "jobs": jobs}
            if int(run["id"]) in firsts:
                row["first_attempt"] = firsts[int(run["id"])]
            runs.append(row)
        gating, branch = await self._gating_for(repo)
        summary = await self._summary_jobs_for(repo)
        result = await asyncio.to_thread(
            compute_kpis, runs, today=datetime.fromisoformat(day).date(), day_of=day_of, day_bounds=day_bounds,
            now=now, gating=gating, default_branch=branch, learning=None, days=1, summary=summary,
        )
        point = result["days"][0]
        if not kpi_day_observed(point, result.get("covered_from")):
            return
        row = stored_day(point)
        for old in await self._store.load_kpi_days(repo, day, day):
            for key in DAY_LEARNING:
                if row.get(key) is None:
                    row[key] = old.get(key)
        await self._store.save_kpi_days(repo, [row], (result.get("gating") or {}).get("source") or "")

    async def poll_lessons(self, repo: str) -> None:
        """List the repository's lesson files, read the changed ones, and count classes."""
        async def go(st: dict) -> None:
            from agntspace.infra.timezone import to_local  # noqa: PLC0415

            owner, name = repo.split("/", 1)
            head = f"repository(owner: {json.dumps(owner)}, name: {json.dumps(name)})"
            listing = (await self._graphql(
                f"query {{ {head} {{"
                f' file: object(expression: "HEAD:{LESSON_FILE}") {{ ... on Blob {{ oid byteSize }} }}'
                f' learned: object(expression: "HEAD:{LESSONS_LEARNED}") {{ ... on Blob {{ oid byteSize }} }}'
                ' mirror: object(expression: "HEAD:.agntspace-lessons.json") { ... on Blob { oid byteSize } }'
                f' archive: object(expression: "HEAD:{LESSON_ARCHIVE_DIR}") {{ ... on Tree {{ entries {{ name oid type size }} }} }}'
                f' dir: object(expression: "HEAD:{LESSON_DIR}") {{ ... on Tree {{ entries {{ name oid type size }} }} }}'
                " } }", repo,
            )).get("repository") or {}
            wanted: list[tuple[str, str, bool, int]] = []
            learned = listing.get("learned") or {}
            if learned.get("oid"):
                wanted.append((LESSONS_LEARNED, learned["oid"], True, int(learned.get("byteSize") or 0)))
            lesson_file = listing.get("file") or {}
            if lesson_file.get("oid"):
                wanted.append((LESSON_FILE, lesson_file["oid"], True, int(lesson_file.get("byteSize") or 0)))
            for e in (listing.get("archive") or {}).get("entries") or []:
                if e.get("type") == "blob" and _ARCHIVE_NAME.match(e.get("name") or ""):
                    wanted.append((f"{LESSON_ARCHIVE_DIR}/{e['name']}", e["oid"], True, int(e.get("size") or 0)))
            for e in (listing.get("dir") or {}).get("entries") or []:
                n = str(e.get("name") or "")
                if e.get("type") == "blob" and n.endswith(".md") and not n.startswith("_") and n.lower() != "readme.md":
                    wanted.append((f"{LESSON_DIR}/{n}", e["oid"], False, int(e.get("size") or 0)))
            # Anyone who can push to a followed repository writes these files, so what is kept is bounded per
            # repository: newest first (the lessons file, then dated files by name, latest first) up to
            # LESSON_TOTAL_MAX bytes and LESSON_ENTRIES_MAX entries; the rest is left out and counted.
            wanted = [w for w in wanted if _OID.match(w[1] or "")]
            wanted = (
                [w for w in wanted if w[0] == LESSON_FILE]
                + sorted((w for w in wanted if w[0] != LESSON_FILE), key=lambda w: w[0].rsplit("/", 1)[-1], reverse=True)
            )[:LESSON_FILES_MAX]
            budget = LESSON_TOTAL_MAX
            allowed: list[tuple[str, str, bool, int]] = []
            cache = self._lesson_files.setdefault(repo, {})
            for path in [p for p in cache if p not in {w[0] for w in wanted}]:
                cache.pop(path, None)
            for w in wanted:
                if w[3] > LESSON_TEXT_MAX or w[3] > budget:
                    # Not fetched. "budget" is looked at again on every listing, since newer files can push it out.
                    cache[w[0]] = (w[1], [], "large" if w[3] > LESSON_TEXT_MAX else "budget")
                    continue
                budget -= w[3]
                allowed.append(w)

            def stale(w: tuple[str, str, bool, int]) -> bool:
                hit = cache.get(w[0])
                return hit is None or hit[0] != w[1] or hit[2] in ("budget", "retry")

            missing = [w for w in allowed if stale(w)]
            room = LESSON_ENTRIES_MAX - sum(len(cache[w[0]][1]) for w in allowed if not stale(w))
            # GraphQL batches in listing order; a file GraphQL would cut short is a chunk of its own, read through REST.
            batch: list[tuple[str, str, bool, int]] = []
            chunks: list[tuple[bool, list[tuple[str, str, bool, int]]]] = []
            for w in missing:
                if w[3] > LESSON_GRAPHQL_TEXT_MAX:
                    if batch:
                        chunks.append((False, batch))
                        batch = []
                    chunks.append((True, [w]))
                    continue
                if batch and (len(batch) >= LESSON_BATCH_FILES or sum(b[3] for b in batch) + w[3] > LESSON_BATCH_BYTES):
                    chunks.append((False, batch))
                    batch = []
                batch.append(w)
            if batch:
                chunks.append((False, batch))
            for through_rest, chunk in chunks:
                if room <= 0:
                    for path, oid, _many, _size in chunk:
                        cache[path] = (oid, [], "budget")  # the entry limit is reached: not fetched
                    continue
                texts: dict[str, tuple[str | None, str | None]] = {}
                if through_rest:
                    for path, oid, _many, _size in chunk:
                        texts[path] = await self._lesson_text_rest(repo, oid)
                else:
                    fields = " ".join(f'b{i}: object(oid: "{w[1]}") {{ ... on Blob {{ text isTruncated }} }}' for i, w in enumerate(chunk))
                    blobs = (await self._graphql(f"query {{ {head} {{ {fields} }} }}", repo)).get("repository") or {}
                    for i, (path, oid, _many, _size) in enumerate(chunk):
                        blob = blobs.get(f"b{i}") or {}
                        text = blob.get("text")
                        if text is None:
                            texts[path] = (None, "unreadable")  # binary: left out, counted, not asked again
                        elif blob.get("isTruncated"):
                            texts[path] = await self._lesson_text_rest(repo, oid)  # the listed size was too small
                        else:
                            texts[path] = (text, None)
                    del blobs
                readable: list[tuple[str, str, bool]] = []
                for path, oid, many, _size in chunk:
                    text, reason = texts[path]
                    if text is None or len(text) > LESSON_TEXT_MAX:
                        cache[path] = (oid, [], reason or "large")
                        continue
                    readable.append((path, text, many))
                del texts
                # Parsed off the event loop, and only up to the entries still allowed.
                parsed = await asyncio.to_thread(parse_lessons, readable, room)
                stopped = len(parsed) >= room  # the limit cut parsing short: files left without entries wait
                room -= len(parsed)
                by_path: dict[str, list[dict]] = {path: [] for path, _text, _many in readable}
                for entry in parsed:
                    by_path[entry["path"]].append(entry)
                oids = {w[0]: w[1] for w in chunk}
                for path, file_entries in by_path.items():
                    reason = "budget" if stopped and not file_entries else None
                    if path == LESSONS_LEARNED and not file_entries and not stopped:
                        reason = "unsupported"
                    cache[path] = (oids[path], file_entries, reason)
                del readable  # the raw text is not kept; entries hold a bounded start of each lesson
            kept = [w for w in wanted if (cache.get(w[0]) or ("", [], "x"))[2] is None]
            entries = [e for w in kept for e in cache[w[0]][1]][:LESSON_ENTRIES_MAX]
            self._lesson_entries[repo] = entries
            if self.learning and self.enabled(repo, "lessons"):
                try:
                    registry = self.learning.registry
                    await asyncio.to_thread(registry.ingest, repo, entries)
                    mirror = listing.get("mirror") or {}
                    oid = mirror.get("oid", "")
                    if _OID.fullmatch(oid) and not await asyncio.to_thread(registry.received, repo, oid):
                        if int(mirror.get("byteSize") or 0) > LESSON_TEXT_MAX:
                            raise ValueError("Registry mirror exceeds the lesson blob limit")
                        text, problem = await self._lesson_text_rest(repo, oid)
                        if problem or not text:
                            raise ValueError("Unreadable registry mirror")
                        await asyncio.to_thread(registry.receive, repo, oid, text)
                    st["registry_error"] = False
                except Exception:
                    st["registry_error"] = True
                    log.warning("ci_source: registry sync incomplete for %s", repo)
            stats = await asyncio.to_thread(lesson_stats, entries, to_local(self._now()).date())
            stats["files"] = len(kept)
            stats["skipped_files"] = sum(1 for _oid, _entries, reason in cache.values() if reason is not None)
            stats["entries_capped"] = len(entries) >= LESSON_ENTRIES_MAX
            stats["read_from"] = sorted({w[0].rsplit("/", 1)[0] + "/" if w[0] not in (LESSON_FILE, LESSONS_LEARNED) else w[0] for w in kept})
            stats["looked_in"] = [LESSON_FILE, f"{LESSON_ARCHIVE_DIR}/", f"{LESSON_DIR}/", LESSONS_LEARNED]
            st["lessons"] = stats
            repeats = st.get("repeats")
            full = self._repeats_full.get(repo)
            if repeats and full:
                rematched = await asyncio.to_thread(repeats_for_page, full, entries)
                await self.apply_reviewed(repo, full, rematched)
                st["repeats"] = {**rematched, "errors_readable": repeats.get("errors_readable")}
            await self._tell_learning(repo, st)
        await self._guard(repo, "lessons", go)

    async def _lesson_text_rest(self, repo: str, oid: str) -> tuple[str | None, str | None]:
        """One lesson file by blob id through REST, which does not cut text short: (text, None) or (None, why not)."""
        try:
            data = await self._fetch(f"repos/{repo}/git/blobs/{oid}")
        except GitHubError as exc:
            log.info("ci_source: lesson blob %s of %s not read (%s); tried again on the next listing", oid, repo, exc.code)
            return None, "retry"
        if not isinstance(data, dict) or data.get("encoding") != "base64":
            return None, "unreadable"
        if int(data.get("size") or 0) > LESSON_TEXT_MAX:
            return None, "large"
        try:
            raw = base64.b64decode(str(data.get("content") or ""))
        except (binascii.Error, ValueError):
            return None, "unreadable"
        del data
        if len(raw) > LESSON_TEXT_MAX:
            return None, "large"
        try:
            return raw.decode("utf-8"), None
        except UnicodeDecodeError:
            return None, "unreadable"  # not text: left out, counted, not asked again

    def _estimate(self, st: dict) -> None:
        all_slots = (self.local or {}).get("slots") or []
        # The repository's own slots, or its organisation's when it has none;
        # a probe that reports no repository (an older script) counts every slot.
        labelled = [s for s in all_slots if s.get("repo")]
        if labelled:
            relations = [slot_relation(s, st["repo"]) for s in labelled]
            slots = relations.count("repo") or relations.count("org")
        else:
            slots = len(all_slots)
        st["estimates"] = pr_estimates(
            st["live"], st.get("typicals") or {}, st["runners"], datetime.now(UTC).isoformat(), slots,
        )

    async def poll_local(self) -> None:
        distro = self.configured_distro()
        if not distro:
            self.local, self.local_error = None, None
            return
        try:
            if self._local_override is not None:
                self.local = await self._local_override()
            elif sys.platform == "win32":
                self.local = await self._probe_windows(distro)
            elif sys.platform == "darwin":
                self.local = await self._probe_here(MAC_SCRIPT, "macos")
            else:
                self.local = await self._probe_here(LOCAL_SCRIPT, "linux")
            self.local = await self._with_machine_agent_runners(self.local)
            self.local_error = None
            self._local_at = self._now().isoformat()
            # A distribution that stopped is not read any more, but its last read still names its runners.
            reads = [self.local or {}, *(last.get("probe") or {} for last in self._wsl_last.values())]
            self._seen_here |= {(s["name"], s.get("repo") or "") for r in reads for s in r.get("slots") or [] if s.get("name")}
            self._place_today_again()
        except Exception as exc:  # noqa: BLE001
            # The previous read stays, and snapshot() marks it not current.
            self.local_error = str(exc)[:300]

    async def _with_machine_agent_runners(self, local: dict | None) -> dict | None:
        """``local`` plus the runners this computer's machine agent runs.

        Those runners are the agent's child processes, so the service probes
        above never list them; a computer joined to another AgntSpace drew no
        runners on its own Overview (owner, 2026-11-30). A slot a probe
        already listed by name is not added twice.
        """
        try:
            extra = await asyncio.to_thread(machine_agent_slots, self._machine_runners_dir())
        except Exception:  # noqa: BLE001 — the service probe's read stands without them
            log.warning("could not read the machine agent's runners", exc_info=True)
            return local
        if not extra:
            return local
        kind = {"darwin": "macos", "win32": "windows"}.get(sys.platform, "linux")
        local = dict(local or {"kind": kind, "distro": "", "state": "Running", "slots": []})
        known = {str(s.get("name") or "") for s in local.get("slots") or []}
        local["slots"] = [*(local.get("slots") or []), *(s for s in extra if s["name"] not in known)]
        return local

    async def _probe_here(self, script: str, kind: str) -> dict:
        """Runner services on this machine itself (Linux systemd, macOS launchd)."""
        _code, out, err = await _run([sys.executable, "-I", "-"], stdin=script, timeout=20)
        if "##UPTIME" not in out:
            raise RuntimeError((err.strip() or "the runner probe returned no output")[:300])
        return {"kind": kind, "distro": "", "state": "Running", **parse_local(out)}

    async def _wsl_distros(self) -> list[tuple[str, str]]:
        """``(name, state)`` per WSL distribution; raises when Windows does not say.

        A failed list is not "no distributions": a busy computer can fail it
        while every runner keeps working (2026-11-17, seen once at 97% CPU).
        """
        code, out, err = await _run(["wsl", "-l", "-v"], timeout=10)
        if code != 0:
            raise RunnerReadError(
                "timeout" if code == _TIMED_OUT else "list_failed",
                (err.strip() or f"wsl -l -v exited with code {code}")[:300],
            )
        rows = [line.replace("*", " ").split() for line in out.splitlines()]
        return [(r[0], r[1]) for r in rows[1:] if len(r) >= 2 and valid_distro(r[0])]

    async def _probe_wsl(self, distro: str) -> dict:
        code, out, err = await _run(["wsl", "-d", distro, "--", "python3", "-I", "-"], stdin=LOCAL_SCRIPT, timeout=20)
        if "##UPTIME" not in out:
            # No probe output at all: say why instead of reporting a machine with no runners.
            if code == _TIMED_OUT:
                raise RunnerReadError("timeout", f"{err.strip()} reading the runners in {distro}"[:300])
            raise RunnerReadError(
                "no_output",
                (err.strip() or "the runner distribution returned no probe output")[:300]
                + f" (the probe needs python3 in {distro})",
            )
        return parse_local(out)

    def _stand_in(self, name: str, exc: RunnerReadError, unread: list[dict], *, always: bool) -> dict | None:
        """The last good read of ``name``, marked not current, and an ``unread`` row saying why.

        ``always`` is False for a distribution found by ``auto``: one that held
        no runners at its last good read (or was never read) is not reported, or
        an ordinary distribution without python3 would be a failure forever.
        """
        last = self._wsl_last.get(name)
        slots = ((last or {}).get("probe") or {}).get("slots") or []
        if not slots and not always:
            return None
        unread.append({
            "distro": name, "reason": f"ci_local:{exc.reason}", "error": str(exc),
            "last_read": last["at"] if last else None, "kept": len(slots),
        })
        if not last:
            return None
        probe = copy.deepcopy(last["probe"])
        for slot in probe.get("slots") or []:
            # The job its own log named is as old as that read; GitHub's job list,
            # read on its own schedule, fills `current` again (slots_with_github_jobs).
            slot.update(stale=True, read_at=last["at"], current=None)
        return probe

    async def _read_distro(
        self, name: str, list_error: RunnerReadError | None, unread: list[dict], *, always: bool,
    ) -> dict | None:
        """One distribution's runners: probed, or its last good read when it cannot be read.

        With the distribution list unavailable nothing is probed, because probing
        starts a stopped distribution, and ``auto`` never starts one.
        """
        if list_error is not None:
            return self._stand_in(name, list_error, unread, always=always)
        try:
            probe = await self._probe_wsl(name)
        except RunnerReadError as exc:
            return self._stand_in(name, exc, unread, always=always)
        self._wsl_last[name] = {"probe": copy.deepcopy(probe), "at": self._now().isoformat()}
        await self._keep_wsl_read(name)
        return probe

    async def _restore_wsl_reads(self) -> None:
        """Once per process: the last good read of each distribution kept on automation.db.

        A read already taken in this process wins over a kept one.
        """
        if self._wsl_restored or self._store is None:
            self._wsl_restored = True
            return
        self._wsl_restored = True
        try:
            kept = await self._store.load_local_reads()
        except Exception as exc:  # noqa: BLE001
            log.warning("could not restore the kept runner reads: %s", exc)
            return
        for name, last in kept.items():
            if not valid_distro(name) or name in self._wsl_last:
                continue
            self._wsl_last[name] = last
            try:
                self._wsl_kept[name] = (_runner_signature(last["probe"]), datetime.fromisoformat(last["at"]))
            except (KeyError, TypeError, ValueError):
                continue

    async def _keep_wsl_read(self, name: str) -> None:
        """Keep ``name``'s good read on automation.db when its runners changed or the kept copy is old."""
        if self._store is None:
            return
        last = self._wsl_last[name]
        signature = _runner_signature(last["probe"])
        now = self._now()
        before = self._wsl_kept.get(name)
        if before is not None and before[0] == signature and (now - before[1]).total_seconds() < LOCAL_READ_REFRESH_S:
            return
        try:
            await self._store.save_local_read(name, last["probe"], last["at"])
        except Exception as exc:  # noqa: BLE001
            # The in-memory read still stands in for this process; only a restart loses it.
            log.warning("could not keep the runner read of %s: %s", name, exc)
            return
        self._wsl_kept[name] = (signature, now)

    async def _windows_services(self) -> list[dict]:
        script = (
            "Get-CimInstance Win32_Service -Filter \"Name LIKE 'actions.runner.%'\" | "
            "Select-Object Name,State,PathName | ConvertTo-Json -Compress"
        )
        code, out, _err = await _run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], timeout=20)
        if code != 0 or not out.strip():
            return []
        try:
            rows = json.loads(out)
        except ValueError:
            return []
        return windows_service_slots(rows if isinstance(rows, list) else [rows])

    async def _probe_windows(self, distro: str) -> dict:
        """Runner slots in WSL distributions plus Windows-service runners.

        ``auto`` probes every running distribution and keeps those that hold
        runner services; a stopped one is never started. A named distribution
        is probed alone and reported even when it is stopped.

        A distribution that cannot be read is listed in ``unread`` with why, and
        its last good read stands in, marked not current (2026-11-17: one failed
        read under load dropped 12 of 13 runners and every repository they serve
        from the page, with no error).
        """
        await self._restore_wsl_reads()
        list_error: RunnerReadError | None = None
        try:
            listed: list[tuple[str, str]] = await self._wsl_distros()
        except RunnerReadError as exc:
            # Which distributions are running is unknown: those read before stand in.
            listed, list_error = [(name, "Running") for name in self._wsl_last], exc
        local: dict[str, Any] = {"distro": "", "state": "Running", "slots": [], "unread": []}
        if distro == AUTO_DISTRO:
            found = []
            for name, state in listed:
                if state != "Running":
                    continue
                probe = await self._read_distro(name, list_error, local["unread"], always=False)
                if probe and probe.get("slots"):
                    found.append((name, probe))
            for name, probe in found:
                for slot in probe["slots"]:
                    slot["distro"] = name
                local["slots"].extend(probe["slots"])
                for key in ("host", "uptime_s", "load", "mem", "cpus"):
                    if key not in local and probe.get(key) is not None:
                        local[key] = probe[key]
            local["distro"] = ", ".join(name for name, _ in found)
            if list_error is not None and not local["unread"]:
                # Nothing was read before, or nothing kept held runners, so no distribution stood in and
                # none can be named. The listing still failed: say so, or a hung wsl.exe reads as "no WSL
                # runners" (2026-12-02, after a restart: 3 of 4 repositories gone with no word).
                local["unread"].append({
                    "distro": WSL_SOURCE, "reason": f"ci_local:{list_error.reason}", "error": str(list_error),
                    "last_read": None, "kept": 0,
                })
        else:
            fallback = "Unknown" if list_error is not None else "Missing"
            state = next((st for name, st in listed if name == distro), fallback)
            local["distro"], local["state"] = distro, state
            if state in ("Running", "Unknown"):
                probe = await self._read_distro(distro, list_error, local["unread"], always=True) or {}
                for slot in probe.get("slots") or []:
                    slot["distro"] = distro
                local.update({k: v for k, v in probe.items() if k != "slots"})
                local["slots"] = probe.get("slots") or []
        local["slots"].extend(await self._windows_services())
        local["kind"] = "wsl" if local["distro"] else "windows"
        return local

    async def repo_choices(self) -> dict:
        """Repositories the user can pick: their runners' and their GitHub account's.

        GitHub may be unreachable (no token, no gh); the runners' repositories
        and the current list still come back, with the reason.
        """
        detected = repos_from_slots((self.local or {}).get("slots") or [])
        account: list[str] = []
        error: dict | None = None
        try:
            rows = await self._fetch("user/repos?per_page=100&sort=pushed")
            account = [str(r.get("full_name")) for r in rows or [] if valid_repo(str(r.get("full_name") or ""))]
        except GitHubError as exc:
            error = {"code": exc.code, "message": str(exc)}
        installed = self.github_app.record.get("repositories", {})
        if installed:
            account = list(dict.fromkeys([*installed, *account]))
        return {
            "chosen": self.configured_repos(), "saved": self.repos_chosen(), "detected": detected,
            "account": account, "max": MAX_REPOS, "error": error,
        }

    # loops ---------------------------------------------------------------

    async def _loop(self, fn: Callable[[], Awaitable[None]], every: float, *, budgeted: bool = True) -> None:
        while True:
            try:
                await fn()
            except Exception:  # noqa: BLE001
                log.debug("ci_source loop failed", exc_info=True)
            wait = every * (self._stretch() if budgeted else 1.0)
            self._wake.clear()
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), wait)

    async def _each_repo(self, poll: Callable[[str], Awaitable[None]]) -> None:
        for repo in self.configured_repos():
            await poll(repo)

    def start(self) -> None:
        if self._tasks:
            return

        async def rate_loop() -> None:
            while True:
                await self._refresh_rate()
                await asyncio.sleep(120)

        async def today_after_live() -> None:
            await asyncio.sleep(5)
            await self._loop(lambda: self._each_repo(self.poll_today), TODAY_EVERY_S)

        async def lessons_after_today() -> None:
            await asyncio.sleep(15)
            await self._loop(lambda: self._each_repo(self.poll_lessons), LESSONS_EVERY_S)

        async def repeats_after_lessons() -> None:
            await asyncio.sleep(25)
            await self._loop(lambda: self._each_repo(self.poll_repeats), REPEATS_EVERY_S)

        async def kpis_after_repeats() -> None:
            await asyncio.sleep(45)
            await self._loop(lambda: self._each_repo(self.poll_kpis), KPIS_EVERY_S)

        async def backfill_after_kpis() -> None:
            await asyncio.sleep(90)
            await self._loop(lambda: self._each_repo(self.poll_backfill), BACKFILL_EVERY_S)

        self._tasks = [
            asyncio.create_task(kpis_after_repeats(), name="ci-kpis"),
            asyncio.create_task(backfill_after_kpis(), name="ci-backfill"),
            asyncio.create_task(lessons_after_today(), name="ci-lessons"),
            asyncio.create_task(repeats_after_lessons(), name="ci-repeats"),
            asyncio.create_task(self._loop(lambda: self._each_repo(self.poll_workflows), WORKFLOWS_EVERY_S), name="ci-workflows"),
            asyncio.create_task(self._loop(lambda: self._each_repo(self.poll_live), LIVE_EVERY_S), name="ci-live"),
            asyncio.create_task(today_after_live(), name="ci-today"),
            asyncio.create_task(self._loop(self.poll_local, LOCAL_EVERY_S, budgeted=False), name="ci-local"),
            asyncio.create_task(rate_loop(), name="ci-rate"),
        ]

    def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
        self._tasks = []

    # read ----------------------------------------------------------------

    def machine_runners(self, runners: list[dict]) -> list[dict]:
        """A joined machine's runners with the job each holds (runners_with_github_jobs).

        The one read behind the Machines page, the runner chassis and the
        machines_status tool, so they cannot disagree about a runner.
        """
        return runners_with_github_jobs(runners, [self.repos[r] for r in self.configured_repos() if r in self.repos])

    def snapshot(self) -> dict:
        repos = self.configured_repos()
        states = [self.repos.get(r) or self._repo_state(r) for r in repos]
        local = self.local
        unread = list((local or {}).get("unread") or [])
        if self.local_error:
            # The whole read failed (poll_local): the previous read stands in, not current.
            slots = (local or {}).get("slots") or []
            unread.append({
                "distro": (local or {}).get("distro") or "", "reason": "ci_local:error", "error": self.local_error,
                "last_read": self._local_at, "kept": len(slots),
            })
            if local:
                local = {**local, "slots": [
                    {**s, "stale": True, "read_at": s.get("read_at") or self._local_at, "current": None} for s in slots
                ]}
        if local and local.get("slots"):
            local = {**local, "slots": slots_with_github_jobs(local["slots"], states)}
        return {
            "now": datetime.now(UTC).isoformat(),
            "auth": "app" if self.github_app.record else (self.auth if self.auth != "none" or not self._token() else "token"),
            "token_saved": bool(self._token()),
            "repos": states,
            "wsl_distro": self.configured_distro(),
            # False until the user saves Sources: the list then is the
            # repositories this machine's runners serve.
            "repos_saved": self.repos_chosen(),
            "local": local,
            "local_error": self.local_error,
            # Runner sources this read could not reach: why, when they were last
            # read, and how many runners from that read stand in (marked `stale`).
            "local_unread": unread,
            "api_calls": self.api_calls,
            "api_not_modified": self.not_modified,
            "rate": self.rate,
            "stretched": self._stretch() > 1,
        }

    # ── the code a running job executes ──

    def running_jobs(self, which: str, repo: str = "") -> list[tuple[str, dict, dict]]:
        """``(repository, run, job)`` for each running job with this GitHub job id, runner name or job name."""
        want = which.strip().lower()
        rows = [
            (st["repo"], run, job)
            for st in self.snapshot()["repos"] if not repo or st["repo"].lower() == repo.strip().lower()
            for run in st["live"] for job in run.get("jobs") or [] if job.get("status") == "in_progress"
        ]
        for key in ("id", "runner", "name"):
            hits = [r for r in rows if want and str(r[2].get(key) or "").lower() == want]
            if hits:
                return hits
        return []

    async def running_code(self, repo: str, run: dict, job: dict) -> dict:
        """What this job executes now: its step, that step's code, and the runner's log where one can be read.

        A part that is missing says why (``code_missing``, ``log_missing``); nothing
        stands in for it. Answers are kept for a few seconds, so several open pages
        ask GitHub and the runner once.
        """
        key = (repo, int(job["id"]))
        async with self._code_lock:
            now = time.monotonic()
            self._code = {k: v for k, v in self._code.items() if now - v[0] < CODE_EVERY_S}
            if key not in self._code:
                self._code[key] = (now, await self._read_code(repo, run, job))
            return copy.deepcopy(self._code[key][1])

    async def _read_code(self, repo: str, run: dict, job: dict) -> dict:
        out: dict[str, Any] = {
            "repo": repo, "run_id": run["id"], "job_id": job["id"], "job": job.get("name"), "url": job.get("url"),
            "status": job.get("status"), "conclusion": job.get("conclusion"), "runner": job.get("runner"),
            "started": job.get("started"), "steps": [], "step": None,
            "code": None, "code_missing": None, "log": None, "log_missing": None,
        }
        # A busy computer can take many seconds to answer for its log. The code does not wait for
        # it: the read goes on, the answer says so, and a later ask picks the lines up.
        key = (repo, int(job["id"]))
        self._log_reads = {k: t for k, t in self._log_reads.items() if k == key or not t.done()}
        asked = time.monotonic()
        log_read = self._log_reads.get(key)
        if log_read is None:
            log_read = self._log_reads[key] = asyncio.create_task(self._read_job_log(job))
        try:
            # This one job: a run's whole list can hold a hundred, and takes seconds.
            fresh = await self._fetch(f"repos/{repo}/actions/jobs/{job['id']}") or {}
            out["status"] = fresh.get("status") or out["status"]
            out["conclusion"] = fresh.get("conclusion")
            out["steps"] = [
                {"number": s.get("number"), "name": s.get("name"), "status": s.get("status"),
                 "conclusion": s.get("conclusion"), "started": s.get("started_at")}
                for s in fresh.get("steps") or []
            ]
            step, nth = job_code.current_step(out["steps"])
            out["step"] = step
            if step is None:
                out["code_missing"] = {"reason": "no_step"}
            else:
                out["code"] = await self._step_code(repo, run, str(job.get("name") or ""), str(step.get("name") or ""), nth)
                if out["code"] is None:
                    # "Set up job", "Post …": the runner's own work, or a name the file does not hold once.
                    out["code_missing"] = {"reason": "not_in_file"}
        except GitHubError as exc:
            out["code_missing"] = {"reason": f"ci_github:{exc.code}", "message": str(exc)}
        await asyncio.wait({log_read}, timeout=max(0.0, LOG_WAIT_S - (time.monotonic() - asked)))
        if log_read.done():
            del self._log_reads[key]
            out["log"], out["log_missing"] = log_read.result()
        else:
            out["log_missing"] = {"reason": "reading"}
        return out

    async def _step_code(self, repo: str, run: dict, job: str, step: str, nth: int) -> dict | None:
        """The step's code in the workflow file at the run's commit; follows one of the repository's own reusable workflows."""
        import yaml  # noqa: PLC0415

        workflows = self._repo_state(repo).get("workflows") or []
        path = next((str(w.get("path") or "") for w in workflows if w.get("id") == run.get("workflow_id")), "")
        sha = str(run.get("head_sha") or "")
        for _ in range(3):  # arch:deterministic — GitHub nests reusable workflows; a file may name itself
            if not sha or not re.fullmatch(r"\.github/workflows/[^/?#]+\.ya?ml", path):
                return None  # dynamic workflows (Dependabot, Pages) have no file
            try:
                text = await self._workflow_at(repo, path, sha)
                found = job_code.find_job(text, job)
                if found is None:
                    return None
                if "uses" not in found:
                    code = job_code.find_step(text, found["steps"], step, nth)
                    if code is None:
                        return None
                    end = code["line"] + code["text"].count("\n")
                    return {**code, "text": redact(code["text"]), "path": path, "sha": sha,
                            "url": f"https://github.com/{repo}/blob/{sha}/{path}#L{code['line']}-L{end}"}
            except (yaml.YAMLError, binascii.Error, ValueError):
                return None
            path, job = found["uses"].removeprefix("./"), found["job"]
        return None

    async def _workflow_at(self, repo: str, path: str, sha: str) -> str:
        key = (repo, path, sha)
        if key not in self._workflow_text:
            data = await self._fetch(f"repos/{repo}/contents/{path}?ref={sha}")
            self._workflow_text[key] = base64.b64decode(str((data or {}).get("content") or "")).decode("utf-8", "replace")
            while len(self._workflow_text) > 32:
                self._workflow_text.popitem(last=False)
        self._workflow_text.move_to_end(key)
        return self._workflow_text[key]

    async def _read_job_log(self, job: dict) -> tuple[dict | None, dict | None]:
        """``(log, why not)`` for a job on one of this computer's WSL runners."""
        slot = next((s for s in (self.local or {}).get("slots") or [] if s.get("name") and s["name"] == job.get("runner")), None)
        if slot is None:
            return None, {"reason": "cloud" if job.get("location") == "cloud" else "other_machine"}
        distro, unit = str(slot.get("distro") or ""), str(slot.get("unit") or "")
        if not distro or not valid_distro(distro) or not job_code.UNIT.match(unit):
            return None, {"reason": "not_readable"}
        try:
            since = int(datetime.fromisoformat(str(job.get("started")).replace("Z", "+00:00")).timestamp())
        except ValueError:
            return None, {"reason": "not_written"}
        try:
            code, text, err = await _run(
                ["wsl", "-d", distro, "--", "python3", "-I", "-", unit, str(since)], stdin=job_code.LOG_SCRIPT, timeout=20,
            )
        except OSError as exc:  # WSL itself is gone
            return None, {"reason": "ci_local:no_output", "message": str(exc)[:300]}
        if "##READ" not in text:
            reason = "timeout" if code == _TIMED_OUT else "no_output"
            return None, {"reason": f"ci_local:{reason}", "message": err.strip()[:300]}
        page = job_code.split_read(text)
        if page is None:
            return None, {"reason": "not_written"}
        log = job_code.parse_log(redact(page[1]))
        return {**log, "written": datetime.fromtimestamp(page[0], UTC).isoformat()}, None

    def summary(self) -> dict:
        """Compact counts for the ``agent_runs_summary`` agent tool."""
        out = []
        snap = self.snapshot()
        installed = {name.lower() for name in self.github_app.record.get("repositories", {})}
        disabled = self.disabled_features()
        for st in snap["repos"]:
            jobs = [j for r in st["live"] for j in r.get("jobs") or []]
            today = st.get("today") or {}
            repeats = st.get("repeats") or {}
            lessons = st.get("lessons") or {}
            items = (repeats.get("items") or [])[:5]
            broken = [c["name"] for c in lessons.get("classes") or [] if c["status"] == "broken"][:5]
            out.append({
                "repo": st["repo"], "runs_active": len(st["live"]),
                "github_app": st["repo"].lower() in installed,
                "controls": {key: st["repo"].lower() not in rows for key, rows in disabled.items()},
                "jobs_running": sum(1 for j in jobs if j.get("status") == "in_progress"),
                "jobs_waiting": sum(1 for j in jobs if j.get("status") in ("queued", "waiting", "pending", "requested")),
                "finished_today": today.get("finished"), "passed_today": today.get("passed"),
                "failed_today": today.get("failed"), "errors": list(st["errors"].values()),
                # Counts only: plain numbers the repository cannot phrase.
                "repeat_failures_count": repeats.get("repeats") or 0,
                "repeat_failures_without_lesson": sum(1 for i in items if not i.get("recorded")),
                "lesson_guards_not_held_count": lessons.get("broken") or 0,
                "lesson_possible_splits": len(lessons.get("splits") or []),
                # CI KPIs, last 7 days against the 7 before (plain numbers; see kpis.py).
                "kpis": _kpi_numbers(st.get("kpis")),
                # Failure lines, step and job names, lesson titles and class names are written by whoever can
                # push to the repository, so they reach the model only inside the prompt guard's untrusted-data
                # envelope, which also marks the turn untrusted (later vault writes then ask for confirmation).
                "repository_text": _repository_text(st["repo"], items, broken),
            })
        slots = (snap["local"] or {}).get("slots") or []
        return {"repos": out, "runner_slots": [
            # No job name here: it is repository-written text, so it travels only in runner_jobs_text.
            {"slot": s.get("slot"), "name": s.get("name"), "repo": s.get("repo"), "active": s.get("active"),
             "busy": bool((s.get("current") or {}).get("job")),
             # From an earlier read that this one could not repeat (local_unread).
             "not_current": bool(s.get("stale"))}
            for s in slots
        ], "runner_jobs_text": _runner_jobs_text(slots), "runner_reads_failed": [
            {"distro": u["distro"], "reason": u["reason"], "last_read": u["last_read"], "kept": u["kept"]}
            for u in snap["local_unread"]
        ]}

