"""Unused apps (Rule 21, ARMS plan Phase 6).

A connected outside app whose tools the agent did not call once in the
window, while their descriptions took prompt space, is proposed for review.
The evidence is ``integrations/app_usage.compute_app_usage``, the same table
the Plugins page shows.

What approve does: acknowledge. Retiring an app is disconnecting it, which is
the user's move on the Plugins page or in Settings → MCP Servers; no route
here can do it, and a card claiming otherwise would be the fabricated
capability Rule 16 forbids. "Keep it" is remembered (``decided.json``) and the
app is not proposed again for ``keep_days``: the user's answer outranks the
detector's count (Rule 27).

Window, threshold, cadence and flood cap: ``_meta/unused-app-detect/config/detect.yaml``.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta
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

_KIND = "unused-app"


def store_dir(vault_dir: Path) -> Path:
    return Path(vault_dir) / "agntspace" / "system" / "unused-apps"


def decided(vault_dir: Path) -> dict[str, dict[str, str]]:
    """``{app_id: {verdict, at}}``: what the user answered for each app."""
    path = store_dir(vault_dir) / "decided.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}


def record_decision(vault_dir: Path, app_id: str, verdict: str) -> None:
    data = decided(vault_dir)
    data[app_id] = {"verdict": verdict, "at": datetime.now(UTC).isoformat()}
    path = store_dir(vault_dir) / "decided.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def candidates(items: list[dict[str, Any]], cfg: dict[str, Any], answered: dict[str, dict[str, str]],
               now: datetime) -> list[dict[str, Any]]:
    """Connected apps with no calls in the window whose tools cost at least
    ``min_tokens_per_prompt``, minus the ones the user answered recently.

    ``answered`` is the user's corrections of this detector: a "keep" says the
    count was wrong about this app, and it outranks the count for keep_days."""
    floor = int(cfg.get("min_tokens_per_prompt", 200))
    keep_days = int(cfg.get("keep_days", 90))
    out = []
    for row in items:
        if not row.get("connected") or row.get("calls") or int(row.get("tokens_per_prompt") or 0) < floor:
            continue
        answer = answered.get(row["id"])
        if answer:
            try:
                at = datetime.fromisoformat(answer.get("at", ""))
            except ValueError:
                at = now
            if now - at < timedelta(days=keep_days):
                continue
        out.append(row)
    out.sort(key=lambda r: -int(r.get("prompt_tokens") or 0))
    return out[: int(cfg.get("max_proposals", 3))]


class UnusedAppDetector:
    """Heartbeat-driven. ``_app_state`` is injected at boot (the usage table
    reads the registry, MCP client, decision log and cost log from it)."""

    def __init__(self, vault_dir: Path, *, config: dict | None = None) -> None:
        self._vault_dir = Path(vault_dir)
        self._config = config or {}
        self._app_state: Any = None
        self._activity: Any = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    async def detect_and_propose(self) -> dict[str, Any]:
        from agntspace.integrations.app_usage import compute_app_usage

        empty = {"proposals_written": 0, "skipped": 0}
        if not self.enabled:
            return {"skipped_reason": "disabled", **empty}
        if self._app_state is None:
            return {"skipped_reason": "no_app_state", **empty}
        window = int(self._config.get("window_days", 30))
        usage = await compute_app_usage(self._app_state, days=window)
        if usage.get("scan_capped"):
            # A full page of tool calls may hide a call to this very app:
            # "unused" would then be a guess (Rule 20). Say so instead.
            return {"skipped_reason": "scan_capped", **empty}
        pending = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)}
        written = skipped = 0
        for row in candidates(usage["items"], self._config, decided(self._vault_dir), datetime.now(UTC)):
            if stable_proposal_id(_KIND, row["id"]) in pending:
                skipped += 1
                continue
            where = "Settings → MCP Servers" if row["kind"] == "mcp" else "the Plugins page"
            proposal, error = write_proposal(
                self._vault_dir, _KIND,
                target=row["id"],
                title=f"Unused for {window} days: {row['label']}",
                description=(
                    f"The agent did not call {row['label']} once in {window} days. Its {row['tools']} tools take "
                    f"about {row['tokens_per_prompt']:,} tokens in "
                    + ("every prompt" if row["always_loaded"] else "the prompts they are offered in")
                    + f", up to {row['prompt_tokens']:,} over the window. Disconnect it in {where} if you do not need it."
                ),
                rationale="A connected app that is never used still costs prompt space.",
                proposed_by="unused-app-detector",
                payload={"app_id": row["id"], "label": row["label"], "kind": row["kind"],
                         "tokens_per_prompt": row["tokens_per_prompt"], "prompt_tokens": row["prompt_tokens"],
                         "window_days": window, "where": where},
            )
            if proposal is None:
                log.debug("unused-app: proposal not written: %s", error)
                skipped += 1
                continue
            written += 1
        return {"proposals_written": written, "skipped": skipped}


def acknowledge_unused_app(vault_dir: Path, proposal_id: str) -> tuple[bool, dict[str, Any]]:
    """Approve: the user has seen it. Disconnects nothing (Rule 16)."""
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, {}
    record_decision(vault_dir, proposal.target, "reviewed")
    reject_proposal(vault_dir, _KIND, proposal_id)
    return True, {"app_id": proposal.target, **{k: proposal.payload.get(k) for k in ("label", "where")}}


def keep_unused_app(vault_dir: Path, proposal_id: str) -> tuple[bool, dict[str, Any]]:
    """Keep it: remembered, so the app is not proposed again for ``keep_days``."""
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, {}
    record_decision(vault_dir, proposal.target, "keep")
    reject_proposal(vault_dir, _KIND, proposal_id)
    return True, {"app_id": proposal.target, "label": proposal.payload.get("label", "")}
