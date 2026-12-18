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
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from agntspace.automation.remediation import (
    _VALID_KINDS,
    _WIRED_ACTIONS,
    Remedy,
    _collapse,
    with_prompt_ref,
)

log = logging.getLogger(__name__)

# A remedy link is an in-app address ("/llm", "/settings#settings-computer")
# or an https page. The host part is always literal: a `{placeholder}` can
# only fill a path, query or fragment, so a value from a proposal can never
# send the user to another site.
_HREF_SHAPE = re.compile(r"^(?:/(?!/)|https://[A-Za-z0-9.-]+/)")  # arch:deterministic — URL shape validation, structural
_PLACEHOLDER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")  # arch:deterministic — template slot syntax, structural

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
            href, href_label = _parse_href(item, rkind, kind)
            otherwise = item.get("otherwise")
            if href and isinstance(otherwise, dict):
                other, other_label = _parse_href(otherwise, rkind, kind)
            else:
                other, other_label = "", ""
            out.append(
                Remedy(
                    kind=rkind,
                    label=label,
                    detail=_collapse(item.get("detail")),
                    action=action,
                    href=href,
                    href_label=href_label,
                    href_otherwise=other,
                    href_otherwise_label=other_label,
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


def _parse_href(item: dict, rkind: str, kind: str) -> tuple[str, str]:
    """A remedy's optional link: ``(href, href_label)``, or two empty strings.

    Only a ``manual`` step carries one: it is the user's move, and the link
    is where they make it. ``auto`` steps are buttons already and ``code``
    steps have nowhere in the app to go. A link without its button text, or
    with a shape that could leave the app's host, is dropped (the step still
    renders as text), because a button with no words or a link the user
    cannot predict is worse than none.
    """
    href = str(item.get("href") or "").strip()
    href_label = _collapse(item.get("href_label"))
    if not href:
        return "", ""
    if rkind != "manual":
        log.warning(
            "proposal-semantics: kind %r puts a link on a %r remedy; only manual "
            "steps carry one — dropping the link",
            kind,
            rkind,
        )
        return "", ""
    if not href_label or not _HREF_SHAPE.match(href):
        log.warning(
            "proposal-semantics: kind %r has a remedy link %r with no href_label or "
            "an unsupported shape — dropping the link",
            kind,
            href,
        )
        return "", ""
    return href, href_label


def _row_values(row: dict[str, Any]) -> dict[str, str]:
    """The values a remedy link may name: the proposal's own payload fields.

    A capability proposal nests the detector's fields one level down
    (``row.payload.payload``); other loaders put them on ``row.payload``.
    Both are read, the detector's own level winning. Only scalar values
    count — a list or a mapping is never a URL segment.
    """
    values: dict[str, str] = {}
    outer = row.get("payload")
    layers: list[Any] = [outer]
    if isinstance(outer, dict):
        layers.append(outer.get("payload"))
    for layer in layers:
        if not isinstance(layer, dict):
            continue
        for key, value in layer.items():
            if isinstance(value, bool) or not isinstance(value, (str, int, float)):
                continue
            text = str(value).strip()
            if text:
                values[str(key)] = text
    return values


def _resolve_href(template: str, values: dict[str, str]) -> str:
    """Fill ``{name}`` slots from the row, or return "" if any slot is empty.

    A half-filled link (``/settings#`` or ``github.com//blob``) opens the
    wrong place, so a missing value drops the button rather than rendering
    it. Values are percent-encoded with ``/`` kept, so ``owner/repo`` and a
    file path stay readable in a path.
    """
    missing = False

    def fill(match: re.Match[str]) -> str:
        nonlocal missing
        value = values.get(match.group(1), "")
        if not value:
            missing = True
            return ""
        return quote(value, safe="/")

    resolved = _PLACEHOLDER.sub(fill, template)
    return "" if missing else resolved


def _resolve_remedy_links(remedies: list[dict[str, Any]], row: dict[str, Any]) -> None:
    """Resolve every remedy link of one row in place; drop the unresolvable.

    A remedy may carry a second link (``otherwise``) for a row that lacks a
    value the first one names: a repository that keeps no lessons file yet is
    sent to the form that starts one, not to a file that is not there. The
    card only ever sees the one link that resolved.
    """
    values: dict[str, str] | None = None
    for remedy in remedies:
        other = remedy.pop("href_otherwise", "")
        other_label = remedy.pop("href_otherwise_label", "")
        template = remedy.get("href")
        if not template or not _PLACEHOLDER.search(template):
            continue
        if values is None:
            values = _row_values(row)
        resolved = _resolve_href(template, values)
        if not resolved and other:
            resolved = _resolve_href(other, values)
            if resolved:
                remedy["href_label"] = other_label
        if resolved:
            remedy["href"] = resolved
        else:
            remedy.pop("href", None)
            remedy.pop("href_label", None)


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
        # `as_dict` builds fresh remedy dicts per call, so filling one row's
        # link never leaks into the next row of the same kind.
        _resolve_remedy_links(semantics["remedies"], row)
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
