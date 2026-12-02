"""Model market screener — local models on offer that this vault has never
heard of.

Owner, 2026-09-11: *"the idea is to make local models to work to save tokens
and work in secret. Are there any better models available that we need to
include now? … Model agent should screen the market each day and suggest new
models that we miss."*

**The gap this closes.** Two model detectors already existed and neither can
answer that question:

* ``ModelCatalogStalenessDetector`` watches a *calendar stamp* on
  ``models.yaml`` — it fires when the catalog is old, never because a
  particular model appeared. It is a reminder, not a scan.
* ``OllamaModelUpdateDetector`` compares digests for models **already
  installed** — it can tell you your copy of ``qwen2.5`` is behind, and
  nothing about ``gemma4`` existing.

So a whole new family could ship and the vault would never mention it.
Measured the day this was written: the Ollama library listed 240 models, the
capability table covered 31 by prefix, and among the uncovered were
``gemma4`` and ``llama4`` — the current generations of two families known here
only at 3. That is precisely the "silently accept that a capability gap
exists" anti-pattern Rule 21 forbids, aimed at the half of the model manager
that decides whether local work is possible at all.

**What it reads.** The Ollama library listing, which is the market for this
purpose: the registry the user actually pulls from. Each card carries the
model name, a one-line description and capability chips (``tools``,
``vision``, ``thinking``, ``embedding``) — enough to rank rather than dump.
A blog post would be a second, disagreeing catalogue; the registry is the
thing itself.

**What it will not do.**

* **Offline is a SKIP, never a finding.** Unreachable is not "nothing new"
  and it is not "everything is missing" (Rule 16). Same rule the Ollama
  update detector follows.
* **A thin parse is a SKIP too.** The listing is HTML; if a redesign breaks
  the selectors, the honest reading is "could not screen", not "the library
  shrank to four models". A detector that reports a parse failure as a
  finding is worse than one that stays quiet.
* **Approval is acknowledgement.** Adopting a model means editing
  ``capabilities.yaml`` with measured claims and pulling weights — neither is
  something this can do truthfully on the user's behalf, and claiming
  otherwise would be the fabricated capability Rule 16 names.

**Engine vs strategy** (Rule 12): what counts as interesting — required
capability chips, families to ignore, how many to propose, the cadence — all
lives in ``defaults/skills/_meta/model-market-detect/config/detect.yaml``.
This module parses, compares and proposes.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

KIND = "model-market"
LIBRARY_URL = "https://ollama.com/library"

# Below this, the parse did not work — the library has had hundreds of models
# for years, so a handful means a changed page, not a shrunken registry.
MIN_PLAUSIBLE_MODELS = 40

_CARD_RE = re.compile(r'href="/library/([a-z0-9][a-z0-9._-]*)"')
_TAG_RE = re.compile(r"<[^>]+>")
# The chip labels the library page renders — a fact about THAT page, part of
# the parsing contract. Which chips to REQUIRE is the judgement, and it lives
# in detect.yaml (`require_capabilities`).
_CHIPS = ("tools", "vision", "thinking", "embedding")  # arch:deterministic — the external page's own vocabulary, not a policy


@dataclass
class MarketModel:
    """One model as the registry describes it."""

    name: str
    description: str = ""
    capabilities: tuple[str, ...] = ()
    rank: int = 0  # position in the library's own ordering; lower = more prominent

    @property
    def has_tools(self) -> bool:
        return "tools" in self.capabilities


@dataclass
class ScreenResult:
    """What one screening run found. ``skipped`` means the market could not be
    read — distinct from "read it, found nothing" (Rule 20: a skip is never a
    zero)."""

    scanned: int = 0
    uncovered: int = 0
    proposed: int = 0
    skipped: str = ""
    candidates: list[MarketModel] = field(default_factory=list)


def parse_library(html: str) -> list[MarketModel]:
    """Model cards from the library listing, in the page's own order.

    Tolerant by construction: a card whose chips or description cannot be read
    still yields its NAME, because a model we cannot describe is still a model
    we do not have.
    """
    source = html or ""
    # Slice each card from its own link to the NEXT one. An earlier version
    # matched the card body with a bounded non-greedy span plus a lookahead,
    # which silently matched NOTHING on the real page: when the next card sits
    # further away than the bound, the whole match fails rather than
    # truncating, so a 240-model listing parsed as zero. Positions cannot have
    # that bug.
    hits = list(_CARD_RE.finditer(source))
    models: list[MarketModel] = []
    seen: set[str] = set()
    for rank, match in enumerate(hits):
        name = match.group(1)
        if name in seen:
            continue
        seen.add(name)
        end = hits[rank + 1].start() if rank + 1 < len(hits) else len(source)
        body = source[match.end():end][:2000]
        # The slice starts INSIDE the anchor tag, so drop the rest of it —
        # otherwise every description opens with the card's CSS classes.
        close = body.find(">")
        if 0 <= close < 200:
            body = body[close + 1:]
        text = _TAG_RE.sub(" ", body)
        text = re.sub(r"\s+", " ", text).strip()
        chips = tuple(c for c in _CHIPS if re.search(rf"(?<![\w-]){c}(?![\w-])", text))
        # The description is the card text before the chips start.
        description = text
        for chip in chips:
            cut = description.find(chip)
            if cut > 0:
                description = description[:cut]
        models.append(MarketModel(
            name=name,
            description=re.sub(r"\s+", " ", description).strip()[:300],
            capabilities=chips,
            rank=rank,
        ))
    return models


def covered_by(name: str, known: set[str]) -> bool:
    """Does the capability table already speak for this model?

    Prefix containment in BOTH directions, which is how the router resolves a
    name to a capability block: ``qwen3.6:latest`` is answered by ``qwen3.6``,
    and a table entry ``qwen3`` answers ``qwen3`` itself. Without the second
    direction a table entry more specific than the library name reads as a
    gap and the same model is proposed forever.
    """
    return any(name.startswith(k) or k.startswith(name) for k in known if k)


class ModelMarketDetector:
    """Heartbeat-driven. Construct once at boot, call ``detect_and_propose()``."""

    def __init__(
        self,
        vault_dir: Path,
        *,
        capability_names: Any = None,   # callable -> set[str] of known model keys
        installed_names: Any = None,    # callable -> set[str] of pulled models
        config: dict | None = None,
        fetch: Any = None,              # callable(url) -> str, injected in tests
    ) -> None:
        self._vault_dir = Path(vault_dir)
        self._capability_names = capability_names
        self._installed_names = installed_names
        self._config = dict(config or {})
        self._fetch = fetch
        self._activity = None

    # ── config (strategy lives in YAML) ───────────────────────────────

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    @property
    def max_proposals_per_run(self) -> int:
        return int(self._config.get("max_proposals_per_run", 3))

    @property
    def require_capabilities(self) -> list[str]:
        raw = self._config.get("require_capabilities")
        return [str(c) for c in raw if c] if isinstance(raw, list) else []

    @property
    def ignore_patterns(self) -> list[str]:
        raw = self._config.get("ignore_patterns")
        return [str(p) for p in raw if p] if isinstance(raw, list) else []

    @property
    def max_rank(self) -> int:
        """How far down the library's own ordering to look. The listing is
        ordered by prominence, so a bound here is "the part of the market a
        person would actually browse" — not an arbitrary truncation."""
        return int(self._config.get("max_rank", 60))

    # ── mechanics ─────────────────────────────────────────────────────

    def _known(self) -> set[str]:
        known: set[str] = set()
        for source in (self._capability_names, self._installed_names):
            if source is None:
                continue
            try:
                known |= {str(n).split(":")[0] for n in (source() or set())}
            except Exception:
                log.debug("model-market: a name source failed; continuing", exc_info=True)
        return known

    def _ignored(self, name: str) -> bool:
        for pattern in self.ignore_patterns:
            try:
                if re.match(pattern, name):
                    return True
            except re.error:
                log.debug("model-market: bad ignore pattern %r", pattern)
        return False

    def _fetch_library(self) -> str | None:
        if self._fetch is not None:
            try:
                return self._fetch(LIBRARY_URL)
            except Exception:
                log.debug("model-market: injected fetch failed", exc_info=True)
                return None
        try:
            import httpx

            with httpx.Client(timeout=20.0, follow_redirects=True) as client:
                response = client.get(LIBRARY_URL)
                if response.status_code != 200:
                    log.info("model-market: library returned HTTP %s", response.status_code)
                    return None
                return response.text
        except Exception:
            # Offline, DNS, TLS, proxy — all the same answer: we did not look.
            log.debug("model-market: library unreachable", exc_info=True)
            return None

    def screen(self) -> ScreenResult:
        """Pure-ish: read the market, return what is missing. No writes."""
        if not self.enabled:
            return ScreenResult(skipped="disabled")

        html = self._fetch_library()
        if not html:
            return ScreenResult(skipped="library_unreachable")

        models = parse_library(html)
        if len(models) < MIN_PLAUSIBLE_MODELS:
            # A changed page, not a shrunken registry.
            return ScreenResult(scanned=len(models), skipped="parse_too_thin")

        known = self._known()
        required = set(self.require_capabilities)
        candidates: list[MarketModel] = []
        uncovered = 0
        for model in models:
            if covered_by(model.name, known) or self._ignored(model.name):
                continue
            uncovered += 1
            if model.rank > self.max_rank:
                continue
            if required and not required.issubset(set(model.capabilities)):
                continue
            candidates.append(model)

        return ScreenResult(
            scanned=len(models),
            uncovered=uncovered,
            candidates=candidates,
        )

    async def detect_and_propose(self) -> dict[str, Any]:
        result = self.screen()
        report: dict[str, Any] = {
            "scanned": result.scanned,
            "uncovered": result.uncovered,
            "candidates": len(result.candidates),
            "proposals_written": 0,
            "skipped": result.skipped,
        }
        if result.skipped or not result.candidates:
            return report

        try:
            pending = {p.proposal_id for p in list_pending(self._vault_dir, KIND)}
        except OSError:
            log.debug("model-market: pending proposals unreadable", exc_info=True)
            pending = set()

        cap = max(0, self.max_proposals_per_run)
        selected = result.candidates[:cap]
        # Rule 20: the cap bounds what is WRITTEN; the count reported is the
        # real one, so "3 proposed" never reads as "3 exist".
        report["suppressed_by_cap"] = len(result.candidates) - len(selected)

        written = 0
        for model in selected:
            pid = stable_proposal_id(KIND, model.name)
            if pid in pending:
                continue
            chips = ", ".join(model.capabilities) or "none listed"
            proposal, err = write_proposal(
                self._vault_dir,
                KIND,
                target=model.name,
                title=f"New local model available: {model.name}",
                description=(
                    f"{model.description or 'No description published.'}\n\n"
                    f"Capabilities the registry lists: {chips}.\n"
                    f"Position in the library listing: #{model.rank + 1}.\n\n"
                    "Nothing has been pulled and nothing has been changed. Adopting this "
                    "means adding a measured entry to the model-routing capability table "
                    "and pulling the weights — both deliberate steps, neither of which can "
                    "be done honestly on your behalf."
                ),
                rationale=(
                    f"{model.name} is offered by the Ollama library and no entry in the "
                    "model-routing capability table speaks for it, so this vault can neither "
                    "route to it nor judge what it is good at."
                ),
                proposed_by="model-market-detect",
                examples=[f"{LIBRARY_URL}/{model.name}"],
                payload={
                    "model": model.name,
                    "capabilities": list(model.capabilities),
                    "description": model.description,
                    "rank": model.rank,
                    "url": f"{LIBRARY_URL}/{model.name}",
                },
            )
            if proposal is not None:
                written += 1
            else:
                log.debug("model-market: proposal write failed: %s", err)

        report["proposals_written"] = written
        if written and self._activity is not None:
            try:
                self._activity.log(
                    "llm", "model_market_proposals",
                    f"{written} local model(s) on offer that this vault does not know",
                    {"written": written, "uncovered": result.uncovered,
                     "models": [m.name for m in selected]},
                    importance="low",
                )
            except Exception:
                log.debug("model-market: activity log failed", exc_info=True)
        return report
