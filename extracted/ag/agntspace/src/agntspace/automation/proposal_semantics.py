"""Proposal semantics — what each /proposals button actually does.

Rule 21 turns every observed gap into a proposal. Rule 26 says a user facing a
problem must be told the cause, what they can do, and what needs code. This
module is where those meet: it resolves a proposal ``kind`` to the honest verb
and effect for its two buttons, plus the same ``manual`` / ``code`` remedy
vocabulary every other failure surface uses.

Why it exists: ``/proposals`` rendered two unlabelled verbs. For an
acknowledge-only kind such as ``feature_liveness``, Approve and Reject call the
*same* backend function and neither repairs anything. Worse, ``redundant_edge``
and ``stale_triple`` are **inverted** — Reject is the action, Approve means
"leave it alone" — so the default verbs invited the opposite of the intent.

All strategy lives in ``_meta/proposal-semantics/config/kinds.yaml`` (Rule 12).
This module is the deterministic engine: pure functions, no LLM, no network.

The design deliberately mirrors ``remediation.py`` and **imports its ``Remedy``
dataclass and its wired-action vocabulary** rather than restating them. Two
independent definitions of "what may a remedy look like" would be free to
diverge, and the whole point of both substrates is that one problem gets one
answer everywhere.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from agntspace.automation.remediation import (
    _VALID_KINDS,
    _WIRED_ACTIONS,
    Remedy,
    _collapse,
    with_prompt_ref,
)

log = logging.getLogger(__name__)

_SKILL = "proposal-semantics"


@dataclass(frozen=True)
class ButtonSemantics:
    """One button: the verb on it and what pressing it really does."""

    verb: str
    effect: str = ""

    @property
    def offered(self) -> bool:
        """False when this kind deliberately offers no such button.

        ``rejected_belief`` is the live case — the belief is already rejected,
        so a second rejection has nothing to do and the YAML leaves the verb
        empty rather than inventing one.
        """
        return bool(self.verb)

    def as_dict(self) -> dict[str, Any]:
        return {"verb": self.verb, "effect": self.effect, "offered": self.offered}


@dataclass(frozen=True)
class KindSemantics:
    """Everything the card needs to describe one proposal kind honestly."""

    kind: str
    label: str
    detector_driven: bool
    approve: ButtonSemantics
    reject: ButtonSemantics
    # Optional third button for kinds whose approve step encodes a CHOICE the
    # detector had to guess. Without one, a user who agrees with the FINDING
    # but not the guess can only Reject — which discards both, and cools the
    # pair down as if the finding were wrong. None for every other kind; the
    # card then renders two buttons exactly as before.
    alternate: ButtonSemantics | None = None
    remedies: tuple[Remedy, ...] = ()
    # How many of this kind the unified inbox carries at once. None = all.
    # A volume threshold that decides what a user sees is strategy, so it
    # lives in the YAML beside the rest of the kind's presentation (Rule 12).
    inbox_cap: int | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "label": self.label,
            "detector_driven": self.detector_driven,
            "approve": self.approve.as_dict(),
            "reject": self.reject.as_dict(),
            # Always present, so a consumer reads one shape whether or not the
            # kind has a third action. `offered: false` is the honest empty
            # value; omitting the key entirely would make "old backend" and
            # "no alternate" indistinguishable at the card.
            "alternate": (
                self.alternate.as_dict()
                if self.alternate
                else ButtonSemantics("", "").as_dict()
            ),
            "remedies": [r.as_dict() for r in self.remedies],
        }


class ProposalSemanticsCatalog:
    """Loads ``kinds.yaml`` once and answers ``for_kind()`` from memory.

    Construct with a ``SkillLoader``-shaped object exposing
    ``load_skill_config_file(skill, filename)``. Passing ``None`` yields a
    catalog that knows nothing — honest at runtime, convenient in tests.
    """

    def __init__(self, skills: Any | None) -> None:
        self._skills = skills
        self._kinds: dict[str, KindSemantics] = {}
        self._loaded = False

    # ------------------------------------------------------------ loading

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        if self._skills is None:
            return
        try:
            raw = self._skills.load_skill_config_file(_SKILL, "kinds.yaml")
        except Exception:
            log.exception("proposal-semantics: failed to read kinds.yaml")
            return
        self._kinds = self._parse(raw)

    def _parse(self, raw: Any) -> dict[str, KindSemantics]:
        if not isinstance(raw, dict):
            log.error("proposal-semantics: kinds.yaml is not a mapping — ignoring")
            return {}
        entries = raw.get("kinds")
        if not isinstance(entries, dict) or not entries:
            log.error("proposal-semantics: kinds.yaml has no `kinds` map — ignoring")
            return {}

        out: dict[str, KindSemantics] = {}
        for key, entry in entries.items():
            parsed = self._parse_kind(str(key), entry)
            if parsed is not None:
                out[parsed.kind] = parsed
        return out

    def _parse_kind(self, kind: str, entry: Any) -> KindSemantics | None:
        """Parse one entry. A malformed one is skipped, never fatal.

        A missing ``approve.effect`` is a hard skip rather than a blank
        rendering: the effect sentence is the entire reason this substrate
        exists, and a card that shows a verb with no explanation is the
        silent surface Rule 26 forbids.
        """
        if not kind or not isinstance(entry, dict):
            log.warning("proposal-semantics: skipping malformed entry %r", kind)
            return None

        approve = self._parse_button(entry.get("approve"))
        if approve is None or not approve.effect:
            log.warning(
                "proposal-semantics: kind %r has no usable approve.effect — skipped",
                kind,
            )
            return None
        reject = self._parse_button(entry.get("reject")) or ButtonSemantics("", "")

        # Same rule as approve: a verb with no effect sentence is dropped
        # rather than rendered. A third button is the LEAST self-explanatory
        # of the three — "Merge the other way" means nothing without the
        # sentence saying which name then survives.
        alternate = self._parse_button(entry.get("alternate"))
        if alternate is not None and not (alternate.verb and alternate.effect):
            if alternate.verb or alternate.effect:
                log.warning(
                    "proposal-semantics: kind %r has a half-specified alternate "
                    "(verb=%r) — dropping the button",
                    kind,
                    alternate.verb,
                )
            alternate = None

        return KindSemantics(
            kind=kind,
            label=_collapse(entry.get("label")) or kind,
            detector_driven=bool(entry.get("detector_driven", False)),
            approve=approve,
            reject=reject,
            alternate=alternate,
            remedies=self._parse_remedies(entry.get("remedies"), kind),
            inbox_cap=self._parse_cap(entry.get("inbox_cap"), kind),
        )

    @staticmethod
    def _parse_cap(raw: Any, kind: str) -> int | None:
        """A cap must be a positive int. Anything else means "no cap".

        Deliberately NOT defaulting a bad value to some number: a typo that
        silently became a cap would hide proposals with no trace, which is
        the opposite of what the inbox is for.
        """
        if raw is None:
            return None
        try:
            value = int(raw)
        except (TypeError, ValueError):
            log.warning(
                "proposal-semantics: kind %r has a non-numeric inbox_cap %r — "
                "ignoring it and showing every item",
                kind,
                raw,
            )
            return None
        if value <= 0:
            log.warning(
                "proposal-semantics: kind %r has inbox_cap %d — ignoring "
                "(a cap of zero would hide the kind entirely)",
                kind,
                value,
            )
            return None
        return value

    @staticmethod
    def _parse_button(raw: Any) -> ButtonSemantics | None:
        if not isinstance(raw, dict):
            return None
        return ButtonSemantics(
            verb=_collapse(raw.get("verb")),
            effect=_collapse(raw.get("effect")),
        )

    @staticmethod
    def _parse_remedies(raw: Any, kind: str) -> tuple[Remedy, ...]:
        if not isinstance(raw, list):
            return ()
        out: list[Remedy] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            rkind = str(item.get("kind") or "").strip().lower()
            label = _collapse(item.get("label"))
            if rkind not in _VALID_KINDS or not label:
                log.warning(
                    "proposal-semantics: kind %r has a remedy with bad kind/label "
                    "(kind=%r) — dropping it",
                    kind,
                    rkind,
                )
                continue
            action = str(item.get("action") or "").strip()
            if rkind == "auto":
                # Same rule as the failure catalog: an auto remedy whose action
                # has no handler renders a button that silently does nothing,
                # which is worse than no button at all.
                if action not in _WIRED_ACTIONS:
                    log.warning(
                        "proposal-semantics: kind %r declares auto action %r which "
                        "is not wired — dropping the remedy",
                        kind,
                        action,
                    )
                    continue
            else:
                action = ""
            out.append(
                Remedy(
                    kind=rkind,
                    label=label,
                    detail=_collapse(item.get("detail")),
                    action=action,
                )
            )
        return tuple(out)

    # ------------------------------------------------------------ querying

    @property
    def available(self) -> bool:
        self._ensure_loaded()
        return bool(self._kinds)

    def known_kinds(self) -> frozenset[str]:
        self._ensure_loaded()
        return frozenset(self._kinds)

    def inbox_cap(self, kind: str) -> int | None:
        """How many of ``kind`` the unified inbox should carry, or None.

        Read by the aggregator and passed into the loaders, so a loader
        never has to know the policy — it just honours the number and
        reports the TRUE total alongside (Rule 20).
        """
        found = self.for_kind(kind)
        return found.inbox_cap if found else None

    def for_kind(self, kind: str) -> KindSemantics | None:
        """Resolve one kind, or None when the catalog has no entry.

        Returning None rather than a generic fallback is deliberate. A
        made-up "Approve / Reject" description is exactly the kind of
        confident-but-unverified sentence that would send a user to click the
        wrong button on an inverted kind (Rule 16). No entry means the card
        degrades to its previous plain rendering, which is merely unhelpful
        rather than wrong.
        """
        self._ensure_loaded()
        if not kind:
            return None
        return self._kinds.get(str(kind))


def annotate_proposal_semantics(
    rows: list[dict[str, Any]],
    catalog: ProposalSemanticsCatalog | None,
) -> list[dict[str, Any]]:
    """Attach a ``semantics`` block to every proposal row that has one.

    THE shared entry point, mirroring ``annotate_remediation``: every proposal
    surface annotates through this one function so a kind cannot describe
    itself one way in the unified inbox and another way anywhere else.

    Mutates and returns ``rows`` so callers can use it inline. A row that
    already carries ``semantics`` is left alone. ``catalog=None`` leaves rows
    untouched rather than inventing guidance.
    """
    if catalog is None or not rows:
        return rows
    for row in rows:
        if not isinstance(row, dict) or row.get("semantics"):
            continue
        try:
            found = catalog.for_kind(str(row.get("kind") or ""))
        except Exception:
            log.exception("proposal-semantics: lookup failed for a row")
            continue
        if found is None:
            continue
        semantics = found.as_dict()
        if "approve_url" in row and not row.get("approve_url"):
            semantics["approve"] = {**semantics["approve"], "offered": False, "effect": ""}
        if "reject_url" in row and not row.get("reject_url"):
            semantics["reject"] = {**semantics["reject"], "offered": False, "effect": ""}
        # Where each `code` remedy came from, so `POST /api/coding-prompt`
        # can rebuild it from this catalog and this row's own payload.
        ref = {"source": "proposal", "id": found.kind, "proposal_id": str(row.get("id") or "")}
        semantics["remedies"] = [with_prompt_ref(r, ref) for r in semantics["remedies"]]
        row["semantics"] = semantics
    return rows


__all__ = [
    "ButtonSemantics",
    "KindSemantics",
    "ProposalSemanticsCatalog",
    "annotate_proposal_semantics",
]
