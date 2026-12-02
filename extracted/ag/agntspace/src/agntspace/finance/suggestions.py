"""SuggestionEngine — auto-suggest categories + project for a draft.

Two layers, deterministic-first:

**Layer A (no LLM, instant, no cost):**
  - Per-line categorize: apply ``merchant.default_category`` to every line
    item that doesn't already have one — AND refresh lines whose category
    the ENGINE itself stamped earlier (``merchant_default`` / ``llm``)
    when the trained default has since changed. This is what makes
    merchant retraining work: "Systembolaget is always alcohol" must beat
    the engine's own stale suggestion on a pending draft, or re-suggest
    is a no-op. Stamps ``category_source="merchant_default"``.
  - Project attribution: if the merchant has ≥``min_history`` prior verified
    transactions AND ≥``history_threshold`` of them attribute to the same
    project, suggest that project at high confidence. Stamps
    ``project_source="merchant_history"``.

**Layer B (LLM, ~5-15s, ~$0.01-0.05):**
  - Per-line categorize: when Layer A didn't fill a line and the line has a
    description, ask the LLM to pick a category from the taxonomy. Stamps
    ``category_source="llm"``. Skipped per-line when ``transaction-categorize``'s
    ``dont_autoclassify`` list matches the description.
  - Project attribution: ONLY fires when Layer A produced no suggestion AND
    the user has projects whose name/slug matches a substring in any line
    item description OR the merchant's canonical name. Conservative — when
    no signal is strong, leaves empty rather than fabricating.

Design choices:

- **Idempotent**: re-running on the same draft is a no-op when every slug
  already matches the current merchant default or carries a user decision
  (``"user"`` / ``"user_override"`` — never overwritten, not even a
  deliberate clear). Engine-stamped slugs refresh ONLY when the trained
  default differs, so repeat runs converge instead of churning. Safe to
  call from manual re-trigger AND auto-fire after edit.
- **Never raises**: every layer has its own try/except. A categorize-LLM
  crash doesn't stop attribution; a project-history lookup failure doesn't
  stop categorization. Failures are logged.
- **Fire-and-forget compatible**: ``suggest_all()`` is async and safe to
  spawn via ``asyncio.create_task``. The caller doesn't await the result;
  the UI's auto-poll picks up the ledger updates when they land.
- **Skill-driven taxonomy**: the categorize taxonomy and the
  ``dont_autoclassify`` list both come from
  ``defaults/skills/finance/transaction-categorize/config/categories.yaml``.
  Adding a category is a YAML edit, not a Python change.

This module does NOT open a correlation scope or check the contract.
That's the caller's responsibility — the ingest path opens a scope and
authorizes ``ingest_receipt``; the manual re-trigger route uses its own
``ingest_receipt`` authorization.
"""

from __future__ import annotations

import json
import logging
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from agntspace.finance.types import (
    USER_DECIDED_SOURCES,
    LineItem,
    Transaction,
    TransactionStatus,
    normalize_item_description,
)

if TYPE_CHECKING:
    from agntspace.finance.ledger import FinanceLedger
    from agntspace.finance.merchants import MerchantResolver
    from agntspace.llm.base import LLMProvider
    from agntspace.projects.service import ProjectService
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)


# Layer-A defaults — engine internals, not user strategy. These three
# constants are the Bayesian-style consensus threshold the engine uses
# to decide "do we have enough history to suggest a project". They are
# already configurable per-vault by passing kwargs to the constructor in
# main.py; users who want to tune them edit that line. They encode WHAT
# COUNTS AS ENOUGH EVIDENCE (statistical convergence), not WHICH project
# fits which receipt (user-facing strategy — that lives in the project
# matcher's keyword logic + per-skill YAML).
_DEFAULT_MIN_HISTORY = 3       # arch:deterministic — engine convergence floor (need ≥3 priors before any signal counts)
_DEFAULT_HISTORY_THRESHOLD = 0.66  # arch:deterministic — engine convergence threshold (≥2/3 consensus to act)
_DEFAULT_HISTORY_LOOKBACK = 50     # arch:deterministic — engine recency window cap (LRU-style bound on history scan)


# Layer-B LLM categorize prompt. Skill YAML can override per-vault.
_LLM_CATEGORIZE_FALLBACK = (
    "You are a transaction categorizer. Given a list of line item "
    "descriptions and the user's own category taxonomy, return ONLY a JSON "
    "object mapping each item index (zero-based) to its best category slug "
    "from the taxonomy. If no category fits a line, omit it from the output "
    "(do NOT use 'other' as a default). Return {} if nothing fits.\n\n"
    "Schema: {\"<index>\": \"<slug>\", ...}\n"
    "Rules:\n"
    "- Use ONLY slugs from the taxonomy.\n"
    "- READ THE DESCRIPTION under each slug. It is the user's own definition "
    "of that bucket and it is what separates near-synonyms — several slugs "
    "may look interchangeable by name and mean quite different things here.\n"
    "- The line descriptions come from receipt OCR: they are often truncated "
    "mid-word, abbreviated, or in the user's language. Judge from the part "
    "you can read rather than skipping the line.\n"
    "- A grocery-store receipt's 'engine oil' line is automotive, not groceries.\n"
    "- A coffee-shop receipt's 'tip' line is restaurants (matches the meal).\n"
    "- Never invent slugs. Better to omit than guess wrong.\n"
)


# Tier-2 substring match for project attribution. Multi-word project slugs
# get split on hyphens; we look for any token of length ≥4 in any item
# description (case-insensitive). This is the LAST resort before "leave
# empty" — keeps Layer B from fabricating attributions on sparse signals.
_MIN_PROJECT_KEYWORD_LEN = 4


# Provenance classes for the category slot. Agent sources are the engine's
# OWN stamps — refreshable when the trained merchant default changes. User
# sources are decisions (fill, override, or deliberate clear) — never
# overwritten. Anything else (imports, unknown provenance) is left alone.
_AGENT_CATEGORY_SOURCES = frozenset({"merchant_default", "llm"})
_USER_CATEGORY_SOURCES = USER_DECIDED_SOURCES

# Deliberately in NEITHER set. ``learned`` means "this is what YOU called
# this exact item before", so it is not a guess the engine may revise
# (a merchant default is broader; an LLM read is weaker), and it is not a
# decision on THIS line either. Being in neither set makes it sticky: no
# later layer overwrites it, and the user can still override by hand.
_LEARNED_SOURCE = "learned"
# Provenance the ENGINE wrote on the transaction-level project slot. These
# may be revised when better-evidenced layers disagree; a user decision and
# an unknown (imported) provenance may not.
_ENGINE_PROJECT_SOURCES = frozenset({"merchant_history", "llm", "learned"})  # arch:deterministic — provenance vocabulary (which layer wrote the slot), not a content decision
# A discount inherits from the line it reduces. Its own provenance value
# so a reader can tell an inherited category from a guessed one, and so a
# later layer can reason about it without re-deriving the link.
_DISCOUNT_SOURCE = "discount_link"


def category_refreshable(item: LineItem, new_category: str) -> bool:
    """True iff Layer A may (re)apply ``new_category`` to this line item.

    The rule that makes merchant retraining work (the training loop): an
    EMPTY slot is always fillable; a slot the ENGINE itself populated
    (``merchant_default`` / ``llm``) may be REFRESHED when the trained
    default has since changed; a user decision (fill or override, even a
    deliberate clear to empty) and any unknown-provenance slug are never
    touched.

    Shared by the SuggestionEngine's Layer A AND the merchants
    apply-defaults route's pending-draft sweep so the two paths can never
    disagree on what is overwritable.
    """
    if item.category_source in _USER_CATEGORY_SOURCES:
        return False
    if not item.category_slug:
        return True
    return (
        item.category_source in _AGENT_CATEGORY_SOURCES
        and item.category_slug != new_category
    )


def needs_classification(item: Any, skip_phrases: Sequence[str]) -> bool:
    """Is this line one a classifier could still place?

    Shared by Layer B AND the uncategorized-draft sweep, for the same reason
    the helper above is shared: the sweep decides which drafts to re-queue by
    asking "are any lines still unplaced", and if it answered that question
    differently from the classifier it would re-queue forever the drafts whose
    only blanks are lines the classifier deliberately skips.

    That is not hypothetical — `dont_autoclassify` carries `pant` (the Swedish
    bottle-deposit line), and a typical grocery receipt has several. A sweep
    with its own idea of "uncategorized" would re-run the LLM on every such
    receipt, every cycle, forever, and never change a thing.
    """
    if getattr(item, "category_slug", ""):
        return False
    if getattr(item, "category_source", "") in _USER_CATEGORY_SOURCES:
        return False
    desc = str(getattr(item, "description", "") or "").strip().lower()
    if not desc:
        return False
    return not any(phrase in desc for phrase in skip_phrases)


def _unanimous_header_slug(slugs: set[str]) -> str:
    """The ONE project slug every line carries, else ``""``.

    THE receipt-header rule, extracted so the engine that writes headers
    (``_maybe_attribute_whole_receipt``) and the explainer that tells the
    user why one is absent (``project_attribution_state``) are the same
    classifier — a reason is recorded or recovered, never re-derived. A
    blank is a DISSENT, not an abstention; see the engine's docstring for
    the measured incidents behind that.
    """
    if "" in slugs or len(slugs) != 1:
        return ""
    return next(iter(slugs))


def project_attribution_state(txn: Any, *, settled: bool) -> dict | None:
    """Why the receipt-level project reads the way it does. Never guesses.

    ``category_state``'s sibling, one level up: an unassigned header on a
    draft card looked identical whether the engine was still working, had
    no evidence to work from, or was deliberately refusing to file a split
    receipt — and the third is the one users read as a bug (the 2026-08-15
    Biltema report: 1 of 3 lines learned, header honestly unassigned,
    nothing saying why). Rule 26: an outcome must explain itself.

    Returns ``None`` when no explanation is owed — the header is filed, the
    user decided (including a deliberate clear, Rule 27c: a decided blank
    must not nag), or every line already agrees (the engine's next pass
    stamps it and the UI derives it meanwhile). Otherwise a dict whose
    ``code`` is one of:

    * ``pending``       — the classifier has not had its chance yet
    * ``no_evidence``   — it has, and no line matched any past decision
    * ``split_partial`` — some lines carry ONE project, the rest carry
      none; the header deliberately stays empty (a blank is a dissent)
    * ``split_mixed``   — lines carry ≥2 different projects; no single
      project can speak for the whole amount, ever
    * ``no_lines``      — nothing to derive from

    ``settled`` is the same has-the-classifier-had-its-chance answer
    ``category_state`` takes, threaded from the caller so the two badges
    can never disagree about which side of the line a row is on. A
    ``split_mixed`` verdict ignores it — attributed lines are never
    re-attributed, so a mixed receipt can only stay mixed. All counts are
    measured from the rows (Rule 20).
    """
    if getattr(txn, "project_source", "") in USER_DECIDED_SOURCES:
        return None
    if getattr(txn, "project_slug", "") or "":
        return None
    items = list(getattr(txn, "items", ()) or ())
    if not items:
        return {"code": "no_lines"}
    slugs = [getattr(i, "project_slug", "") or "" for i in items]
    distinct = sorted({s for s in slugs if s})
    if len(distinct) > 1:
        return {"code": "split_mixed", "lines": len(slugs), "projects": distinct}
    if _unanimous_header_slug(set(slugs)):
        return None
    if not settled:
        # AGE-based "maybe still running" — the honest answer only when the
        # caller cannot see the queue. Callers that CAN (the finance routes,
        # via `_overlay_suggest_progress`) downgrade this to `no_evidence`
        # when no finance_suggest job exists, and upgrade `no_evidence` to
        # `pending`+job_state when one does — so a young draft with nothing
        # running never shows a spinner (owner 2026-08-16: "running project
        # assignment for a crazy long time" — no job existed; the pass had
        # finished with nothing to apply and the card said otherwise).
        return {"code": "pending", "lines": len(slugs), "age_based": True}
    if not distinct:
        return {"code": "no_evidence", "lines": len(slugs)}
    return {
        "code": "split_partial",
        "lines": len(slugs),
        "attributed": sum(1 for s in slugs if s),
        "project": distinct[0],
    }


def category_state(item: Any, skip_phrases: Sequence[str], *, settled: bool) -> str:
    """Which of the FOUR things a category cell means. Never guesses.

    A blank ``category_slug`` carried three different meanings and rendered as
    one empty dropdown, which reads as a DECISION (2026-08-06):

    * ``placed``      — it has a category
    * ``skipped``     — deliberately not auto-classified (``pant``, gift cards)
      or already user-owned; a real answer, correctly final
    * ``pending``     — no category YET; the classifier has not finished
    * ``unplaceable`` — no category and the classifier has had its chance

    ``settled`` is the caller's answer to "has the classifier had its chance?"
    — the same age floor the uncategorized-line detector uses
    (``min_age_hours``), passed in rather than re-derived so the badge the user
    reads and the proposal they receive can never disagree about which side of
    the line a row is on.

    The predicate itself is ``needs_classification``, unchanged: this function
    only splits its True case in two. Re-deriving "is this uncategorized" here
    is exactly the drift the sweep's docstring warns about.
    """
    if getattr(item, "category_slug", ""):
        return "placed"
    if not needs_classification(item, skip_phrases):
        return "skipped"
    return "unplaceable" if settled else "pending"


class SuggestionEngine:
    """Compute + apply category + project suggestions for a draft.

    Construction:
        engine = SuggestionEngine(
            ledger=finance_ledger,
            merchants=merchant_resolver,
            project_service=project_service,  # may be None — disables project layer
            llm=llm,                          # may be None — disables Layer B
            skill_loader=skill_loader,        # may be None — uses fallback prompt + taxonomy
        )

    Lifecycle:
        await engine.suggest_all(draft_id)  # idempotent; safe to re-run
    """

    def __init__(
        self,
        *,
        ledger: FinanceLedger,
        merchants: MerchantResolver,
        project_service: ProjectService | None = None,
        llm: LLMProvider | None = None,
        skill_loader: SkillLoader | None = None,
        min_history: int = _DEFAULT_MIN_HISTORY,
        history_threshold: float = _DEFAULT_HISTORY_THRESHOLD,
        history_lookback: int = _DEFAULT_HISTORY_LOOKBACK,
    ) -> None:
        self._ledger = ledger
        self._merchants = merchants
        self._projects = project_service
        self._model_router = None  # post-wired in main.py (free-model routing — finance-categorize slot)
        self._llm = llm
        self._skills = skill_loader
        self._min_history = max(1, int(min_history))
        self._history_threshold = float(history_threshold)
        self._history_lookback = max(self._min_history, int(history_lookback))

    # ────────────────────────────────────────────────────────────────────
    # Public API
    # ────────────────────────────────────────────────────────────────────
    async def suggest_all(
        self, draft_id: str, *, model: str | None = None, commit: bool = True,
    ) -> dict:
        """Run Layer A (deterministic) then Layer B (LLM, when needed).

        ``model`` — optional explicit model override for the Layer-B LLM
        categorize (the re-suggest "pick a model" affordance). Precedence:
        explicit ``model`` → the ``finance-categorize`` slot → provider default.

        ``commit`` — when False, COMPUTE the suggestions WITHOUT persisting them
        (review-before-apply preview): the result carries the proposed
        category/project assignments + the ``prior`` snapshot, but the draft is
        left untouched. Layer A's proposals are applied to an in-memory copy so
        Layer B doesn't re-propose for the same lines. Default True = apply.

        Returns a result dict for tests + manual re-trigger callers:
            {
                "draft_id": str,
                "category_suggestions": [{"item_id", "category_slug", "source"}, ...],
                "project_suggestion": {"project_slug": str, "source": str} | None,
                "skipped_reasons": list[str],  # e.g. "no_merchant", "all_assigned"
                "prior": {"categories": {item_id: slug}, "project_slug": str} | None,
            }
        ``prior`` is the assignment snapshot BEFORE this run so callers can
        render a before→after diff. Never raises — failure modes return an
        empty result with a reason.
        """
        result = {
            "draft_id": draft_id,
            "category_suggestions": [],
            "project_suggestion": None,
            "skipped_reasons": [],
            "prior": None,
            # Lines no layer could place, and slugs the model asked for
            # that the taxonomy does not have. Always present so callers
            # can report the gap without checking for the key's existence.
            "unplaced": [],
            "invented_slugs": [],
            # Per-line project attributions learned from verified history.
            # Separate from ``project_suggestion`` (which is the receipt-level
            # slug) because a split receipt legitimately has neither one
            # project nor none — it has one per line.
            "project_item_suggestions": [],
            # A receipt-level project this engine had set and has now taken
            # back, because the lines stopped supporting it. Always present so
            # a caller can report the withdrawal without probing for the key.
            "project_retraction": None,
        }

        try:
            txn = await self._ledger.get_transaction(draft_id)
        except Exception:
            log.exception("suggest_all: failed to load draft %s", draft_id)
            result["skipped_reasons"].append("load_failed")
            return result

        if txn is None:
            result["skipped_reasons"].append("not_found")
            return result
        if txn.status != TransactionStatus.DRAFT:
            # Only operate on drafts. Verified/rejected/archived already
            # carry final user decisions; suggesting against them is a bug.
            result["skipped_reasons"].append(f"status_{txn.status.value}")
            return result

        # Snapshot the BEFORE state for a before→after diff (the UI's "show
        # changes"). Captured before any Layer A/B mutation.
        result["prior"] = {
            "categories": {
                it.item_id: it.category_slug
                for it in (txn.items or [])
                if it.category_slug
            },
            "project_slug": txn.project_slug or "",
        }

        # ── Layer A0 — what the user already decided this item is ──
        # Runs FIRST because it is the most specific evidence there is: not
        # "this shop is usually X", not "a model thinks X", but "you filed
        # this exact line under X". Free, instant, and it is what makes the
        # second receipt from a shop cost nothing to categorize.
        learned: list[dict] = []
        try:
            learned = await self._suggest_categories_from_learning(txn, commit=commit)
            result["category_suggestions"].extend(learned)
        except Exception:
            log.exception("suggest_all: layer-A0 learned categorize failed for %s", draft_id)
            result["skipped_reasons"].append("layer_a0_learned_failed")

        # Layer A0's assignments must be visible to the layers below, or the
        # merchant default re-decides a line the user already taught us —
        # in preview mode nothing was persisted, so the in-memory copy is
        # the only way they can see it.
        if learned:
            by_item = {s["item_id"]: s["category_slug"] for s in learned}
            txn = replace(
                txn,
                items=tuple(
                    replace(it, category_slug=by_item[it.item_id],
                            category_source=_LEARNED_SOURCE)
                    if it.item_id in by_item else it
                    for it in txn.items
                ),
            )

        # ── Layer A1 — what this SHOP's own history says it sells ──
        # Between the exact-line memory above and the typed-in merchant
        # default below, and the ordering is the argument: "you filed this
        # exact line under X" beats "this shop is 99% groceries", which
        # beats a default someone set on the merchant record once.
        # It exists because 41% of user-categorised lines carry a
        # description seen exactly once — the layer above can never answer
        # those, however many times the user has categorised at that shop.
        history: list[dict] = []
        try:
            history = await self._suggest_categories_from_merchant_history(
                txn, commit=commit,
            )
            result["category_suggestions"].extend(history)
        except Exception:
            log.exception("suggest_all: layer-A1 merchant history failed for %s", draft_id)
            result["skipped_reasons"].append("layer_a1_merchant_history_failed")

        # Same reason Layer A0 does this: in preview nothing was persisted,
        # so without folding the proposals into the in-memory copy the layer
        # below re-decides a line this one just answered.
        if history:
            by_item = {s["item_id"]: s["category_slug"] for s in history}
            txn = replace(
                txn,
                items=tuple(
                    replace(it, category_slug=by_item[it.item_id],
                            category_source=_LEARNED_SOURCE)
                    if it.item_id in by_item else it
                    for it in txn.items
                ),
            )

        # ── Layer A — categorize from merchant default ──
        try:
            cat_suggestions = await self._suggest_categories_from_merchant(txn, commit=commit)
            result["category_suggestions"].extend(cat_suggestions)
        except Exception:
            log.exception("suggest_all: layer-A categorize failed for %s", draft_id)
            result["skipped_reasons"].append("layer_a_categorize_failed")

        # ── Layer A — project from merchant history ──
        try:
            proj = await self._suggest_project_from_history(txn, commit=commit)
            if proj is not None:
                result["project_suggestion"] = proj
        except Exception:
            log.exception("suggest_all: layer-A project failed for %s", draft_id)
            result["skipped_reasons"].append("layer_a_project_failed")

        # Make Layer A's category assignments visible to Layer B so it doesn't
        # re-propose for lines Layer A already covered. When committing, Layer A
        # persisted → re-fetch from the ledger. In preview (commit=False) Layer A
        # didn't write → apply its proposed categories to an in-memory copy.
        if commit:
            try:
                txn = await self._ledger.get_transaction(draft_id)
            except Exception:
                log.exception("suggest_all: refetch failed for %s", draft_id)
                return result
            if txn is None:
                return result
        else:
            proposed_cats = {
                s["item_id"]: s["category_slug"]
                for s in result["category_suggestions"]
            }
            if proposed_cats:
                txn = replace(
                    txn,
                    items=tuple(
                        replace(
                            it,
                            category_slug=proposed_cats.get(it.item_id, it.category_slug),
                            category_source=(
                                "merchant_default" if it.item_id in proposed_cats
                                else it.category_source
                            ),
                        )
                        for it in txn.items
                    ),
                )

        # ── Layer B — LLM categorize ──
        if self._llm is not None:
            try:
                llm_cat, diagnostics = await self._suggest_categories_via_llm(
                    txn, model=model, commit=commit,
                )
                result["category_suggestions"].extend(llm_cat)
                result["unplaced"] = diagnostics.get("unplaced", [])
                result["invented_slugs"] = diagnostics.get("invented_slugs", [])
                if diagnostics.get("reason"):
                    result["skipped_reasons"].append(diagnostics["reason"])
            except Exception as exc:
                from agntspace.llm.base import log_llm_failure

                log_llm_failure(
                    log, "suggest_all: layer-B categorize failed for %s",
                    draft_id, exc=exc,
                )
                result["skipped_reasons"].append("layer_b_categorize_failed")
        else:
            result["skipped_reasons"].append("no_llm")

        # ── Layer C — a discount belongs to what it discounts ────────
        #
        # LAST on purpose: it copies each linked discount's category from its
        # TARGET, so every layer above must have had its chance to categorize
        # that target first.
        #
        # Deterministic — `link_discounts` already knows which line a discount
        # reduces, so there is nothing here to guess and no LLM call to make.
        # Sending "Discount: KAMPANJRABATT" to a classifier on its own is
        # asking it to invent an answer from a word that means "campaign
        # discount"; the receipt already says what was discounted.
        #
        # Why this is not cosmetic: the category aggregation sums raw line
        # amounts by `category_slug`, so an uncategorized -5.50 discount lands
        # in "(uncategorized)" while the KitKat it reduces sits at full price
        # under `groceries`. Groceries is then overstated by 5.50 and the
        # uncategorized bucket carries a negative that belongs elsewhere.
        # Measured on this vault before the fix: 90 linked discounts, 38 filed
        # away from their target, 6675.44 in the wrong bucket.
        try:
            inherited = await self._suggest_categories_for_discounts(
                txn, commit=commit,
            )
            result["category_suggestions"].extend(inherited)
        except Exception:
            log.exception("suggest_all: layer-C discount inherit failed for %s", draft_id)
            result["skipped_reasons"].append("layer_c_discount_failed")

        # ── Layer D — project from what you already attributed ───────────
        #
        # AFTER the category layers on purpose: one of its tiers reads the
        # line's category ("marine hardware bought at the chandlery goes to
        # the boat"), so the categories have to be settled before it asks.
        #
        # This is the project half of the learning loop, and until it landed
        # there wasn't one: project attribution had a single signal —
        # transaction-level consensus per merchant — which on this vault
        # covers 47 transactions, while the user had attributed 1,328 line
        # items by hand. The evidence was there and nothing read it, so
        # every receipt arrived with an empty dropdown and was attributed
        # again.
        try:
            learned_projects = await self._suggest_projects_from_learning(
                txn, result["category_suggestions"], commit=commit,
            )
            result["project_item_suggestions"] = learned_projects["items"]
            transaction = learned_projects["transaction"]
            if transaction is not None:
                # A RETRACTION carries an empty slug. It is a real outcome and
                # is reported — but it must not stand in for a suggestion, or
                # it would silently suppress the keyword layer below, which
                # reads a different signal and deserves its turn at a header
                # the line items could not justify.
                if transaction.get("project_slug"):
                    result["project_suggestion"] = transaction
                else:
                    result["project_retraction"] = transaction
        except Exception:
            log.exception("suggest_all: layer-D learned project failed for %s", draft_id)
            result["skipped_reasons"].append("layer_d_learned_project_failed")

        # ── Layer B — keyword-match project (only if Layer A didn't suggest) ──
        if (
            result["project_suggestion"] is None
            and self._projects is not None
        ):
            try:
                proj = await self._suggest_project_from_keywords(txn, commit=commit)
                if proj is not None:
                    result["project_suggestion"] = proj
            except Exception:
                log.exception("suggest_all: layer-B project failed for %s", draft_id)
                result["skipped_reasons"].append("layer_b_project_failed")

        return result

    # ────────────────────────────────────────────────────────────────────
    # Layer A — deterministic
    # ────────────────────────────────────────────────────────────────────
    async def _suggest_categories_for_discounts(
        self, draft: Transaction, *, commit: bool = True,
    ) -> list[dict]:
        """Give each linked discount the category of the item it reduces.

        A discount is not a purchase of its own — it is a negative adjustment
        to a specific line. `link_discounts` already resolved which line, at
        read time and without a stored field, so this copies rather than
        guesses.

        Two things it will not do:

        * **Overwrite a decision.** A discount the user categorized by hand
          keeps their choice, like every other layer.
        * **Invent from an uncategorized target.** If the target has no
          category either, the discount stays blank — inheriting "" would
          look like an assignment while changing nothing, and the next sweep
          could no longer tell the two apart.
        """
        from agntspace.finance.discounts import link_discounts

        items = list(draft.items or ())
        if not items:
            return []
        links = link_discounts(items) or {}
        if not links:
            return []

        by_id = {it.item_id: it for it in items}
        applied: list[dict] = []
        for item_id, target_id in links.items():
            if not target_id:
                continue
            discount = by_id.get(item_id)
            target = by_id.get(target_id)
            if discount is None or target is None:
                continue
            if discount.category_slug:
                continue
            if discount.category_source in _USER_CATEGORY_SOURCES:
                continue
            target_slug = (target.category_slug or "").strip()
            if not target_slug:
                continue
            applied.append({
                "item_id": item_id,
                "category_slug": target_slug,
                "source": _DISCOUNT_SOURCE,
            })

        if not commit:
            return applied
        # `update_line_item` takes the ITEM id and returns a bool — checked in
        # the source rather than assumed, and the bool is honoured the way the
        # sibling layers honour it: a write that did not land is not reported
        # as an applied suggestion.
        landed: list[dict] = []
        for entry in applied:
            try:
                ok = await self._ledger.update_line_item(
                    entry["item_id"],
                    category_slug=entry["category_slug"],
                    category_source=_DISCOUNT_SOURCE,
                )
            except Exception:
                log.exception(
                    "discount inherit: could not write %s", entry["item_id"],
                )
                continue
            if ok:
                landed.append(entry)
        return landed

    async def _suggest_categories_from_learning(
        self, draft: Transaction, *, commit: bool = True,
    ) -> list[dict]:
        """Apply the category the user already gave this exact line item.

        THE learning loop for categories, and it needs no training store:
        the index is derived from verified ledger rows, so every approval
        teaches it and nothing can go stale (see
        ``FinanceLedger.learned_category_index``).

        Per-merchant evidence wins over cross-merchant — "batteries" at a
        hardware store and at a supermarket can legitimately differ — and
        a description the user has filed two ways yields nothing at all
        rather than a coin flip.

        Why this matters more than the merchant default it precedes: a
        real taxonomy is per-item, not per-shop. Measured on this vault,
        the garden centre's 37 user-categorised lines split
        garden/plants/gardening/tools 45/29/18/5 — no merchant default
        could be right, while the item memory is right line by line.
        """
        index = await self._ledger.learned_category_index()
        if not index:
            return []
        applied: list[dict] = []
        merchant = draft.merchant_slug or ""
        for item in draft.items:
            key = normalize_item_description(item.description)
            if not key:
                continue
            scopes = index.get(key)
            if not scopes:
                continue
            slug = (scopes.get(merchant) if merchant else None) or scopes.get("*")
            if not slug or not category_refreshable(item, slug):
                continue
            if commit:
                ok = await self._ledger.update_line_item(
                    item.item_id,
                    category_slug=slug,
                    category_source=_LEARNED_SOURCE,
                )
                if not ok:
                    continue
            applied.append({
                "item_id": item.item_id,
                "category_slug": slug,
                "source": _LEARNED_SOURCE,
            })
        return applied

    async def _suggest_categories_from_merchant(
        self, draft: Transaction, *, commit: bool = True,
    ) -> list[dict]:
        """Apply merchant.default_category to unassigned line items — and
        refresh engine-stamped lines when the trained default changed.

        Returns the list of {item_id, category_slug, source} entries that
        were applied (or WOULD be applied when ``commit`` is False — the
        review-before-apply preview path, which never persists). Skipped
        lines (user-touched, already matching the default, or carrying a
        slug of unknown provenance) are not in the return. The overwrite
        decision is ``category_refreshable`` — shared with the
        apply-defaults route's pending-draft sweep.
        """
        if not draft.merchant_slug:
            return []
        merchant = await self._merchants.get(draft.merchant_slug)
        if merchant is None or not merchant.default_category:
            return []
        applied: list[dict] = []
        for item in draft.items:
            if not category_refreshable(item, merchant.default_category):
                continue
            if commit:
                ok = await self._ledger.update_line_item(
                    item.item_id,
                    category_slug=merchant.default_category,
                    category_source="merchant_default",
                )
                if not ok:
                    continue
            applied.append({
                "item_id": item.item_id,
                "category_slug": merchant.default_category,
                "source": "merchant_default",
            })
        return applied

    async def _suggest_project_from_history(
        self, draft: Transaction, *, commit: bool = True,
    ) -> dict | None:
        """If ≥history_threshold of recent verified txns from this merchant
        attribute to the same project, suggest it at high confidence.

        Returns ``{project_slug, source}`` on hit, ``None`` on no signal
        OR when the txn already has a transaction-level project_slug set.
        """
        if not draft.merchant_slug:
            return None
        # Don't override existing transaction-level project
        if draft.project_slug:
            return None
        try:
            # BOTH granularities. This used to read only the receipt-level
            # `project_slug`, and users attribute on LINES: measured on a
            # real ledger, 84 transactions carried a header project against
            # 1,404 line items carrying one. At the chandlery the user had
            # attributed 297 lines and set ZERO headers, so this tier needed
            # 3 priors, had 0, and could never fire — however many times
            # they corrected it. Reading only the narrowest field silently
            # discards most of the signal (Rule 27e), and "silently" is what
            # made it look like the system simply refused to learn.
            history = await self._ledger.merchant_project_history(
                draft.merchant_slug, limit=self._history_lookback,
            )
        except Exception:
            log.exception("project_history: merchant_project_history failed")
            return None
        if len(history) < self._min_history:
            return None
        # Count the effective project per receipt, skipping the ones with no
        # decision. `total` is therefore the ATTRIBUTED denominator — the
        # share below is P(this project | the receipt belongs to one), which
        # is the question. Receipts the user deliberately left unattributed
        # are silent here, not votes for anything.
        counter: Counter[str] = Counter()
        total = 0
        for txn_id, project in history:
            if txn_id == draft.txn_id:
                continue  # don't count the draft against itself
            if project:
                counter[project] += 1
                total += 1
        if total < self._min_history:
            return None
        top_slug, top_count = counter.most_common(1)[0]
        if top_count / total < self._history_threshold:
            return None
        # Confirmed signal — apply it (or just propose it in preview mode).
        if commit:
            ok = await self._ledger.update_transaction_meta(
                draft.txn_id,
                project_slug=top_slug,
                project_source="merchant_history",
            )
            if not ok:
                return None
        return {"project_slug": top_slug, "source": "merchant_history"}

    # ────────────────────────────────────────────────────────────────────
    # Layer D — project, learned from verified history
    # ────────────────────────────────────────────────────────────────────
    def _merchant_category_config(self) -> dict:
        """The transaction-categorize skill's ``learning.yaml`` (Rule 12).

        Same contract as its project sibling: a missing or unreadable file
        is not fatal, because ``MerchantCategoryIndex`` ships the identical
        defaults as engine fallbacks. A vault whose skills have not synced
        keeps categorising rather than losing a layer silently.
        """
        if self._skills is None:
            return {}
        try:
            cfg = self._skills.load_skill_config_file(
                "transaction-categorize", "learning.yaml",
            )
        except Exception:
            log.debug("merchant category learning: config unavailable", exc_info=True)
            return {}
        return cfg if isinstance(cfg, dict) else {}

    async def _suggest_categories_from_merchant_history(
        self, draft: Transaction, *, commit: bool = True,
    ) -> list[dict]:
        """Categorise from what this shop's OWN history says it sells.

        Sits between the exact-line memory above and the configured
        merchant default below, and the ordering is the argument: "you
        filed this exact line under X" beats "this shop is 99% groceries",
        which in turn beats a default someone typed on the merchant record
        once.

        Why it earns its place: 41% of user-categorised lines on a real
        ledger carry a description seen exactly once, so the line above can
        never answer them. This one covers 402 of those, from 71 shops that
        reach the consensus bar — while Bauhaus (34%) and Biltema (38%),
        where a shop-wide category would be actively wrong, stay silent.

        Trains on the user's decisions only (Rule 27d). Every threshold is
        in the skill YAML; this method only executes what it says.
        """
        from agntspace.finance.category_learning import MerchantCategoryIndex

        try:
            rows = await self._ledger.merchant_category_rows()
        except Exception:
            log.exception("merchant category learning: training rows unavailable")
            return []
        if not rows:
            return []
        index = MerchantCategoryIndex.build(rows, self._merchant_category_config())
        if not index.enabled:
            return []

        merchant = draft.merchant_slug or ""
        guess = index.suggest(merchant)
        if guess is None:
            return []

        applied: list[dict] = []
        for item in draft.items:
            # ``category_refreshable`` is the shared overwrite decision — a
            # user-touched line, or one already carrying this slug, is not
            # ours to revise. Using it rather than a local rule is what
            # keeps this layer from disagreeing with the ones around it.
            if not category_refreshable(item, guess.category_slug):
                continue
            if commit:
                ok = await self._ledger.update_line_item(
                    item.item_id,
                    category_slug=guess.category_slug,
                    category_source=_LEARNED_SOURCE,
                )
                if not ok:
                    continue
            applied.append({
                "item_id": item.item_id,
                "category_slug": guess.category_slug,
                "source": _LEARNED_SOURCE,
                **guess.to_dict(),
            })
        return applied

    def _project_learning_config(self) -> dict:
        """The project-attribution skill's ``learning.yaml`` (Rule 12).

        A missing or unreadable file is not fatal: ``ProjectLearningIndex``
        falls back to the same defaults the YAML ships with, so the loop
        keeps working on a vault whose skills haven't synced yet.
        """
        if self._skills is None:
            return {}
        try:
            cfg = self._skills.load_skill_config_file(
                "project-attribution", "learning.yaml",
            )
        except Exception:
            log.debug("project learning: config unavailable", exc_info=True)
            return {}
        return cfg if isinstance(cfg, dict) else {}

    async def _suggest_projects_from_learning(
        self,
        draft: Transaction,
        category_suggestions: Sequence[dict],
        *,
        commit: bool = True,
    ) -> dict:
        """Attribute each line to the project YOU put that kind of line under.

        Returns ``{"items": [...], "transaction": {...} | None}``. The
        per-line entries carry the tier and a plain-language ``reason`` so
        the caller can say WHY rather than present a slug that appeared from
        nowhere.

        What it will not do:

        * **Overwrite a decision.** A line you attributed (or deliberately
          cleared) keeps your answer, exactly like the category layers.
        * **Split what history says is whole.** The receipt-level project is
          set only when every line that got a project agrees; a genuinely
          split receipt keeps its per-line slugs and an empty header, which
          is what the split-receipt UI expects.
        * **Speak without evidence.** No tier reaching consensus returns
          nothing at all — an empty project is the right answer for ordinary
          personal spend, and inventing one misfiles money.
        """
        from agntspace.finance.project_learning import ProjectLearningIndex

        empty: dict = {"items": [], "transaction": None}
        items = list(draft.items or ())
        if not items:
            return empty

        rows = await self._ledger.project_training_rows()
        if not rows:
            return empty
        index = ProjectLearningIndex.build(rows, self._project_learning_config())
        if not index.enabled:
            return empty

        # The categories this run assigned are not on ``draft`` yet in
        # preview mode, and in commit mode the copy in hand predates Layer
        # B/C. Either way the category tier must read what the line WILL
        # carry, not what it carried when this run started.
        pending_categories = {
            str(s.get("item_id", "")): str(s.get("category_slug", ""))
            for s in (category_suggestions or ())
            if s.get("item_id")
        }

        applied: list[dict] = []
        for item in items:
            if item.project_source in USER_DECIDED_SOURCES:
                continue  # a decision, including a deliberate clear
            if item.project_slug and item.project_source != _LEARNED_SOURCE:
                continue  # someone else's stamp — not ours to revise
            guess = index.suggest(
                description=item.description,
                merchant_slug=draft.merchant_slug or "",
                category_slug=(
                    pending_categories.get(item.item_id) or item.category_slug or ""
                ),
            )
            ours = item.project_slug and item.project_source == _LEARNED_SOURCE
            if guess is None:
                # No tier speaks. For an untouched line that is simply the
                # answer — but a line carrying OUR OWN stamp is now asserting
                # something this engine can no longer derive OR explain (the
                # reason sentence is gone with the evidence), so it is taken
                # back. Every engine stamp stays re-derivable, which is the
                # same property the receipt header now has. A user decision
                # was already skipped above and is never reached here.
                if not ours:
                    continue
                new_slug, detail = "", {
                    "tier": "", "support": 0, "total": 0, "scope": "",
                    "reason": "no longer supported by your attributions",
                    "is_none": True,
                }
            elif guess.project_slug == item.project_slug:
                continue
            else:
                # ``guess.is_none`` reaching here means the line carries OUR
                # OWN earlier stamp and the user's decisions since then say
                # this product belongs to no project. Falling through
                # RETRACTS it — writing an empty slug over a `learned` one.
                new_slug, detail = guess.project_slug, guess.to_dict()

            # An ADVISORY guess is offered, never written. It comes from a
            # merchant below the attribution-density gate: the consensus among
            # the lines the user DID attribute is overwhelming, but most lines
            # here belong to no project at all, so whether THIS one is project
            # spend is precisely what is unknown. Stamping it would re-create
            # the over-reach the gate exists to prevent — measured ungated at
            # 44% of deliberately-blank lines. Surfacing it is what stops 51
            # identical decisions at one shop from teaching nothing (Rule 21).
            # Regardless of ``commit``: in preview nothing is written either
            # way, but the ROW must still say what it is. Falling through
            # would label it `source: learned`, which claims a provenance
            # that does not exist and reads to every downstream surface as a
            # decision rather than an offer.
            advisory = bool(getattr(guess, "advisory", False)) if guess else False
            if advisory:
                applied.append({
                    "item_id": item.item_id,
                    "description": item.description,
                    # No `source`: nothing was written, so there is no
                    # provenance to claim. A caller that copies this row into
                    # the ledger would be inventing a decision the user never
                    # made.
                    "suggested": True,
                    **detail,
                    "project_slug": new_slug,
                })
                continue

            if commit:
                ok = await self._ledger.update_line_item(
                    item.item_id,
                    project_slug=new_slug,
                    project_source=_LEARNED_SOURCE if new_slug else "",
                )
                if not ok:
                    continue
            applied.append({
                "item_id": item.item_id,
                "description": item.description,
                "source": _LEARNED_SOURCE,
                **detail,
                "project_slug": new_slug,
            })

        transaction = await self._maybe_attribute_whole_receipt(
            draft, applied, commit=commit,
        )
        return {"items": applied, "transaction": transaction}

    async def _maybe_attribute_whole_receipt(
        self, draft: Transaction, applied: Sequence[dict], *, commit: bool,
    ) -> dict | None:
        """Set the receipt-level project only when EVERY line carries it.

        The header slug is what the ledger list, the reports and the budget
        consumption read, so it speaks for the whole amount. It must never be
        a majority verdict over a split receipt — and **a line with no project
        is a dissent, not an abstention.** Discarding the blanks and calling
        what remains "unanimous" is how one line came to speak for a receipt
        it was a fifth of: a 1,199 SEK ``Frakt`` line matched a token learned
        from boat freight, the 4,634 SEK garden fence beside it matched
        nothing, and the whole 5,833 SEK went to the boat. The same rule put
        a 36-line grocery run under a boat on the strength of one bag of
        coffee.

        The bar is EVERY line, not a share of the amount, because that is
        what the user's own receipts look like: of 1,334 verified receipts
        whose attributed lines name exactly one project, **1,331 have every
        line carrying it**. The three that do not were all left with an empty
        header by the user — partial coverage is precisely when they decline
        to attribute the receipt as a whole. There is no population of
        "mostly one project" to serve, so there is no threshold to tune.

        An EARLIER ENGINE stamp may be replaced, and has to be: the
        merchant-history layer reads transaction-level consensus, which on
        this vault is 47 rows against 1,328 attributed lines, so it can put
        one project on the header while every line carries another. Seen
        live on a chandlery receipt — header ``boatlife-scampi``, all seven
        lines ``beneteau-first-45``. A user decision (or an import, whose
        provenance we do not know) is still never touched.

        And OUR OWN stamp is RETRACTED when the lines stop supporting it
        (Rule 27f). Without that, the line-level retraction below it leaves
        an orphan: the lines go blank and the header keeps asserting a
        project nothing on the receipt agrees with.
        """
        if draft.project_source in USER_DECIDED_SOURCES:
            return None  # a decision, including a deliberate clear
        if draft.project_slug and draft.project_source not in _ENGINE_PROJECT_SOURCES:
            return None  # unknown provenance (an import) — not ours to revise

        items = list(draft.items or ())
        if not items:
            return None

        # This run's verdicts, which INCLUDE retractions (an entry whose
        # project_slug is empty). Anything absent keeps what it already had.
        #
        # ADVISORY rows are excluded, and that exclusion is load-bearing.
        # They were never written to their lines, so counting them here would
        # let a suggestion the user has not seen become a header stamp — a
        # SUGGESTION promoted to a DECISION one scope up, which is the exact
        # move this method's docstring exists to forbid. Dropping them makes
        # the line read as unattributed, `"" in slugs` holds, and the receipt
        # correctly gets no header.
        this_run = {
            str(entry.get("item_id", "")): (entry.get("project_slug") or "")
            for entry in applied
            if entry.get("item_id") and not entry.get("suggested")
        }
        slugs = {
            this_run.get(item.item_id, item.project_slug or "")
            for item in items
        }

        slug = _unanimous_header_slug(slugs)
        if not slug:
            # No header is justified. If one is standing on OUR earlier say-so,
            # silence is not enough — it was derived from lines that no longer
            # support it, so take it back.
            return await self._retract_receipt_project(draft, commit=commit)

        if slug == draft.project_slug:
            return None  # already there — a re-run must not churn the row

        if commit:
            ok = await self._ledger.update_transaction_meta(
                draft.txn_id,
                project_slug=slug,
                project_source=_LEARNED_SOURCE,
            )
            if not ok:
                return None
        return {"project_slug": slug, "source": _LEARNED_SOURCE}

    async def _retract_receipt_project(
        self, draft: Transaction, *, commit: bool,
    ) -> dict | None:
        """Clear a header this engine set and can no longer justify.

        Only ever OUR OWN stamp. ``merchant_history`` and ``llm`` are
        independent signals reading something other than the line items, so
        the fact that the lines are split says nothing about whether those
        are right — clearing them would be this layer overruling a peer.
        """
        if draft.project_source != _LEARNED_SOURCE or not draft.project_slug:
            return None
        if commit:
            ok = await self._ledger.update_transaction_meta(
                draft.txn_id, project_slug="", project_source="",
            )
            if not ok:
                return None
        return {
            "project_slug": "",
            "source": _LEARNED_SOURCE,
            "retracted": draft.project_slug,
        }

    # ────────────────────────────────────────────────────────────────────
    # Layer B — LLM
    # ────────────────────────────────────────────────────────────────────
    def _load_taxonomy(self) -> tuple[list[str], list[str]]:
        """Return (category_slugs, dont_autoclassify_phrases) from skill YAML.

        ``categories.yaml`` lives at ``config/categories.yaml`` next to
        SKILL.md — separate file, NOT frontmatter. Use
        ``load_skill_config_file`` (NOT ``get_skill_config``, which reads
        frontmatter blocks). Pre-fix this call silently returned ``({}, [])``
        because the SKILL.md frontmatter has no ``categories:`` block, so
        Layer B LLM categorization never fired since Phase 2 shipped.
        """
        entries, skip = self._load_taxonomy_entries()
        return ([e["slug"] for e in entries], skip)

    def _load_taxonomy_entries(self) -> tuple[list[dict], list[str]]:
        """The taxonomy WITH its descriptions and merchant hints."""
        if self._skills is None:
            return ([], [])
        try:
            cfg = self._skills.load_skill_config_file(
                "transaction-categorize", "categories.yaml",
            )
        except Exception:
            return ([], [])
        if not isinstance(cfg, dict):
            return ([], [])
        raw = cfg.get("categories")
        entries: list[dict] = []
        if isinstance(raw, dict):
            for slug, body in raw.items():
                if not isinstance(slug, str) or not slug.strip():
                    continue
                description, merchants = "", []
                if isinstance(body, dict):
                    d = body.get("description")
                    if isinstance(d, str):
                        description = " ".join(d.split())
                    tm = body.get("typical_merchants")
                    if isinstance(tm, list):
                        merchants = [str(m).strip() for m in tm if str(m).strip()]
                parent = ""
                if isinstance(body, dict):
                    raw_parent = body.get("parent")
                    if isinstance(raw_parent, str):
                        parent = raw_parent.strip().lower()
                entries.append({
                    "slug": slug.strip(),
                    "description": description,
                    "typical_merchants": merchants,
                    "parent": parent,
                })
        skip = cfg.get("dont_autoclassify") or []
        skip_list = [str(s).lower() for s in skip if s]
        return (entries, skip_list)

    def _taxonomy_block(self, entries: list[dict]) -> str:
        """Render the taxonomy for the classifier prompt.

        **This sends the DESCRIPTIONS, and that is the point.** Until now
        the prompt carried bare slugs — a comma-joined list of 78 words —
        while the UI told the user "the classifier routes every receipt
        line by these descriptions" and the category form refused to save
        without one. The description was collected, displayed, and never
        sent. On a real taxonomy the slugs alone are unresolvable: this
        vault has ``plants``, ``garden``, ``gardening`` and
        ``garden-lightning``, and no model can separate four synonyms with
        no definitions, on truncated Swedish plant names, without guessing.

        Merchant hints ride along because they are the cheapest possible
        disambiguator ("Systembolaget" settles ``alcohol`` vs
        ``groceries`` outright).

        Falls back to the bare slug for a category with no description —
        the taxonomy is user-owned and half of it may be undescribed, and
        a missing definition must degrade one line, not the whole prompt.
        """
        def render(entry: dict, indent: str) -> str:
            row = f"{indent}- {entry['slug']}"
            if entry["description"]:
                row += f": {entry['description']}"
            if entry["typical_merchants"]:
                row += f" [typically: {', '.join(entry['typical_merchants'][:6])}]"
            return row

        by_parent: dict[str, list[dict]] = {}
        for entry in entries:
            by_parent.setdefault(entry.get("parent") or "", []).append(entry)

        lines: list[str] = []
        for entry in by_parent.get("", []):
            lines.append(render(entry, ""))
            # Indented beneath their parent, because the model has to choose
            # a LEAF and the parent's description is what says which branch
            # it is in. A flat list of 59 slugs makes `garden` and
            # `garden-equipment` look like peers competing for the same line;
            # nested, the parent narrows the field before the leaves are read.
            for child in by_parent.get(entry["slug"], []):
                lines.append(render(child, "    "))
        # Anything whose parent is missing still has to reach the model —
        # an unrenderable category is an uncategorizable line.
        placed = {e["slug"] for e in by_parent.get("", [])}
        placed |= {c["slug"] for p in placed for c in by_parent.get(p, [])}
        lines.extend(render(e, "") for e in entries if e["slug"] not in placed)
        return "\n".join(lines)

    async def _suggest_categories_via_llm(
        self, draft: Transaction, *, model: str | None = None, commit: bool = True,
    ) -> tuple[list[dict], dict]:
        """Per-line LLM classify for items Layer A didn't fill.

        Returns ``(applied, diagnostics)`` — the
        {item_id, category_slug, source="llm"} entries that were applied,
        plus what could NOT be placed (``unplaced`` descriptions and any
        ``invented_slugs`` the model asked for that the taxonomy lacks).
        Skips items in the ``dont_autoclassify`` list and items with no
        description.
        """
        entries, skip_phrases = self._load_taxonomy_entries()
        slugs = [e["slug"] for e in entries]
        if not slugs:
            # No taxonomy → no suggestions. Named, so the caller can say
            # WHY nothing happened instead of reporting a silent success.
            return ([], {"unplaced": [], "invented_slugs": [], "reason": "no_taxonomy"})
        # Filter to lines that need classification
        candidates: list[tuple[int, LineItem]] = []
        for idx, item in enumerate(draft.items):
            if needs_classification(item, skip_phrases):
                candidates.append((idx, item))
        if not candidates:
            # Nothing left to classify — the layers above covered every
            # line. A genuine success, not a silent one.
            return ([], {"unplaced": [], "invented_slugs": []})

        # Build a compact prompt: numbered items + taxonomy list
        lines = [
            f"{i}. {item.description}"
            for i, (_, item) in enumerate(candidates)
        ]
        items_block = "\n".join(lines)
        taxonomy_block = self._taxonomy_block(entries)
        merchant_hint = (
            f"\nMerchant: {draft.merchant_slug}" if draft.merchant_slug else ""
        )

        # Use skill's prompt body if available, else the engine fallback.
        system = self._llm_categorize_prompt()
        user = (
            f"Categories (use the descriptions to decide — they are the "
            f"user's own definitions of each bucket):\n{taxonomy_block}\n\n"
            f"Currency: {draft.currency}{merchant_hint}\n\n"
            f"Line items:\n{items_block}\n\n"
            "Return ONLY the JSON object."
        )

        # LLM exceptions bubble up to ``suggest_all``'s outer try/except
        # so the call registers in ``skipped_reasons`` for observability.
        # Layer A's prior writes are already persisted — a Layer B crash
        # never invalidates them.
        from agntspace.llm.base import Message
        # Honor the `finance-categorize` model slot (free-model routing). The
        # router is post-wired in main.py (mirrors ReceiptIngest); None → the
        # provider's configured model, byte-identical to pre-slot behavior. The
        # RoutingProvider facade handles cross-provider routing transparently.
        _router = getattr(self, "_model_router", None)
        _fin_model = (
            (model or "").strip()
            or (_router.assigned_model_for(slot="finance-categorize") if _router else None)
            or None
        )
        resp = await self._llm.complete(
            messages=[Message(role="user", content=user)],
            system=system,
            max_tokens=512,
            temperature=0.0,
            model=_fin_model,
        )

        mapping = _parse_index_to_slug_json(resp.content if resp else "")
        if not mapping:
            # The model placed nothing. That is a real outcome, not an
            # error — every candidate stays uncategorised and is reported
            # as such, so the caller can say so instead of showing a
            # receipt full of empty dropdowns with no explanation.
            return ([], {
                "unplaced": [item.description for _, item in candidates],
                "invented_slugs": [],
            })

        valid_slugs = set(slugs)
        applied: list[dict] = []
        invented: list[str] = []
        for prompt_idx, slug in mapping.items():
            if slug not in valid_slugs:
                # A slug that is not in the taxonomy cannot be applied — but
                # it is NOT nothing. Repeatedly asking for the same missing
                # bucket is the model telling us the taxonomy has a hole,
                # which is a Rule 21 gap signal, not a line to drop in
                # silence. Recorded here, reported by the caller.
                invented.append(slug)
                continue
            if prompt_idx < 0 or prompt_idx >= len(candidates):
                continue
            _, item = candidates[prompt_idx]
            if commit:
                ok = await self._ledger.update_line_item(
                    item.item_id,
                    category_slug=slug,
                    category_source="llm",
                )
                if not ok:
                    continue
            applied.append({
                "item_id": item.item_id,
                "category_slug": slug,
                "source": "llm",
            })

        # What the model could NOT place. Returned, never swallowed and
        # never stashed on self (this engine is one shared instance — two
        # concurrent drafts would read each other's diagnostics). These are
        # the lines the user then categorizes by hand, so a run that leaves
        # eight of nine empty must say so instead of looking like a success
        # (Rule 20 — the count is what was measured).
        placed = {s["item_id"] for s in applied}
        diagnostics = {
            "unplaced": [
                item.description for _, item in candidates
                if item.item_id not in placed
            ],
            "invented_slugs": sorted(set(invented)),
        }
        return applied, diagnostics

    def _llm_categorize_prompt(self) -> str:
        """Return the system prompt for the LLM categorize call.

        Skill YAML override: ``transaction-categorize.categories.llm_prompt``
        (a string). Falls back to the engine constant when missing.
        """
        if self._skills is None:
            return _LLM_CATEGORIZE_FALLBACK
        try:
            cfg = self._skills.get_skill_config("transaction-categorize", "categories")
        except Exception:
            return _LLM_CATEGORIZE_FALLBACK
        if not isinstance(cfg, dict):
            return _LLM_CATEGORIZE_FALLBACK
        prompt = cfg.get("llm_prompt")
        if isinstance(prompt, str) and prompt.strip():
            return prompt
        return _LLM_CATEGORIZE_FALLBACK

    async def _suggest_project_from_keywords(
        self, draft: Transaction, *, commit: bool = True,
    ) -> dict | None:
        """Match item descriptions / merchant name against project slugs.

        Conservative: requires a token of ≥4 chars from the project slug
        to appear in some signal text. Single-token weak matches are
        skipped (would attribute every "data" line to a "data-pipeline"
        project). Returns the highest-scoring match or None.
        """
        if self._projects is None:
            return None
        # Don't override transaction-level project that's already set
        if draft.project_slug:
            return None
        try:
            projects = self._projects.list_projects(status_filter="active")
        except Exception:
            log.exception("project_keywords: list_projects failed")
            return None
        if not projects:
            return None

        signal = " ".join([
            draft.merchant_slug or "",
            *(item.description or "" for item in draft.items),
        ]).lower()
        if not signal.strip():
            return None

        # Score each project by counting keyword hits. Multi-word slugs
        # get more chances to match.
        scores: list[tuple[str, int]] = []
        for proj in projects:
            slug = (proj.get("slug") or proj.get("name") or "").lower().strip()
            if not slug:
                continue
            tokens = [
                t for t in re.split(r"[-_\s]+", slug)
                if len(t) >= _MIN_PROJECT_KEYWORD_LEN
            ]
            if not tokens:
                continue
            hits = sum(1 for t in tokens if t in signal)
            if hits == 0:
                continue
            scores.append((slug, hits))

        if not scores:
            return None
        # Highest hits wins; tie → first one
        scores.sort(key=lambda x: -x[1])
        top_slug, top_hits = scores[0]
        # Require at least one token hit; keyword-only attribution is
        # speculative so we DON'T mark it high-confidence — the UI will
        # still show the chip with a "suggested" badge, and the user can
        # accept or override before approval.
        if commit:
            ok = await self._ledger.update_transaction_meta(
                draft.txn_id,
                project_slug=top_slug,
                project_source="llm",
            )
            if not ok:
                return None
        return {"project_slug": top_slug, "source": "llm", "hits": top_hits}


# ────────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────────
def _parse_index_to_slug_json(text: str) -> dict[int, str]:
    """Parse the LLM's {"<index>": "<slug>", ...} reply.

    Robust to: leading/trailing prose, markdown fences, non-integer keys
    (skipped), non-string values (skipped).
    """
    if not text:
        return {}
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        return {}
    try:
        parsed = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError:
        return {}
    if not isinstance(parsed, dict):
        return {}
    out: dict[int, str] = {}
    for key, value in parsed.items():
        try:
            idx = int(key)
        except (TypeError, ValueError):
            continue
        if not isinstance(value, str):
            continue
        slug = value.strip().lower()
        if slug:
            out[idx] = slug
    return out


__all__ = ["SuggestionEngine", "category_refreshable"]
