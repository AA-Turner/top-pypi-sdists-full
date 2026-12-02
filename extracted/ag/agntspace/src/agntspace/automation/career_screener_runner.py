"""Career coach — continuous listing screening (2026-08-16).

The heartbeat calls ``run_cycle()`` on the YAML cadence. Each cycle finds
listings that have never been screened (or whose last screen failed), in
the pipeline statuses the skill names, and queues ONE
``career_screen_listing`` work-queue job per listing — capped per cycle so
a bulk import never floods the LLM. The queue owns retries and LLM-health
deferral (Rule 10); this runner owns "what still needs screening?".

Deterministic bookkeeping only — no LLM here. Every knob (``auto_screen``,
``cadence_minutes``, ``max_per_cycle``, ``auto_screen_statuses``) lives in
``defaults/skills/_meta/career-screener/config/screen.yaml`` (Rule 12).

Every job it queues carries ``via: heartbeat`` so the handler can honour
the ``auto_screen`` kill switch without silencing user-queued screens, and
each queued listing is stamped ``screen_status=pending`` so the card shows
the coach is on it.
"""
from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


class CareerScreenerRunner:
    """Queue screening for unscreened listings on the heartbeat cadence."""

    def __init__(
        self,
        career_service: Any,
        work_queue: Any,
        *,
        skill_loader: Any | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        self._career = career_service
        self._work_queue = work_queue
        self._skill_loader = skill_loader
        self._config_override = config
        self._last_result: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Config (read fresh each cycle so a YAML edit lands without restart)
    # ------------------------------------------------------------------
    def config(self) -> dict[str, Any]:
        if self._config_override is not None:
            return dict(self._config_override)
        try:
            from agntspace.career.screener import resolve_config

            return resolve_config(self._skill_loader)
        except Exception:  # noqa: BLE001
            log.debug("career screener runner: config load failed", exc_info=True)
            return {}

    @property
    def enabled(self) -> bool:
        cfg = self.config()
        return bool(cfg.get("enabled", True)) and bool(cfg.get("auto_screen", True))

    @property
    def cadence_hours(self) -> float:
        try:
            minutes = float(self.config().get("cadence_minutes", 60))
        except (TypeError, ValueError):
            minutes = 60.0
        return max(1.0, minutes) / 60.0

    @property
    def last_result(self) -> dict[str, Any]:
        return dict(self._last_result)

    # ------------------------------------------------------------------
    # One cycle
    # ------------------------------------------------------------------
    async def run_cycle(self) -> dict[str, Any]:
        """Queue up to ``max_per_cycle`` unscreened listings. Never raises.

        Returns ``{queued, slugs, total_unscreened, capped, skipped}`` —
        ``total_unscreened`` is the TRUE count before the cap (Rule 20).
        """
        result: dict[str, Any] = {
            "queued": 0, "slugs": [], "total_unscreened": 0, "capped": False, "skipped": [],
        }
        if self._career is None or self._work_queue is None:
            result["skipped"].append({"reason": "not_wired"})
            self._last_result = result
            return result
        cfg = self.config()
        if not (cfg.get("enabled", True) and cfg.get("auto_screen", True)):
            result["skipped"].append({"reason": "auto_screen_disabled"})
            self._last_result = result
            return result
        try:
            cap = max(1, int(cfg.get("max_per_cycle", 5)))
        except (TypeError, ValueError):
            cap = 5
        statuses = cfg.get("auto_screen_statuses") or ["saved"]
        if not isinstance(statuses, list):
            statuses = ["saved"]

        try:
            from agntspace.infra.sync_offload import run_sync_service

            rows = await run_sync_service(
                self._career.unscreened_listings, statuses=[str(s) for s in statuses], limit=500,
            )
        except Exception as exc:  # noqa: BLE001
            log.warning("career screener runner: listing scan failed: %s", exc)
            result["skipped"].append({"reason": f"scan_failed: {exc}"})
            self._last_result = result
            return result

        # A listing already stamped `pending` has a job in flight (bulk
        # button / enrichment chain) — do not queue it twice.
        candidates = [r for r in rows if str(r.get("screen_status", "") or "") != "pending"]
        result["total_unscreened"] = len(candidates)
        targets = candidates[:cap]
        result["capped"] = len(candidates) > len(targets)

        for row in targets:
            slug = str(row.get("slug", "") or "")
            if not slug:
                continue
            try:
                await self._work_queue.enqueue(
                    "career_screen_listing", {"slug": slug, "via": "heartbeat"}, deduplicate=True,
                )
            except Exception as exc:  # noqa: BLE001
                log.warning("career screener runner: enqueue failed for %s: %s", slug, exc)
                result["skipped"].append({"slug": slug, "reason": f"enqueue_failed: {exc}"})
                continue
            try:
                await run_sync_service(self._career.update_listing, slug, screen_status="pending")
            except Exception:  # noqa: BLE001
                log.debug("career screener runner: pending stamp failed for %s", slug, exc_info=True)
            result["slugs"].append(slug)
        result["queued"] = len(result["slugs"])
        self._last_result = result
        return result


__all__ = ["CareerScreenerRunner"]
