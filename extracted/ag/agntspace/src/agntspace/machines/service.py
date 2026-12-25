"""The hub's side of Machines: who joined, what they report, what they run.

Two tables on automation.db (a machine polls every ~25 s and streams job
output, the same write pattern as ``agent_workers``):

- ``machines`` — one row per joined machine, keyed by the access token it
  joined with. Removing a machine revokes that token.
- ``machine_jobs`` — one row per unit of work sent to a machine: who asked,
  the literal payload, the output, the exit code. Kinds are a CLOSED set
  (``JOB_KINDS``); the machine refuses anything else.

The machine never reads the vault and this service never writes it.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import aiosqlite

from agntspace.agent_runs.form import clean_form
from agntspace.agent_runs.gpu import clean_gpus, gpu_brief

log = logging.getLogger(__name__)

JOB_KINDS: frozenset[str] = frozenset({"command", "inference", "runner_install", "runner_remove"})  # arch:deterministic — the protocol's closed vocabulary; the machine refuses any other kind
_ACTIVE = ("queued", "sent", "running")  # arch:deterministic — job lifecycle states that count as open
_FINAL = frozenset({"succeeded", "failed", "cancelled", "lost"})  # arch:deterministic — job lifecycle states

_DEFAULTS: dict[str, Any] = {  # arch:deterministic — engine fallbacks for a missing YAML; machines.yaml is the strategy
    "offline_after_seconds": 90,
    "poll_wait_seconds": 25,
    "output_max_bytes": 262144,
    "command_timeout_seconds": 1800,
    "jobs_shown": 20,
}

_SCHEMA = (  # arch:deterministic — the tables' DDL
    """
    CREATE TABLE IF NOT EXISTS machines (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        token_id TEXT NOT NULL UNIQUE,
        platform TEXT NOT NULL DEFAULT '',
        arch TEXT NOT NULL DEFAULT '',
        hostname TEXT NOT NULL DEFAULT '',
        os_version TEXT NOT NULL DEFAULT '',
        agent_version TEXT NOT NULL DEFAULT '',
        cpu_percent REAL,
        memory_used INTEGER,
        memory_total INTEGER,
        cpu_count INTEGER,
        runners_json TEXT NOT NULL DEFAULT '[]',
        joined_at TEXT NOT NULL,
        last_seen_at TEXT NOT NULL,
        inference_json TEXT NOT NULL DEFAULT '{}',
        wsl_json TEXT NOT NULL DEFAULT '{}',
        gpus_json TEXT NOT NULL DEFAULT '[]',
        form TEXT NOT NULL DEFAULT '',
        removed_at TEXT DEFAULT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS machine_jobs (
        id TEXT PRIMARY KEY,
        machine_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        payload_json TEXT NOT NULL DEFAULT '{}',
        summary TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'queued',
        requested_by TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        sent_at TEXT DEFAULT NULL,
        started_at TEXT DEFAULT NULL,
        finished_at TEXT DEFAULT NULL,
        exit_code INTEGER DEFAULT NULL,
        output TEXT NOT NULL DEFAULT '',
        output_truncated INTEGER NOT NULL DEFAULT 0,
        error TEXT NOT NULL DEFAULT '',
        cancel_requested INTEGER NOT NULL DEFAULT 0
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_machine_jobs_machine ON machine_jobs(machine_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_machine_jobs_status ON machine_jobs(status)",
    # A machine joined through Nearby on a channel: the hub opens the
    # connection to it (machines/channel.py). Keyed by the machine's token,
    # which exists before the machine's first hello creates its row.
    """
    CREATE TABLE IF NOT EXISTS machine_channels (
        token_id TEXT PRIMARY KEY,
        address TEXT NOT NULL,
        port INTEGER NOT NULL,
        cert_pem TEXT NOT NULL,
        install_id TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        last_connected_at TEXT DEFAULT NULL,
        connected INTEGER NOT NULL DEFAULT 0,
        last_error TEXT NOT NULL DEFAULT '',
        last_reason TEXT NOT NULL DEFAULT ''
    )
    """,
)


_RUNNER_STATES = frozenset({"running", "restarting", "stopped"})  # arch:deterministic — RunnerSupervisor.status()'s vocabulary


def clean_runners(raw: Any) -> list[dict[str, Any]]:
    """A machine's runner report in the ONE shape the hub stores and every
    reader (the page, the repos view, the agent tool) can rely on. Anything
    that is not a runner record is dropped, so one malformed or hostile
    heartbeat cannot break the owner's views (Vercel security review, PR #188)."""
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw[:50]:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        labels = item.get("labels")
        restarts = item.get("restarts")
        last_exit = item.get("last_exit")
        state = item.get("state")
        out.append({
            "name": name.strip()[:64],
            "repo": item["repo"][:140] if isinstance(item.get("repo"), str) else "",
            "labels": [x[:40] for x in labels if isinstance(x, str)][:20] if isinstance(labels, list) else [],
            "state": state if state in _RUNNER_STATES else "stopped",
            "restarts": restarts if isinstance(restarts, int) and not isinstance(restarts, bool) else 0,
            "last_exit": last_exit if isinstance(last_exit, int) and not isinstance(last_exit, bool) else None,
            "version": item["version"][:20] if isinstance(item.get("version"), str) else "",
            "where": "wsl" if item.get("where") == "wsl" else "native",
            "distro": item["distro"][:64] if isinstance(item.get("distro"), str) and _DISTRO_RE.match(item["distro"]) else "",
        })
    return out


_DISTRO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")  # arch:deterministic — a WSL distribution name's syntax


def clean_wsl(raw: Any) -> dict[str, Any]:
    """The WSL distributions a Windows machine reports (``{}`` for none)."""
    if not isinstance(raw, dict):
        return {}
    distros = [d for d in raw.get("distros") or [] if isinstance(d, str) and _DISTRO_RE.match(d)][:20]
    if not distros:
        return {}
    default = raw.get("default") if raw.get("default") in distros else distros[0]
    return {"distros": distros, "default": default}


def clean_inference(raw: Any) -> dict[str, Any]:
    """Bounded loopback-only inference inventory reported by a paired machine."""
    if not isinstance(raw, dict) or raw.get("schema_version") != 1:
        return {}
    provider = str(raw.get("provider") or "").strip().lower()
    endpoint = str(raw.get("endpoint") or "").strip().lower()
    if provider != "ollama" or endpoint != "127.0.0.1:11434":
        return {}
    models = raw.get("models")
    names = sorted({str(item).strip()[:160] for item in models or [] if isinstance(item, str) and str(item).strip()})[:100]
    return {
        "schema_version": 1,
        "provider": provider,
        "endpoint": endpoint,
        "models": names,
        "observed_at": str(raw.get("observed_at") or "")[:40],
        "error": str(raw.get("error") or "")[:200],
    }


def _now() -> datetime:
    return datetime.now(UTC)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def _parse(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


class MachineNotFound(LookupError):
    """No live machine with that id."""


class JobNotFound(LookupError):
    """No job with that id (for that machine)."""


def _connection(channel: dict[str, Any] | None) -> dict[str, Any]:
    """How a machine and its hub reach each other, for the Machines page."""
    if channel is None:
        return {"transport": "https"}
    out = {"transport": "channel", "address": channel["address"], "port": channel["port"],
           "connected": channel["connected"], "last_connected_at": channel["last_connected_at"],
           "last_error": channel["last_error"]}
    if not channel["connected"] and channel["last_error"]:
        # A failure row for the catalog (Rule 26): the route annotates it.
        out["reason"] = f"machine_channel:{channel.get('last_reason') or 'error'}"
    return out


class MachineService:
    """Registry + job queue. Every method is safe to call from any process:
    the state is the database, not this object."""

    def __init__(self, db: aiosqlite.Connection, *, config: dict[str, Any] | None = None, activity_logger: Any = None) -> None:
        self._db = db
        self._activity = activity_logger
        cfg = dict(_DEFAULTS)
        for key, value in (config or {}).items():
            if key in _DEFAULTS and isinstance(value, (int, float)) and value > 0:
                cfg[key] = int(value)
        self.config = cfg
        self._lock = asyncio.Lock()
        # Short-lived secrets a job carries (a GitHub registration or removal
        # token, valid one hour): held in THIS process's memory until the
        # machine collects the job, never written to the database (Rule 7).
        # A hub restart in between loses them; the job then fails and says so.
        self._secrets: dict[str, dict[str, str]] = {}

    async def init_schema(self) -> None:
        for stmt in _SCHEMA:
            await self._db.execute(stmt)
        for column in ("inference_json", "wsl_json"):
            try:
                await self._db.execute(f"ALTER TABLE machines ADD COLUMN {column} TEXT NOT NULL DEFAULT '{{}}'")
            except Exception:  # noqa: BLE001 — the column already exists
                pass
        try:
            await self._db.execute("ALTER TABLE machines ADD COLUMN gpus_json TEXT NOT NULL DEFAULT '[]'")
        except Exception:  # noqa: BLE001 — the column already exists
            pass
        try:
            await self._db.execute("ALTER TABLE machines ADD COLUMN form TEXT NOT NULL DEFAULT ''")
        except Exception:  # noqa: BLE001 — the column already exists
            pass
        await self._db.commit()

    # ── registry ────────────────────────────────────────────────────
    async def register(self, token_id: str, info: dict[str, Any]) -> dict[str, Any]:
        """The machine's first call after joining (and after every restart):
        create its row, or refresh what it says about itself."""
        now = _iso(_now())
        name = str(info.get("name") or info.get("hostname") or "machine").strip()[:60] or "machine"
        fields = {
            "platform": str(info.get("platform") or "")[:20],
            "arch": str(info.get("arch") or "")[:20],
            "hostname": str(info.get("hostname") or "")[:120],
            "os_version": str(info.get("os_version") or "")[:120],
            "agent_version": str(info.get("agent_version") or "")[:40],
        }
        async with self._lock:
            cur = await self._db.execute("SELECT id, removed_at FROM machines WHERE token_id = ?", (token_id,))
            row = await cur.fetchone()
            if row is not None and row[1]:
                raise MachineNotFound("this machine was removed from the hub; join it again with a new code")
            if row is None:
                machine_id = secrets.token_hex(8)
                await self._db.execute(
                    "INSERT INTO machines (id, name, token_id, platform, arch, hostname, os_version, agent_version, joined_at, last_seen_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (machine_id, name, token_id, fields["platform"], fields["arch"], fields["hostname"], fields["os_version"], fields["agent_version"], now, now),
                )
                joined = True
            else:
                machine_id = row[0]
                await self._db.execute(
                    "UPDATE machines SET platform = ?, arch = ?, hostname = ?, os_version = ?, agent_version = ?, last_seen_at = ? WHERE id = ?",
                    (fields["platform"], fields["arch"], fields["hostname"], fields["os_version"], fields["agent_version"], now, machine_id),
                )
                joined = False
            await self._db.commit()
        if joined:
            self._emit("machine_joined", f"A machine joined: {name} ({fields['platform']} {fields['arch']})",
                       {"machine_id": machine_id, "name": name, **fields}, importance="high")
        return await self.get(machine_id)

    async def machine_for_token(self, token_id: str) -> dict[str, Any] | None:
        cur = await self._db.execute("SELECT id FROM machines WHERE token_id = ? AND removed_at IS NULL", (token_id,))
        row = await cur.fetchone()
        return await self.get(row[0]) if row else None

    async def get(self, machine_id: str) -> dict[str, Any]:
        cur = await self._db.execute(
            "SELECT id, name, token_id, platform, arch, hostname, os_version, agent_version, cpu_percent, memory_used, memory_total, "
            "cpu_count, runners_json, joined_at, last_seen_at, inference_json, wsl_json, gpus_json, form FROM machines WHERE id = ? AND removed_at IS NULL",
            (machine_id,),
        )
        row = await cur.fetchone()
        if row is None:
            raise MachineNotFound(machine_id)
        return self._machine_dict(row)

    def _machine_dict(self, row: Any) -> dict[str, Any]:
        last_seen = _parse(row[14])
        online = bool(last_seen and (_now() - last_seen) <= timedelta(seconds=self.config["offline_after_seconds"]))
        try:
            runners = clean_runners(json.loads(row[12] or "[]"))
        except ValueError:
            runners = []
        try:
            inference = clean_inference(json.loads(row[15] or "{}"))
        except ValueError:
            inference = {}
        try:
            wsl = clean_wsl(json.loads(row[16] or "{}")) if len(row) > 16 else {}
        except ValueError:
            wsl = {}
        try:
            gpus = clean_gpus(json.loads(row[17] or "[]")) if len(row) > 17 else []
        except ValueError:
            gpus = []
        return {
            "id": row[0], "name": row[1], "token_id": row[2], "platform": row[3], "arch": row[4], "hostname": row[5],
            "os_version": row[6], "agent_version": row[7], "cpu_percent": row[8], "memory_used": row[9],
            "memory_total": row[10], "cpu_count": row[11], "runners": runners,
            "joined_at": row[13], "last_seen_at": row[14], "online": online,
            "inference": inference,
            "wsl": wsl,
            "gpus": gpus,
            "form": clean_form(row[18]) if len(row) > 18 else "",
        }

    async def list_machines(self) -> dict[str, Any]:
        cur = await self._db.execute(
            "SELECT id, name, token_id, platform, arch, hostname, os_version, agent_version, cpu_percent, memory_used, memory_total, "
            "cpu_count, runners_json, joined_at, last_seen_at, inference_json, wsl_json, gpus_json, form FROM machines WHERE removed_at IS NULL ORDER BY name COLLATE NOCASE",
        )
        rows = await cur.fetchall()
        machines = [self._machine_dict(r) for r in rows]
        active = await self._active_counts()
        channels = {e["token_id"]: e for e in await self.channel_endpoints(include_cert=False)}
        for m in machines:
            m["active_jobs"] = active.get(m["id"], 0)
            m["connection"] = _connection(channels.get(m["token_id"]))
        # bounded by domain — the machines one owner joined; never paginated
        return {"machines": machines, "total": len(machines), "online": sum(1 for m in machines if m["online"])}

    async def _active_counts(self) -> dict[str, int]:
        cur = await self._db.execute(
            f"SELECT machine_id, COUNT(*) FROM machine_jobs WHERE status IN ({','.join('?' * len(_ACTIVE))}) GROUP BY machine_id",
            _ACTIVE,
        )
        return {r[0]: int(r[1]) for r in await cur.fetchall()}

    async def rename(self, machine_id: str, name: str) -> dict[str, Any]:
        clean = str(name or "").strip()[:60]
        if not clean:
            raise ValueError("a machine needs a name")
        await self.get(machine_id)
        await self._db.execute("UPDATE machines SET name = ? WHERE id = ?", (clean, machine_id))
        await self._db.commit()
        return await self.get(machine_id)

    async def remove(self, machine_id: str) -> dict[str, Any]:
        """Forget a machine: mark it removed, cancel its open jobs. The caller
        revokes its token (the route holds the access service)."""
        machine = await self.get(machine_id)
        now = _iso(_now())
        await self._db.execute("UPDATE machines SET removed_at = ? WHERE id = ?", (now, machine_id))
        await self._db.execute("DELETE FROM machine_channels WHERE token_id = ?", (machine["token_id"],))
        await self._db.execute(
            f"UPDATE machine_jobs SET status = 'cancelled', finished_at = ?, error = 'the machine was removed' "
            f"WHERE machine_id = ? AND status IN ({','.join('?' * len(_ACTIVE))})",
            (now, machine_id, *_ACTIVE),
        )
        await self._db.commit()
        return machine

    # ── channels (the hub opens the connection) ─────────────────────
    async def add_channel_endpoint(self, token_id: str, *, address: str, port: int, cert_pem: str, install_id: str = "") -> None:
        await self._db.execute(
            "INSERT INTO machine_channels (token_id, address, port, cert_pem, install_id, created_at) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(token_id) DO UPDATE SET address = excluded.address, port = excluded.port, cert_pem = excluded.cert_pem, "
            "install_id = excluded.install_id",
            (token_id, address[:64], int(port), cert_pem, install_id[:64], _iso(_now())),
        )
        await self._db.commit()

    async def channel_endpoints(self, *, include_cert: bool = True) -> list[dict[str, Any]]:
        """Every machine the hub dials, minus removed ones."""
        cur = await self._db.execute(
            "SELECT c.token_id, c.address, c.port, c.cert_pem, c.install_id, c.last_connected_at, c.connected, c.last_error, c.last_reason "
            "FROM machine_channels c LEFT JOIN machines m ON m.token_id = c.token_id WHERE m.removed_at IS NULL"
        )
        out = []
        for row in await cur.fetchall():
            item = {"token_id": row[0], "address": row[1], "port": int(row[2]), "install_id": row[4],
                    "last_connected_at": row[5], "connected": bool(row[6]), "last_error": row[7], "last_reason": row[8]}
            if include_cert:
                item["cert_pem"] = row[3]
            out.append(item)
        # bounded by domain — the machines one owner joined; never paginated
        return out

    async def note_channel(self, token_id: str, *, connected: bool = False, error: str = "", reason: str = "", address: str = "") -> None:
        """What the dialler learned: connected now, the reason it is not, or a new address."""
        if address:
            await self._db.execute("UPDATE machine_channels SET address = ? WHERE token_id = ?", (address[:64], token_id))
        elif connected:
            await self._db.execute(
                "UPDATE machine_channels SET connected = 1, last_error = '', last_reason = '', last_connected_at = ? WHERE token_id = ?",
                (_iso(_now()), token_id),
            )
        else:
            await self._db.execute("UPDATE machine_channels SET connected = 0, last_error = ?, last_reason = ? WHERE token_id = ?",
                                   (error[:300], (reason or "error")[:40], token_id))
        await self._db.commit()

    async def heartbeat(self, machine_id: str, report: dict[str, Any]) -> None:
        def _num(key: str, cast: Any) -> Any:
            value = report.get(key)
            try:
                return cast(value) if value is not None else None
            except (TypeError, ValueError):
                return None

        runners = report.get("runners")
        runners_json = json.dumps(clean_runners(runners)) if isinstance(runners, list) else None
        inference = report.get("inference")
        inference_json = json.dumps(clean_inference(inference)) if isinstance(inference, dict) else None
        wsl = report.get("wsl")
        wsl_json = json.dumps(clean_wsl(wsl)) if isinstance(wsl, dict) else None
        gpus = report.get("gpus")
        gpus_json = json.dumps(clean_gpus(gpus)) if isinstance(gpus, list) else None
        await self._db.execute(
            "UPDATE machines SET last_seen_at = ?, cpu_percent = COALESCE(?, cpu_percent), memory_used = COALESCE(?, memory_used), "
            "memory_total = COALESCE(?, memory_total), cpu_count = COALESCE(?, cpu_count), runners_json = COALESCE(?, runners_json), "
            "inference_json = COALESCE(?, inference_json), wsl_json = COALESCE(?, wsl_json), "
            "gpus_json = COALESCE(?, gpus_json), form = COALESCE(NULLIF(?, ''), form) "
            "WHERE id = ? AND removed_at IS NULL",
            (_iso(_now()), _num("cpu_percent", float), _num("memory_used", int), _num("memory_total", int),
             _num("cpu_count", int), runners_json, inference_json, wsl_json, gpus_json, clean_form(report.get("form")), machine_id),
        )
        await self._db.commit()

    # ── jobs ────────────────────────────────────────────────────────
    async def enqueue(
        self, machine_id: str, kind: str, payload: dict[str, Any], *, summary: str, requested_by: str = "",
        secret: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        if kind not in JOB_KINDS:
            raise ValueError(f"unknown job kind {kind!r}")
        machine = await self.get(machine_id)
        job_id = secrets.token_hex(8)
        if secret:
            self._secrets[job_id] = dict(secret)
            payload = {**payload, "needs_secret": sorted(secret)}
        await self._db.execute(
            "INSERT INTO machine_jobs (id, machine_id, kind, payload_json, summary, requested_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (job_id, machine_id, kind, json.dumps(payload), summary[:300], requested_by[:80], _iso(_now())),
        )
        await self._db.commit()
        self._emit("machine_job_queued", f"Sent to {machine['name']}: {summary[:120]}",
                   {"job_id": job_id, "machine_id": machine_id, "machine": machine["name"], "kind": kind, "summary": summary[:300]},
                   importance="medium")
        return await self.get_job(job_id)

    async def poll(self, machine_id: str, *, wait_seconds: float | None = None, step: float = 1.0) -> dict[str, Any]:
        """Hand the machine its queued jobs (marking them sent) and the ids of
        running jobs it should stop. Waits up to ``wait_seconds`` while there
        is nothing to say. Reads the database each step, so a job queued by
        any process is picked up."""
        wait = self.config["poll_wait_seconds"] if wait_seconds is None else max(0.0, float(wait_seconds))
        deadline = asyncio.get_running_loop().time() + wait
        while True:
            jobs, cancels = await self._take_work(machine_id)
            if jobs or cancels or asyncio.get_running_loop().time() >= deadline:
                return {"jobs": jobs, "cancel": cancels, "config": {"command_timeout_seconds": self.config["command_timeout_seconds"],
                                                                     "output_max_bytes": self.config["output_max_bytes"]}}
            await asyncio.sleep(step)

    async def _take_work(self, machine_id: str) -> tuple[list[dict[str, Any]], list[str]]:
        async with self._lock:
            cur = await self._db.execute(
                "SELECT id, kind, payload_json FROM machine_jobs WHERE machine_id = ? AND status = 'queued' ORDER BY created_at",
                (machine_id,),
            )
            queued = await cur.fetchall()
            jobs: list[dict[str, Any]] = []
            now = _iso(_now())
            for job_id, kind, payload_json in queued:
                try:
                    payload = json.loads(payload_json or "{}")
                except ValueError:
                    payload = {}
                needed = payload.pop("needs_secret", None)
                if needed:
                    secret = self._secrets.pop(job_id, None)
                    if secret is None:
                        await self._db.execute(
                            "UPDATE machine_jobs SET status = 'failed', finished_at = ?, error = ? WHERE id = ?",
                            (now, "the hub restarted before the machine collected this job, so its one-time secret is gone; run it again", job_id),
                        )
                        continue
                    payload.update(secret)
                jobs.append({"id": job_id, "kind": kind, "payload": payload})
                await self._db.execute("UPDATE machine_jobs SET status = 'sent', sent_at = ? WHERE id = ? AND status = 'queued'", (now, job_id))
            cur = await self._db.execute(
                "SELECT id FROM machine_jobs WHERE machine_id = ? AND cancel_requested = 1 AND status IN ('sent', 'running')",
                (machine_id,),
            )
            cancels = [r[0] for r in await cur.fetchall()]
            if queued:
                await self._db.commit()
        return jobs, cancels

    async def append_output(self, machine_id: str, job_id: str, chunk: str) -> dict[str, Any]:
        """Running output from the machine; the first call marks the job running."""
        job = await self._job_row(job_id, machine_id)
        if job["status"] in _FINAL:
            return {"status": job["status"], "cancel": False}
        limit = self.config["output_max_bytes"]
        current = job["output"]
        text = str(chunk or "")
        truncated = job["output_truncated"]
        room = limit - len(current.encode("utf-8", "replace"))
        if room <= 0:
            text, truncated = "", 1
        elif len(text.encode("utf-8", "replace")) > room:
            text = text.encode("utf-8", "replace")[:room].decode("utf-8", "ignore")
            truncated = 1
        now = _iso(_now())
        await self._db.execute(
            "UPDATE machine_jobs SET output = output || ?, output_truncated = ?, status = 'running', started_at = COALESCE(started_at, ?) "
            "WHERE id = ? AND status IN ('sent', 'running')",
            (text, truncated, now, job_id),
        )
        await self._db.commit()
        return {"status": "running", "cancel": bool(job["cancel_requested"])}

    async def finish(self, machine_id: str, job_id: str, *, status: str, exit_code: int | None = None, error: str = "") -> dict[str, Any]:
        if status not in ("succeeded", "failed", "cancelled"):
            raise ValueError(f"a machine cannot finish a job as {status!r}")
        job = await self._job_row(job_id, machine_id)
        if job["status"] in _FINAL:
            return await self.get_job(job_id)
        now = _iso(_now())
        await self._db.execute(
            "UPDATE machine_jobs SET status = ?, exit_code = ?, error = ?, finished_at = ?, started_at = COALESCE(started_at, ?) WHERE id = ?",
            (status, exit_code, str(error or "")[:2000], now, now, job_id),
        )
        await self._db.commit()
        done = await self.get_job(job_id)
        machine_name = await self._machine_name(machine_id)
        verb = {"succeeded": "finished", "failed": "failed", "cancelled": "was stopped"}[status]
        self._emit("machine_job_finished", f"{machine_name}: {done['summary'][:100]} {verb}" + (f" (exit {exit_code})" if exit_code is not None else ""),
                   {"job_id": job_id, "machine_id": machine_id, "machine": machine_name, "kind": done["kind"], "status": status,
                    "exit_code": exit_code, "error": done["error"][:300]},
                   importance="medium" if status == "succeeded" else "high")
        return done

    async def cancel(self, job_id: str) -> dict[str, Any]:
        """Stop a job: a queued one is cancelled here; a sent or running one is
        flagged, and the machine stops it on its next poll or output call."""
        job = await self.get_job(job_id)
        now = _iso(_now())
        if job["status"] == "queued":
            await self._db.execute("UPDATE machine_jobs SET status = 'cancelled', finished_at = ?, error = 'cancelled before it started' WHERE id = ?", (now, job_id))
        elif job["status"] == "lost":
            await self._db.execute("UPDATE machine_jobs SET status = 'cancelled', finished_at = ?, error = 'cancelled while its machine was offline' WHERE id = ?", (now, job_id))
        elif job["status"] in ("sent", "running"):
            await self._db.execute("UPDATE machine_jobs SET cancel_requested = 1 WHERE id = ?", (job_id,))
        else:
            return job
        await self._db.commit()
        return await self.get_job(job_id)

    async def _job_row(self, job_id: str, machine_id: str) -> dict[str, Any]:
        cur = await self._db.execute(
            "SELECT status, output, output_truncated, cancel_requested FROM machine_jobs WHERE id = ? AND machine_id = ?",
            (job_id, machine_id),
        )
        row = await cur.fetchone()
        if row is None:
            raise JobNotFound(job_id)
        return {"status": row[0], "output": row[1] or "", "output_truncated": int(row[2] or 0), "cancel_requested": int(row[3] or 0)}

    async def _machine_name(self, machine_id: str) -> str:
        cur = await self._db.execute("SELECT name FROM machines WHERE id = ?", (machine_id,))
        row = await cur.fetchone()
        return row[0] if row else machine_id

    _JOB_COLUMNS = ("id, machine_id, kind, payload_json, summary, status, requested_by, created_at, sent_at, started_at, "
                    "finished_at, exit_code, output, output_truncated, error, cancel_requested")

    def _job_dict(self, row: Any) -> dict[str, Any]:
        try:
            payload = json.loads(row[3] or "{}")
        except ValueError:
            payload = {}
        return {
            "id": row[0], "machine_id": row[1], "kind": row[2], "payload": payload, "summary": row[4], "status": row[5],
            "requested_by": row[6], "created_at": row[7], "sent_at": row[8], "started_at": row[9], "finished_at": row[10],
            "exit_code": row[11], "output": row[12] or "", "output_truncated": bool(row[13]), "error": row[14] or "",
            "cancel_requested": bool(row[15]),
        }

    async def _mark_lost(self, jobs: list[dict[str, Any]]) -> None:
        """An unfinished job whose machine has gone offline reads ``lost``.
        Not stored: the machine may come back and finish it."""
        ids = {j["machine_id"] for j in jobs if j["status"] in ("sent", "running")}
        if not ids:
            return
        cur = await self._db.execute(
            f"SELECT id, last_seen_at FROM machines WHERE id IN ({','.join('?' * len(ids))})", tuple(ids),
        )
        limit = timedelta(seconds=self.config["offline_after_seconds"])
        silent = {r[0] for r in await cur.fetchall() if not _parse(r[1]) or (_now() - _parse(r[1])) > limit}
        for job in jobs:
            if job["status"] in ("sent", "running") and job["machine_id"] in silent:
                job["status"] = "lost"

    async def get_job(self, job_id: str) -> dict[str, Any]:
        cur = await self._db.execute(f"SELECT {self._JOB_COLUMNS} FROM machine_jobs WHERE id = ?", (job_id,))
        row = await cur.fetchone()
        if row is None:
            raise JobNotFound(job_id)
        job = self._job_dict(row)
        await self._mark_lost([job])
        return job

    async def wait_for_job(
        self, job_id: str, *, timeout_seconds: float = 300.0, poll_seconds: float = 0.1,
    ) -> dict[str, Any]:
        """Wait for one paired-machine result without holding a DB transaction."""
        deadline = asyncio.get_running_loop().time() + max(0.1, timeout_seconds)
        while True:
            job = await self.get_job(job_id)
            if job["status"] in _FINAL:
                return job
            if asyncio.get_running_loop().time() >= deadline:
                await self.cancel(job_id)
                raise TimeoutError(f"machine job {job_id} did not finish in time")
            await asyncio.sleep(max(0.02, poll_seconds))

    async def list_jobs(self, machine_id: str, *, limit: int | None = None) -> dict[str, Any]:
        await self.get(machine_id)
        n = max(1, min(200, int(limit or self.config["jobs_shown"])))
        cur = await self._db.execute("SELECT COUNT(*) FROM machine_jobs WHERE machine_id = ?", (machine_id,))
        total = int((await cur.fetchone())[0])
        cur = await self._db.execute(
            f"SELECT {self._JOB_COLUMNS} FROM machine_jobs WHERE machine_id = ? ORDER BY created_at DESC LIMIT ?",
            (machine_id, n),
        )
        jobs = [self._job_dict(r) for r in await cur.fetchall()]
        await self._mark_lost(jobs)
        for job in jobs:
            job["output"] = job["output"][-2000:]  # the list shows a tail; GET /jobs/{id} has it all
        return {"jobs": jobs, "total": total, "has_more": total > len(jobs)}

    # ── summary (the agent tool and the page share it, Rule 25) ─────
    async def summary(self, runner_jobs: Callable[[list[dict[str, Any]]], list[dict[str, Any]]] | None = None) -> dict[str, Any]:
        """The machines for the agent. ``runner_jobs`` (CiSource.machine_runners)
        adds ``busy`` per runner: True while GitHub reports a job on it, False
        when that repository's jobs are read and it holds none, None when not
        known. The job's name is repository-written text and is left out."""
        listing = await self.list_machines()
        machines = []
        for m in listing["machines"]:
            runners = runner_jobs(m["runners"]) if runner_jobs is not None else m["runners"]
            machines.append({
                "name": m["name"], "online": m["online"], "platform": m["platform"], "arch": m["arch"], "form": m["form"],
                "cpu_percent": m["cpu_percent"], "memory_used": m["memory_used"], "memory_total": m["memory_total"],
                "last_seen_at": m["last_seen_at"], "active_jobs": m["active_jobs"],
                "runners": [
                    {"name": r.get("name"), "repo": r.get("repo"), "state": r.get("state"),
                     "busy": True if r.get("current") else False if r.get("jobs_read") else None}
                    for r in runners
                ],
                "inference": m["inference"],
                "gpus": gpu_brief(m["gpus"]),
            })
        return {"total": listing["total"], "online": listing["online"], "machines": machines}

    # ── activity (Rule 13) ──────────────────────────────────────────
    def _emit(self, action: str, summary: str, details: dict[str, Any], *, importance: str = "medium") -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(category="machines", action=action, summary=summary, details=details, importance=importance)
        except Exception:  # noqa: BLE001 — an audit row must never break the job path
            log.debug("machines activity event failed: %s", action, exc_info=True)
