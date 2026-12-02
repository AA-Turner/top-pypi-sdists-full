"""Site-session-stale detector — Rule 21 + Rule 30 (bots B2, 2026-09-03).

A signed-in site whose newest cookie is older than ``max_age_days`` is
PROPOSED for sign-out. The proposal is the entire mechanism: nothing here
deletes a session, and nothing anywhere expires one on a timer — a signed-in
site leaves the user's Settings → Computer list only by the user's own
click (Rule 30; the plan's own feature map says "the user must sign out
manually", and the critic flagged the earlier "max session age" wording as
contradicting it).

Deterministic — reads the profile's ``sites()`` rows, no LLM, no network.
Approve = ``BrowserProfileManager.sign_out(host)`` (the same engine the
Settings button calls) + close any screen on that host; reject = dismiss,
re-proposed at the next cadence while the session is still that old.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

__all__ = ["SiteSessionStaleDetector", "approve_site_session_stale_proposal", "stale_sites"]

_KIND = "site-session-stale"


def _age_days(iso: str | None, now: datetime) -> float | None:
    if not iso:
        return None
    try:
        when = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if when.tzinfo is None:
            when = when.replace(tzinfo=UTC)
        return (now - when).total_seconds() / 86400.0
    except ValueError:
        return None


def stale_sites(rows: list[dict[str, Any]], *, max_age_days: float, now: datetime | None = None) -> list[dict[str, Any]]:
    """Pure: the site rows whose sign-in is older than the threshold, or whose
    dated cookies have all expired (``needs_relogin``). Age is measured from
    the recorded ``signed_in_at``; a site with no stamp (imported state) uses
    the newest cookie expiry as a proxy — an expired one is stale by
    definition."""
    now = now or datetime.now(UTC)
    out = []
    for row in rows:
        age = _age_days(row.get("signed_in_at"), now)
        reason = ""
        if row.get("needs_relogin"):
            reason = "expired"
        elif age is not None and age >= max_age_days:
            reason = "old"
        if reason:
            out.append({**row, "age_days": round(age, 1) if age is not None else None, "stale_reason": reason})
    return out


class SiteSessionStaleDetector:
    """Heartbeat-driven. Construct at boot, inject ``_profile`` (the
    ``BrowserProfileManager``) post-hoc, call ``detect_and_propose`` on the
    YAML cadence. Stateless between runs."""

    def __init__(self, vault_dir: Path, *, config: dict | None = None) -> None:
        self._vault_dir = Path(vault_dir)
        self._config = dict(config or {})
        self._profile: Any = None
        self._activity: Any = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24) or 24)

    @property
    def max_age_days(self) -> float:
        return float(self._config.get("max_age_days", 90) or 90)

    @property
    def max_proposals(self) -> int:
        return int(self._config.get("max_proposals", 5) or 5)

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    async def detect_and_propose(self) -> dict[str, Any]:
        """One-shot scan. Structured report; never raises."""
        if not self.enabled:
            return {"findings": 0, "proposals_written": 0, "skipped_dedup": 0, "skipped": "disabled"}
        if self._profile is None:
            return {"findings": 0, "proposals_written": 0, "skipped_dedup": 0, "skipped": "no_profile"}
        try:
            rows = self._profile.sites()
        except Exception:  # noqa: BLE001
            log.debug("site-session-stale: profile unreadable", exc_info=True)
            return {"findings": 0, "proposals_written": 0, "skipped_dedup": 0, "skipped": "profile_error"}
        findings = stale_sites(rows, max_age_days=self.max_age_days)
        pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)} if self.skip_if_pending else set()
        written = skipped = 0
        for finding in sorted(findings, key=lambda f: -(f.get("age_days") or 0))[: self.max_proposals]:
            host = finding["host"]
            if stable_proposal_id(_KIND, host) in pending_ids:
                skipped += 1
                continue
            why = ("its cookies have all expired — the agent would only see the site's login page"
                   if finding["stale_reason"] == "expired"
                   else f"you signed in {finding.get('age_days')} days ago, past the {int(self.max_age_days)}-day threshold")
            proposal, err = write_proposal(
                self._vault_dir, _KIND,
                target=host,
                title=f"Sign out of {host} in the agent browser?",
                description=f"The agent browser still holds a session for {host}, and {why}.",
                rationale="A session that no longer works — or that you may have forgotten about — is worth a deliberate decision: sign out, or keep it and sign in again when the agent next needs the site. Nothing expires on its own.",
                proposed_by="site_session_stale_detector",
                payload={"host": host, "age_days": finding.get("age_days"), "stale_reason": finding["stale_reason"],
                         "cookie_count": finding.get("cookie_count", 0), "agents": finding.get("agents", []),
                         "settings_anchor": "settings-computer"},
            )
            if proposal is None:
                log.debug("site-session-stale: proposal for %s not written: %s", host, err)
                continue
            written += 1
            if self._activity is not None:
                try:
                    self._activity.log(category="security", action="site_session_stale_proposed",
                                       summary=f"Proposed signing out of {host} in the agent browser ({finding['stale_reason']})",
                                       details={"host": host, **{k: finding.get(k) for k in ("age_days", "stale_reason", "cookie_count")}},
                                       importance="medium")
                except Exception:
                    log.exception("site-session-stale: failed to record the proposal event (Rule 13 event LOST)")
        return {"findings": len(findings), "proposals_written": written, "skipped_dedup": skipped}


async def approve_site_session_stale_proposal(vault_dir: Path, proposal_id: str, *, profile: Any, pool: Any = None) -> tuple[bool, str, dict[str, Any]]:
    """Approve = sign out of that host now (the user's click IS the act),
    close any screen on it, consume the proposal."""
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "not_found", {}
    host = str(proposal.payload.get("host") or proposal.target)
    details: dict[str, Any] = {"host": host}
    if profile is None:
        return False, "profile_unavailable", details
    removed = profile.sign_out(host)
    details.update(removed)
    if pool is not None:
        try:
            details["screens_closed"] = await pool.close_host(host)
        except Exception:  # noqa: BLE001
            details["screens_closed"] = []
    if not reject_proposal(vault_dir, _KIND, proposal_id):
        return False, "not_found", details
    return True, "signed_out", details
