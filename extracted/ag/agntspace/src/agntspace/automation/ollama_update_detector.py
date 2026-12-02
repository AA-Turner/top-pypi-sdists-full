"""Ollama installed-model update detector — proactive proposal when a local
model has a newer version upstream.

**The gap this closes**: local models are pulled once and never re-checked.
Ollama tags like ``qwen2.5:14b`` are MUTABLE — upstream re-publishes the
same tag with fixed templates, updated weights, new quantizations — and an
installed copy silently ages forever. Nothing in the system knew whether
the model actually running the user's fast-tier work was months behind its
own tag. That is the "silently accept that a capability gap exists"
anti-pattern Rule 21 forbids, applied to the local half of the model
manager (the cloud half is ``ModelCatalogStalenessDetector``).

**Mechanics**: the local manifest digest for each installed model comes
from Ollama's ``/api/tags``; the upstream digest comes from one
``HEAD https://registry.ollama.ai/v2/<repo>/manifests/<tag>`` per model
(Docker Registry v2 — the ``Docker-Content-Digest`` header, no body
transferred). Digests differ → an update exists → one proposal per model.

**Network posture** (the heartbeat must never hang on the internet):
short per-request timeout, a per-scan model cap, and a circuit breaker —
consecutive failures abort the scan silently. Offline is a SKIP, never a
proposal: "the registry was unreachable" is not "your model is outdated",
and claiming otherwise would fabricate a finding (Rule 16). Only the
model NAME ever leaves the machine — no user data in the URL.

**What approval does NOT do**: it never pulls. A pull is a long-running
download (minutes to hours); an approve button that claims to have
updated the model would be the fabricated capability Rule 16 forbids.
Approval is acknowledgment; the remedy names ``ollama pull <model>`` and
the Pull button on /llm, which already exist. A pulled update changes the
local digest, which changes the proposal's stable id — so a completed
pull naturally retires the finding instead of re-proposing it.

**Engine vs strategy split** (Rule 12): cadence, caps, timeouts and the
registry base URL live in
``defaults/skills/_meta/ollama-update-detect/config/detect.yaml``. This
module is pure mechanics.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)
from agntspace.llm.ollama_discovery import OLLAMA_BASE

log = logging.getLogger(__name__)

_KIND = "ollama-model-update"


@dataclass
class ModelUpdate:
    """One installed model whose upstream tag has moved."""

    name: str  # installed name, e.g. "qwen2.5:14b"
    local_digest: str  # normalized (no "sha256:" prefix)
    remote_digest: str  # normalized

    @property
    def target(self) -> str:
        """Stable-id key. Includes the LOCAL digest so a completed pull
        (digest changed) mints a NEW id — while re-scans against the same
        installed copy dedup to the same proposal."""
        return f"{self.name}@{self.local_digest[:12] or 'nodigest'}"


# ── Pure helpers (testable in isolation) ──────────────────────────────


def normalize_digest(raw: str | None) -> str:
    """Lowercase, strip the ``sha256:`` prefix. '' for anything unusable."""
    if not isinstance(raw, str):
        return ""
    value = raw.strip().lower()
    return value.removeprefix("sha256:")


def registry_manifest_path(model_name: str) -> str:
    """Map an installed model name to its registry v2 manifest path.

    ``qwen2.5:14b``       → ``/v2/library/qwen2.5/manifests/14b``
    ``qwen2.5``           → ``/v2/library/qwen2.5/manifests/latest``
    ``user/repo:tag``     → ``/v2/user/repo/manifests/tag``

    Returns '' for names that can't map (a registry HEAD for them would
    be a guaranteed 404 — skip instead of counting a failure).
    """
    name = (model_name or "").strip()
    if not name or name.startswith("ollama/"):
        name = name.removeprefix("ollama/")
    if not name:
        return ""
    repo, _, tag = name.partition(":")
    tag = tag or "latest"
    if "/" in repo:
        owner, _, short = repo.partition("/")
        if not owner or not short:
            return ""
        return f"/v2/{owner}/{short}/manifests/{tag}"
    return f"/v2/library/{repo}/manifests/{tag}"


# ── Service ─────────────────────────────────────────────────────────


class OllamaModelUpdateDetector:
    """Heartbeat-driven detector. Construct once at boot, call
    ``detect_and_propose()`` on the configured cadence.

    **Stateless** — dedup rides on the stable proposal id (name + local
    digest); no in-process bookkeeping to go stale.
    """

    def __init__(
        self,
        vault_dir: Path,
        *,
        config: dict | None = None,
    ):
        self._vault_dir = Path(vault_dir)
        self._config = dict(config or {})
        self._activity = None
        self._decisions = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    @property
    def max_models_per_scan(self) -> int:
        return int(self._config.get("max_models_per_scan", 12))

    @property
    def timeout_seconds(self) -> float:
        return float(self._config.get("timeout_seconds", 5.0))

    @property
    def max_consecutive_failures(self) -> int:
        return int(self._config.get("max_consecutive_failures", 3))

    @property
    def registry_base(self) -> str:
        return str(self._config.get("registry_base", "https://registry.ollama.ai")).rstrip("/")

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    # ── I/O halves, overridable in tests ──────────────────────────────

    def _installed_with_digests(self) -> list[dict[str, str]]:
        """Installed models with their manifest digests, from /api/tags.
        [] when Ollama is unreachable (a scan-level skip)."""
        try:
            resp = httpx.get(f"{OLLAMA_BASE}/api/tags", timeout=3.0)
            resp.raise_for_status()
            body = resp.json() or {}
        except Exception:
            return []
        out: list[dict[str, str]] = []
        for entry in body.get("models", []) or []:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or entry.get("model") or "").strip()
            digest = normalize_digest(entry.get("digest"))
            if name and digest:
                out.append({"name": name, "digest": digest})
        return out

    def _remote_digest(self, model_name: str) -> str | None:
        """Upstream manifest digest via one HEAD request.

        '' = definitively no digest for this tag (404 — model not in this
        registry; custom/imported models are normal). ``None`` = network
        failure (counts toward the circuit breaker).
        """
        path = registry_manifest_path(model_name)
        if not path:
            return ""
        try:
            resp = httpx.head(
                f"{self.registry_base}{path}",
                headers={
                    "Accept": (
                        "application/vnd.docker.distribution.manifest.v2+json, "
                        "application/vnd.oci.image.manifest.v1+json"
                    ),
                },
                timeout=self.timeout_seconds,
                follow_redirects=True,
            )
        except Exception:
            return None
        if resp.status_code == 404:
            return ""
        if resp.status_code >= 400:
            return None
        return normalize_digest(resp.headers.get("docker-content-digest"))

    # ── The scan ───────────────────────────────────────────────────────

    async def detect_and_propose(self) -> dict[str, Any]:
        """One-shot scan. Returns a structured report; never raises."""
        if not self.enabled:
            return {"skipped": "disabled", "updates": 0, "proposals_written": 0, "skipped_dedup": 0}

        installed = self._installed_with_digests()
        if not installed:
            return {"skipped": "ollama_unreachable_or_empty", "updates": 0, "proposals_written": 0, "skipped_dedup": 0}

        checked = 0
        consecutive_failures = 0
        updates: list[ModelUpdate] = []
        capped = len(installed) > self.max_models_per_scan
        for entry in installed[: self.max_models_per_scan]:
            remote = self._remote_digest(entry["name"])
            if remote is None:
                consecutive_failures += 1
                if consecutive_failures >= self.max_consecutive_failures:
                    # Circuit breaker: the registry (or the network) is
                    # down — abort silently; next cadence retries. Never
                    # a proposal (Rule 16: unreachable is not outdated).
                    log.debug("ollama-update: circuit break after %d failures", consecutive_failures)
                    return {
                        "skipped": "registry_unreachable",
                        "checked": checked,
                        "updates": 0,
                        "proposals_written": 0,
                        "skipped_dedup": 0,
                    }
                continue
            consecutive_failures = 0
            checked += 1
            if remote and remote != entry["digest"]:
                updates.append(ModelUpdate(entry["name"], entry["digest"], remote))
        if capped:
            # Rule 20 — a silent cap reads as "checked everything".
            log.info(
                "ollama-update: checked %d of %d installed models (max_models_per_scan)",
                min(len(installed), self.max_models_per_scan), len(installed),
            )

        pending_ids: set[str] = set()
        if self.skip_if_pending:
            try:
                pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)}
            except Exception:
                pending_ids = set()

        written = 0
        deduped = 0
        errors: list[dict[str, str]] = []
        for upd in updates:
            stable_id = stable_proposal_id(_KIND, upd.target)
            if stable_id in pending_ids:
                deduped += 1
                continue
            title = f"Update available for local model {upd.name}"
            description = (
                f"The installed copy of {upd.name} (digest {upd.local_digest[:12]}) "
                f"no longer matches the upstream tag (digest {upd.remote_digest[:12]}). "
                f"Upstream re-publishes tags with fixed prompt templates, updated "
                f"weights and better quantizations — the installed copy keeps "
                f"serving until it is re-pulled."
            )
            rationale = (
                "Approve to acknowledge; then update with `ollama pull "
                f"{upd.name}` or the Pull button on the /llm Local Models "
                "panel. The pull is NOT automated here — it is a long "
                "download, and an approve button claiming to have updated "
                "the model would overstate what it did (Rule 16). A "
                "completed pull changes the local digest, which retires "
                "this finding on the next scan. Rejecting removes the "
                "proposal; it re-appears at the next detector cadence "
                "while the installed copy stays behind."
            )
            payload = {
                "model": upd.name,
                "local_digest": upd.local_digest,
                "remote_digest": upd.remote_digest,
                "registry_base": self.registry_base,
            }
            proposal, err = write_proposal(
                self._vault_dir,
                _KIND,
                target=upd.target,
                title=title,
                description=description,
                rationale=rationale,
                proposed_by="ollama-model-update-detector",
                examples=[],
                payload=payload,
            )
            if proposal is None:
                errors.append({"target": upd.target, "error": str(err)})
                continue
            written += 1
            if self._activity is not None:
                try:
                    self._activity.log(
                        category="agent",
                        action="ollama_model_update_proposal",
                        summary=(
                            f"Local model {upd.name} has an upstream update — "
                            f"review at /proposals (ollama pull {upd.name})."
                        ),
                        details={"proposal_id": proposal.proposal_id, **payload},
                        importance="medium",
                    )
                except Exception:
                    pass

        report: dict[str, Any] = {
            "checked": checked,
            "installed": len(installed),
            "updates": len(updates),
            "proposals_written": written,
            "skipped_dedup": deduped,
        }
        if errors:
            report["write_errors"] = errors
        return report


# ── Approval handler ─────────────────────────────────────────────────


def approve_ollama_update_proposal(
    vault_dir: Path, proposal_id: str,
) -> tuple[bool, str, dict[str, Any]]:
    """Approve an ollama-model-update proposal — acknowledgment only.

    The pull itself stays manual (`ollama pull <model>` / the /llm Pull
    button): automating a long download behind an approve click would
    claim an instant result that doesn't exist (Rule 16). Returns
    ``(ok, status, details)`` with the model name so the caller can
    surface the exact command.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "not_found", {}

    reject_proposal(vault_dir, _KIND, proposal_id)
    return True, "acknowledged", {
        "model": proposal.payload.get("model", ""),
        "local_digest": proposal.payload.get("local_digest", ""),
        "remote_digest": proposal.payload.get("remote_digest", ""),
    }
