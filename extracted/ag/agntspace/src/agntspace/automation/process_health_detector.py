"""Process-health detector — wedged siblings + stalled queue (D3, 2026-07-20).

The multiplexer already respawns DEAD children (process exit → respawn).
What nothing watched was the *wedged-but-alive* class — the 2026-07-14
SQLITE_BUSY_SNAPSHOT incident: pid up, event loop dead, 13 minutes of
outage with zero alerts — and its Rule-10 shadow: eligible work-queue jobs
sitting undrained for hours because the worker that should drain them is
wedged or gone (audit measured 2.3h, zero alerts).

Two read-only probes per run, both DB-side (Rule 20):

  1. **Stale registry rows** — a process whose heartbeat row is present
     but past the staleness threshold is wedged (a cleanly-exited process
     unregisters; a crashed one is respawned by the multiplexer and
     re-registers; only a wedged one keeps a rotting row).
  2. **Stalled eligible queue** — ``WorkQueue.oldest_untouched_eligible_
     seconds()``: a healthy drain loop attempts eligible jobs (bumping
     ``updated_at``); this number growing past the threshold means the
     Rule-10 guarantee is silently broken.

Findings emit HIGH-importance activity events — the existing
``important_event`` outreach chain (D2+H2) delivers them to the user's
channels. Per-finding re-alert cooldown keeps a persistent wedge from
spamming every 15-minute tick. Strategy (thresholds, cadence, cooldown)
lives in ``_meta/process-health-detect/config/detect.yaml`` (Rule 12);
the detector is pure engine.

Interface matches the heartbeat's detector loop: ``enabled``,
``cadence_hours``, ``async detect_and_propose()``.
"""

from __future__ import annotations

import logging
import time
from typing import Any

log = logging.getLogger(__name__)

_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — degraded-mode mirror of detect.yaml
    "enabled": True,
    "cadence_hours": 0.25,          # every heartbeat tick — health is time-sensitive
    "stale_process_seconds": 120,   # registry STALE_THRESHOLD is 30s; 120 = definitely wedged
    "stale_queue_minutes": 45,      # eligible + untouched this long = drain loop broken
    "realert_minutes": 240,         # per-finding cooldown so a wedge alerts, not spams
    "boot_grace_minutes": 10,       # rows registered this recently may still be warming
}


def _pid_alive(pid: int) -> bool | None:
    """Is *pid* running? None = unknowable.

    Live-probe finding (2026-07-20): stale registry rows come in TWO
    flavors — a genuinely wedged process (pid alive, loop dead) and a
    LEFTOVER row from a hard-killed prior process (taskkill runs no
    unregister; the multiplexer already respawned it under a new pid).
    Alerting on a leftover would nag about a process that is fine, every
    realert window, until the next boot's sweep. The pid check is the
    discriminator. It answered None without psutil until 2026-09-08; the
    shared, dependency-free ``infra.pids.pid_alive`` answers on every
    platform now (the process lock needs the same fact).
    """
    from agntspace.infra.pids import pid_alive

    return pid_alive(pid)

class ProcessHealthDetector:
    """Construct once at boot, injected into the heartbeat detector loop."""

    def __init__(
        self,
        skill_loader: Any = None,
        *,
        activity: Any = None,
        work_queue: Any = None,
        registry_db: Any = None,
    ) -> None:
        self._skill_loader = skill_loader
        self._activity = activity
        self._work_queue = work_queue
        self._registry_db = registry_db
        # finding-key → monotonic ts of last alert (in-memory; a restart
        # re-alerting a still-live wedge is correct, not a bug).
        self._last_alert: dict[str, float] = {}

    # ── config ────────────────────────────────────────────────────

    def _config(self) -> dict[str, Any]:
        cfg = dict(_FALLBACK_CONFIG)
        loader = self._skill_loader
        if loader is None or not hasattr(loader, "load_skill_config_file"):
            return cfg
        try:
            raw = loader.load_skill_config_file(
                "process-health-detect", "detect.yaml",
            )
        except Exception:
            return cfg
        if isinstance(raw, dict):
            for key, want in (
                ("enabled", bool),
                ("cadence_hours", (int, float)),
                ("stale_process_seconds", (int, float)),
                ("stale_queue_minutes", (int, float)),
                ("realert_minutes", (int, float)),
                ("boot_grace_minutes", (int, float)),
            ):
                val = raw.get(key)
                if isinstance(val, want) and not (
                    want is not bool and isinstance(val, bool)
                ):
                    cfg[key] = val
        return cfg

    @property
    def enabled(self) -> bool:
        return bool(self._config().get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config().get("cadence_hours", 0.25))

    # ── detection ─────────────────────────────────────────────────

    @staticmethod
    def _registered_age_seconds(record: Any) -> float | None:
        """Seconds since the row registered; None when unparseable."""
        raw = getattr(record, "registered_at", None) or getattr(
            record, "started_at", None,
        )
        if not raw:
            return None
        try:
            from datetime import UTC, datetime

            dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            return max(0.0, (datetime.now(UTC) - dt).total_seconds())
        except (ValueError, TypeError):
            return None

    def _should_alert(self, key: str, realert_minutes: float) -> bool:
        now = time.monotonic()
        last = self._last_alert.get(key)
        if last is not None and (now - last) < realert_minutes * 60:
            return False
        self._last_alert[key] = now
        return True

    def _emit(self, action: str, summary: str, details: dict[str, Any]) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                "system", action, summary, details, importance="high",
            )
        except Exception:
            log.debug("process-health alert emit failed", exc_info=True)

    async def detect_and_propose(self) -> dict[str, Any]:
        """One probe pass. Returns Rule-20-honest counters; never raises."""
        cfg = self._config()
        alerts = 0

        # 1 — wedged processes: registry rows present but long past stale.
        if self._registry_db is not None:
            try:
                from agntspace.infra.process_registry import list_all

                rows = await list_all(
                    self._registry_db,
                    stale_threshold_seconds=float(cfg["stale_process_seconds"]),
                )
                grace_s = float(cfg["boot_grace_minutes"]) * 60
                for r in rows:
                    if getattr(r, "alive", True):
                        continue
                    kind = getattr(r, "kind", "?")
                    pid = getattr(r, "pid", 0)
                    # Boot grace: a freshly-registered process may not have
                    # started beating yet (long graph-build warmups) — a
                    # stale-looking young row is booting, not wedged.
                    if self._registered_age_seconds(r) is not None and (
                        self._registered_age_seconds(r) < grace_s
                    ):
                        continue
                    # Wedged requires the pid to STILL be running — a stale
                    # row whose pid is gone is a hard-kill leftover (the
                    # multiplexer already respawned under a new pid). None
                    # (no psutil) → can't discriminate → no alert.
                    if _pid_alive(int(pid or 0)) is not True:
                        continue
                    if not self._should_alert(
                        f"wedged:{kind}:{pid}", float(cfg["realert_minutes"]),
                    ):
                        continue
                    alerts += 1
                    self._emit(
                        "process_wedged",
                        f"The AgntSpace {kind} process (pid {pid}) is still "
                        f"running but has stopped responding, and it will "
                        f"not recover by itself. Restart AgntSpace: run "
                        f"`agntspace node restart`.",
                        {"kind": kind, "pid": pid,
                         "stale_threshold_seconds": cfg["stale_process_seconds"]},
                    )
            except Exception:
                log.debug("process-health registry probe failed", exc_info=True)

        # 2 — stalled eligible queue (the Rule-10 guarantee surface).
        if self._work_queue is not None:
            try:
                age = await self._work_queue.oldest_untouched_eligible_seconds()
                threshold = float(cfg["stale_queue_minutes"]) * 60
                if age is not None and age >= threshold:
                    if self._should_alert(
                        "stalled_queue", float(cfg["realert_minutes"]),
                    ):
                        alerts += 1
                        self._emit(
                            "work_queue_stalled",
                            f"Background jobs have not run for "
                            f"{int(age // 60)} minute(s). Queued work, "
                            f"including files dropped in the inbox, is "
                            f"waiting. The worker process is stuck or down; "
                            f"restarting AgntSpace usually fixes it: run "
                            f"`agntspace node restart`.",
                            {"oldest_untouched_seconds": int(age),
                             "threshold_minutes": cfg["stale_queue_minutes"]},
                        )
            except Exception:
                log.debug("process-health queue probe failed", exc_info=True)

        return {"proposals_written": 0, "alerts": alerts}
