"""Cloud model release monitor — models a cloud provider now offers that the
model-routing catalog does not know.

Owner, 2026-10-02: *"online llm models are not up to date, why did it happen
and no agent is signaling about it and not monitoring the releases?"*

**The gap this closes.** The catalog of cloud models (``models.yaml`` +
``pricing.yaml`` in the model-routing skill) is written by hand, and the only
detector watching it measured the AGE of one ``catalog.refreshed`` stamp. That
answers "was anything re-checked lately?", never "did a provider ship
something?" — and one stamp for four providers means an OpenAI-only refresh
reset the clock for Anthropic too. Measured that day against the owner's own
keys: Anthropic listed Claude Fable 5.1, Opus 5, Opus 5.5 and Sonnet 5.5;
OpenAI GPT-6 Sol, GPT-6 Luna and GPT-6.1 Sol; xAI Grok 4.6 and 4.7. The
catalog knew none of them and nothing had said so.

**What it reads.** Each provider's own model-list endpoint, authenticated with
the key the app already holds for that provider. The provider's list is the
release record; it cannot disagree with itself.

**What it will not do.**

* **No key, offline, auth failure, an unexpected response: a SKIP, never a
  finding** (Rule 16). Unreachable is not "nothing new". A skip also never
  retracts an open card — only a successful read that no longer finds a model
  can do that.
* **A key never leaves the header it is configured for**: not logged, not in
  a URL, not in a proposal, and redirects are not followed.
* **Approval is acknowledgement.** Adding a model to the catalog needs a
  measured capability entry and a price; claiming to have done that would be
  the fabricated capability Rule 16 names. Both Acknowledge and Dismiss are
  recorded per model id in ``agntspace/system/model-release/decisions.json``
  so a decided model never returns; a newer model is a new card.

**Engine vs strategy** (Rule 12): endpoints, how to read each provider's
response, what to ignore, how recent counts as new — all in
``defaults/skills/_meta/model-release-detect/config/detect.yaml``.
"""
from __future__ import annotations

import json
import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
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

KIND = "model-release"
DECISIONS_PATH = Path("agntspace") / "system" / "model-release" / "decisions.json"
_CATALOG_SKILL = "model-routing"

# The transport answers a request with (status, parsed JSON or None). Status 0
# means the request never got an HTTP answer (offline, DNS, TLS, timeout).
Fetch = Callable[[str, dict[str, str], dict[str, Any]], Awaitable[tuple[int, Any]]]


@dataclass
class ProviderModel:
    """One model as a provider's list describes it."""

    provider: str
    id: str
    name: str = ""
    released: date | None = None
    aliases: tuple[str, ...] = ()


@dataclass
class ProviderCheck:
    """What one provider's list said. ``status`` other than ``ok`` is a skip
    — the provider was NOT read, which is never the same as "nothing new"."""

    provider: str
    label: str
    status: str = "ok"
    listed: int = 0
    new: list[ProviderModel] = field(default_factory=list)
    undated_skipped: int = 0


# ── pure helpers ──────────────────────────────────────────────────────


def _lower(value: Any) -> str:
    return str(value or "").strip().lower()


def _bare(model_id: str) -> str:
    """``anthropic/claude-x`` and ``claude-x`` are the same catalog entry."""
    return _lower(model_id).rsplit("/", 1)[-1]


def parse_released(value: Any) -> date | None:
    """A release date from ISO 8601 text or unix seconds; None when absent."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(float(value), UTC).date()
        except (OverflowError, OSError, ValueError):
            return None
    text = str(value).strip()
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _released_from(row: dict, spec: dict) -> date | None:
    key = str(spec.get("created_key") or "")
    if key:
        found = parse_released(row.get(key))
        if found is not None:
            return found
    derived = spec.get("created_from")
    if isinstance(derived, dict) and derived.get("key") and derived.get("pattern"):
        match = re.search(str(derived["pattern"]), str(row.get(str(derived["key"])) or ""))
        if match and len(match.groups()) == 2:
            month, year = int(match.group(1)), int(match.group(2))
            if 1 <= month <= 12 and 2000 <= year <= 2100:
                return date(year, month, 1)
    return None


def _retired(row: dict, spec: dict, today: date) -> bool:
    key = str(spec.get("retired_key") or "")
    if not key:
        return False
    when = parse_released(row.get(key))
    return when is not None and when <= today


def _passes_requirement(row: dict, spec: dict) -> bool:
    req = spec.get("require_any_of")
    if not isinstance(req, dict) or not req.get("key"):
        return True
    have = row.get(str(req["key"])) or []
    wanted = {str(v) for v in (req.get("values") or [])}
    return bool(wanted & {str(v) for v in have}) if isinstance(have, list) else False


def parse_listing(
    provider: str, body: Any, spec: dict, *, today: date,
) -> tuple[list[ProviderModel] | None, str]:
    """Models from one page of a provider's list, plus the next-page cursor.

    Returns ``(None, "")`` when the response does not have the configured
    shape — a changed API, which must read as "could not check", never as
    "this provider has no models".
    """
    if not isinstance(body, dict):
        return None, ""
    rows = body.get(str(spec.get("list_key") or "data"))
    if not isinstance(rows, list):
        return None, ""
    id_key = str(spec.get("id_key") or "id")
    strip = str(spec.get("id_strip_prefix") or "")
    name_key = str(spec.get("name_key") or "")
    aliases_key = str(spec.get("aliases_key") or "")
    models: list[ProviderModel] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        raw_id = str(row.get(id_key) or "").strip()
        if strip and raw_id.startswith(strip):
            raw_id = raw_id[len(strip):]
        if not raw_id or _retired(row, spec, today) or not _passes_requirement(row, spec):
            continue
        aliases = row.get(aliases_key) if aliases_key else None
        models.append(ProviderModel(
            provider=provider,
            id=raw_id,
            name=str(row.get(name_key) or "") if name_key else "",
            released=_released_from(row, spec),
            aliases=tuple(str(a) for a in aliases) if isinstance(aliases, list) else (),
        ))
    cursor = ""
    pagination = spec.get("pagination")
    if isinstance(pagination, dict):
        has_more_key = str(pagination.get("has_more_key") or "")
        more = bool(body.get(has_more_key)) if has_more_key else True
        if more:
            cursor = str(body.get(str(pagination.get("cursor_key") or "")) or "")
    return models, cursor


def snapshot_base(model_id: str, patterns: list[str]) -> str:
    """``gpt-5.5-2026-04-23`` → ``gpt-5.5``; an id with no date suffix → ``""``."""
    for pattern in patterns:
        try:
            stripped = re.sub(pattern, "", model_id)
        except re.error:
            continue
        if stripped and stripped != model_id:
            return stripped
    return ""


def _generation(model_id: str, pattern: str) -> float | None:
    try:
        match = re.match(pattern, model_id)
    except re.error:
        return None
    if not match:
        return None
    try:
        return float(match.group(1))
    except (IndexError, ValueError):
        return None


def catalog_known_ids(models_cfg: dict | None, pricing_cfg: dict | None) -> set[str]:
    """Every exact model id the model-routing catalog names: the profile
    routing table plus every priced model. Capability-table keys are
    deliberately NOT read — they are prefixes (``anthropic/claude`` answers
    for every Claude), so treating them as known would hide every release."""
    known: set[str] = set()
    profiles = (models_cfg or {}).get("profiles")
    if isinstance(profiles, dict):
        for block in profiles.values():
            if not isinstance(block, dict):
                continue
            for tiers in block.values():
                if isinstance(tiers, dict):
                    known |= {_bare(v) for v in tiers.values() if isinstance(v, str) and v.strip()}
    if isinstance(pricing_cfg, dict):
        known |= {_bare(k) for k in pricing_cfg if isinstance(k, str) and not k.startswith("_")}
    known.discard("")
    return known


def catalog_routed(models_cfg: dict | None, provider: str) -> list[str]:
    """The models the catalog routes ``provider`` to, for the card text."""
    out: list[str] = []
    profiles = (models_cfg or {}).get("profiles")
    if isinstance(profiles, dict):
        for block in profiles.values():
            tiers = block.get(provider) if isinstance(block, dict) else None
            if isinstance(tiers, dict):
                for value in tiers.values():
                    if isinstance(value, str) and value.strip() and _bare(value) not in out:
                        out.append(_bare(value))
    return out


def select_new(
    models: list[ProviderModel],
    *,
    known: set[str],
    decided: set[str],
    ignore_patterns: list[str],
    snapshot_suffixes: list[str],
    lookback_days: int,
    generation_pattern: str,
    today: date,
) -> tuple[list[ProviderModel], int]:
    """The listed models that are recent, routable and unknown, newest first,
    plus how many undated models could not be judged (Rule 20 — reported,
    never silently dropped)."""
    listed = {_lower(m.id) for m in models}
    cutoff = today - timedelta(days=max(0, int(lookback_days)))
    newest_known_generation = max(
        (g for g in (_generation(k, generation_pattern) for k in known) if g is not None),
        default=None,
    ) if generation_pattern else None

    def ignored(model_id: str) -> bool:
        for pattern in ignore_patterns:
            try:
                if re.search(pattern, model_id, re.IGNORECASE):
                    return True
            except re.error:
                log.debug("model-release: bad ignore pattern %r", pattern)
        return False

    out: list[ProviderModel] = []
    undated = 0
    for model in models:
        mid = _lower(model.id)
        if ignored(mid) or f"{model.provider}:{mid}" in decided:
            continue
        base = snapshot_base(mid, snapshot_suffixes)
        if base and base in listed:
            continue  # the undated id on the same list stands for this snapshot
        names = {mid, base, *(_lower(a) for a in model.aliases)}
        names |= {snapshot_base(n, snapshot_suffixes) for n in list(names) if n}
        names.discard("")
        if names & known:
            continue
        if model.released is not None:
            if model.released < cutoff:
                continue
        else:
            generation = _generation(mid, generation_pattern) if generation_pattern else None
            if generation is None or newest_known_generation is None or generation < newest_known_generation:
                undated += 1
                continue
        out.append(model)
    # Newest first; a model whose release date is not published goes last.
    out.sort(key=lambda m: (m.released is not None, m.released or date.min), reverse=True)
    return out, undated


# ── decisions (vault data, never a shipped file) ──────────────────────


def _decisions_file(vault_dir: Path) -> Path:
    return Path(vault_dir) / DECISIONS_PATH


def load_decisions(vault_dir: Path) -> dict[str, dict]:
    path = _decisions_file(vault_dir)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def decided_keys(vault_dir: Path) -> set[str]:
    return {str(k) for k in load_decisions(vault_dir)}


def record_decision(
    vault_dir: Path, proposal_id: str, decision: str,
) -> tuple[bool, str, dict[str, Any]]:
    """Remember the user's decision for every model on the card, then clear
    the card. ``decision`` is ``acknowledged`` or ``dismissed``."""
    proposal = get_proposal(vault_dir, KIND, proposal_id)
    if proposal is None:
        return False, "not_found", {}
    payload = proposal.payload or {}
    provider = str(payload.get("provider") or proposal.target)
    models = [m for m in (payload.get("models") or []) if isinstance(m, dict) and m.get("id")]
    decisions = load_decisions(vault_dir)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    for model in models:
        decisions[f"{provider}:{_lower(model['id'])}"] = {
            "decision": decision, "at": now, "proposal_id": proposal_id,
        }
    path = _decisions_file(vault_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(decisions, indent=1, sort_keys=True), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        log.warning("model-release: decision not saved for %s", proposal_id, exc_info=True)
        return False, "write_failed", {}
    reject_proposal(vault_dir, KIND, proposal_id)
    return True, decision, {
        "provider": provider,
        "models": [str(m["id"]) for m in models],
    }


# ── the detector ──────────────────────────────────────────────────────


class ModelReleaseDetector:
    """Heartbeat-driven. Construct once at boot, call ``detect_and_propose()``."""

    def __init__(
        self,
        vault_dir: Path,
        *,
        config: dict | None = None,
        api_key: Callable[[str], str] | None = None,
        load_catalog: Callable[[str], dict | None] | None = None,
        fetch: Fetch | None = None,
        today: Callable[[], date] | None = None,
    ) -> None:
        self._vault_dir = Path(vault_dir)
        self._config = dict(config or {})
        self._api_key = api_key
        self._load_catalog = load_catalog
        self._fetch = fetch
        self._today = today or (lambda: datetime.now(UTC).date())
        self._activity = None

    # ── config (strategy lives in YAML) ───────────────────────────────

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    @property
    def providers(self) -> dict[str, dict]:
        raw = self._config.get("providers")
        return {str(k): v for k, v in raw.items() if isinstance(v, dict)} if isinstance(raw, dict) else {}

    def _list(self, key: str) -> list[str]:
        raw = self._config.get(key)
        return [str(p) for p in raw if p] if isinstance(raw, list) else []

    # ── mechanics ─────────────────────────────────────────────────────

    def _catalog(self, name: str) -> dict | None:
        if self._load_catalog is None:
            return None
        try:
            data = self._load_catalog(name)
        except (OSError, ValueError):
            log.debug("model-release: catalog %s unreadable", name, exc_info=True)
            return None
        return data if isinstance(data, dict) else None

    def _key_for(self, provider: str) -> str:
        if self._api_key is None:
            return ""
        try:
            return str(self._api_key(provider) or "")
        except (OSError, ValueError, TypeError, KeyError):
            return ""

    async def _get(self, url: str, headers: dict[str, str], params: dict[str, Any]) -> tuple[int, Any]:
        if self._fetch is not None:
            return await self._fetch(url, headers, params)
        import httpx

        timeout = float(self._config.get("request_timeout_seconds", 20) or 20)
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                response = await client.get(url, headers=headers, params=params)
        except (httpx.HTTPError, OSError):
            # Offline, DNS, TLS, timeout — all the same answer: we did not look.
            # The exception text can carry the URL, never the key (header-only).
            log.debug("model-release: %s unreachable", url, exc_info=True)
            return 0, None
        if response.status_code != 200:
            return response.status_code, None
        try:
            return 200, response.json()
        except ValueError:
            return 200, None

    async def check_provider(self, provider: str, spec: dict, *, known: set[str], decided: set[str]) -> ProviderCheck:
        label = str(spec.get("label") or provider)
        result = ProviderCheck(provider=provider, label=label)
        key = self._key_for(provider)
        if not key:
            result.status = "no_key"
            return result
        url = str(spec.get("url") or "")
        if not url.startswith("https://"):
            result.status = "bad_config"
            return result
        headers = {str(k): str(v) for k, v in (spec.get("headers") or {}).items()}
        headers[str(spec.get("auth_header") or "Authorization")] = f"{spec.get('auth_prefix') or ''}{key}"
        params: dict[str, Any] = dict(spec.get("params") or {})
        pagination = spec.get("pagination") if isinstance(spec.get("pagination"), dict) else {}
        today = self._today()
        models: list[ProviderModel] = []
        for _page in range(max(1, int(self._config.get("max_pages", 10) or 10))):
            status, body = await self._get(url, headers, params)
            if status != 200:
                result.status = (
                    "unreachable" if status == 0
                    else "auth_failed" if status in (401, 403)
                    else f"http_{status}"
                )
                return result
            page, cursor = parse_listing(provider, body, spec, today=today)
            if page is None:
                result.status = "unexpected_response"
                return result
            models.extend(page)
            if not cursor or not pagination.get("cursor_param"):
                break
            params[str(pagination["cursor_param"])] = cursor
        if not models:
            # A provider that sells models listing none is a changed API.
            result.status = "empty_listing"
            return result
        result.listed = len(models)
        result.new, result.undated_skipped = select_new(
            models,
            known=known,
            decided=decided,
            ignore_patterns=self._list("ignore_patterns"),
            snapshot_suffixes=self._list("snapshot_suffixes"),
            lookback_days=int(self._config.get("lookback_days", 120) or 120),
            generation_pattern=str(spec.get("generation_pattern") or ""),
            today=today,
        )
        return result

    async def check(self) -> tuple[list[ProviderCheck], dict | None]:
        models_cfg = self._catalog("models.yaml")
        known = catalog_known_ids(models_cfg, self._catalog("pricing.yaml"))
        decided = decided_keys(self._vault_dir)
        checks = []
        for provider, spec in self.providers.items():
            checks.append(await self.check_provider(provider, spec, known=known, decided=decided))
        return checks, models_cfg

    def _card(self, check: ProviderCheck, models_cfg: dict | None) -> dict[str, Any]:
        cap = max(1, int(self._config.get("max_models_per_card", 12) or 12))
        shown = check.new[:cap]
        lines = [
            f"- {m.name or m.id} (`{m.id}`)"
            + (f", released {m.released.isoformat()}" if m.released else ", release date not published")
            for m in shown
        ]
        if len(check.new) > len(shown):
            lines.append(f"- and {len(check.new) - len(shown)} more")
        routed = catalog_routed(models_cfg, check.provider)
        count = len(check.new)
        noun = "model" if count == 1 else "models"
        lookback = int(self._config.get("lookback_days", 120) or 120)
        return {
            "title": f"{check.label}: {count} new {noun} not in your model catalog",
            "description": (
                f"{check.label}'s own model list includes:\n"
                + "\n".join(lines)
                + "\n\n"
                + (f"Your catalog routes {check.label} to: {', '.join(routed)}.\n\n" if routed else "")
                + "Nothing has changed. No agent uses these models until they are added to the "
                "model-routing catalog with their capabilities and prices."
            ),
            "rationale": (
                f"{check.label} lists {count} {noun} released in the last {lookback} days that the "
                "model-routing catalog does not name, so no agent can route to them and their "
                "prices are unknown."
            ),
            "payload": {
                "provider": check.provider,
                "provider_label": check.label,
                "models": [
                    {"id": m.id, "name": m.name, "released": m.released.isoformat() if m.released else ""}
                    for m in check.new
                ],
                "total_new": count,
                "catalog_models": routed,
                "checked_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        }

    async def detect_and_propose(self) -> dict[str, Any]:
        report: dict[str, Any] = {
            "providers": {},
            "candidates": 0,
            "proposals_written": 0,
            "proposals_retracted": 0,
            "skipped_dedup": 0,
            "skipped": "",
        }
        if not self.enabled:
            report["skipped"] = "disabled"
            return report
        checks, models_cfg = await self.check()
        try:
            pending = {p.proposal_id: p for p in list_pending(self._vault_dir, KIND)}
        except OSError:
            log.debug("model-release: pending proposals unreadable", exc_info=True)
            pending = {}

        written_models: list[str] = []
        for check in checks:
            report["providers"][check.provider] = {
                "status": check.status,
                "listed": check.listed,
                "new": len(check.new),
                "undated_skipped": check.undated_skipped,
            }
            if check.status != "ok":
                continue  # a skip never writes and never retracts
            pid = stable_proposal_id(KIND, check.provider)
            existing = pending.get(pid)
            if not check.new:
                if existing is not None and reject_proposal(self._vault_dir, KIND, pid):
                    report["proposals_retracted"] += 1
                continue
            report["candidates"] += len(check.new)
            new_ids = sorted(_lower(m.id) for m in check.new)
            if existing is not None:
                old_ids = sorted(
                    _lower(m.get("id")) for m in (existing.payload or {}).get("models") or []
                    if isinstance(m, dict)
                )
                if old_ids == new_ids:
                    report["skipped_dedup"] += 1
                    continue
            card = self._card(check, models_cfg)
            proposal, err = write_proposal(
                self._vault_dir,
                KIND,
                target=check.provider,
                title=card["title"],
                description=card["description"],
                rationale=card["rationale"],
                proposed_by="model-release-detect",
                examples=[m.id for m in check.new[:5]],
                payload=card["payload"],
            )
            if proposal is None:
                log.debug("model-release: proposal write failed: %s", err)
                continue
            report["proposals_written"] += 1
            written_models += [f"{check.provider}:{m.id}" for m in check.new]

        if report["proposals_written"] and self._activity is not None:
            try:
                self._activity.log(
                    "llm", "model_release_proposals",
                    f"{len(written_models)} cloud model release(s) are not in the model catalog",
                    {"models": written_models, "providers": report["providers"]},
                    importance="medium",
                )
            except Exception:  # noqa: BLE001 — activity must never break the scan
                log.debug("model-release: activity log failed", exc_info=True)
        return report
