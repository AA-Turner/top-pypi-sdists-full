"""Attachment intent — what is this picture FOR, when no rule can answer?

:mod:`agntspace.channels.attachment_routing` answers "where does this
attachment go?" with three deterministic tiers: an explicit chat directive,
a multilingual cue-phrase match on the caption, and a default. That covers
the cases someone can enumerate in a YAML file. It cannot cover intent,
and on 2026-08-16 the gap was measured on a real message::

    user:  [photo of BILTEMA saw chain packaging]  caption: "To buy"
    agent: That doesn't look like a receipt, so I haven't made a
           transaction from it. … Reply with where it belongs.

Every layer did its job. ``"To buy"`` is in no cue list and is not a project
name, so routing fell to ``default_destination: finance``; the vision model
read the image *correctly* and refused it as not-a-receipt; the reply was
honest. And the outcome was still that a person who had said what they
wanted was asked to say it again, in a vocabulary the system had never
taught them. The owner's verdict — *"why is the app so clueless?"* — is the
right one, and the answer is that **nothing in that path ever asked what the
photo was for.** The caption was matched, never read.

This module is the tier that asks. It is deliberately the LAST resort before
the default, because the tiers above it are free, instant, and already
correct when they fire — a LOCK the owner set must never be second-guessed
by a model.

Two entry shapes, one prompt:

* **Vision** — image bytes + caption. Used when a caption exists but no rule
  matched. This is the tier that fixes the case above.
* **Text** — a DESCRIPTION of the image + caption, no image. Used to re-route
  after the receipt extractor has already refused a photo: its
  ``not_a_receipt`` reason *is* an accurate description of the image ("a
  photo of BILTEMA saw chain packaging"), and re-classifying from it costs
  **no second vision call**. Discarding that sentence into an error string
  was the single most wasteful thing the old path did.

Three properties are load-bearing, and each exists because the alternative
is a lie the user cannot see:

1. **It never invents a target.** A returned project/KB slug must appear in
   the candidate list the caller passed. An unmatched name degrades to
   ``target=""`` (the destination's fallback inbox), never to a plausible
   guess (Rule 16).
2. **It never invents a destination.** The verdict is intersected with the
   destinations the ROUTER can actually execute *and* the ones this config
   enables. A destination with no delivery path is a button that does
   nothing (Rule 26).
3. **It returns ``None`` rather than a weak answer.** Below the confidence
   floor, on a timeout, on malformed JSON, on an empty completion — the
   caller falls through to exactly today's behaviour. This tier can only
   ever *add* correct routes; it cannot make the system worse than the day
   before it shipped.

Everything tunable is in ``_meta/attachment-routing/config/routing.yaml``
under ``intent_classifier`` (Rule 12) — the prompt included. The Python here
is an engine: it builds the call, validates the answer, and refuses the
unusable.
"""

from __future__ import annotations

import asyncio
import base64
import logging
from dataclasses import dataclass
from typing import Any

# Same package, same problem shape (an LLM classifier that must degrade to a
# deterministic path). Reusing its extractor keeps ONE implementation of
# "pull JSON out of a model that was asked for JSON only" in `channels/`
# rather than adding a sixth copy to the codebase.
from agntspace.channels.urgent_classifier import _extract_json_object

log = logging.getLogger(__name__)

# Where the classifier's knobs live inside the routing skill's YAML. ONE
# config file for the whole routing decision: a second file would mean a
# second hand-kept copy of the destination list, which is the recurring
# drift this codebase keeps paying for.
_CONFIG_BLOCK = "intent_classifier"

# Categories an `open_loop` verdict may carry — the closed set
# `capture_open_loop` already accepts. An unknown value degrades to "" and
# the open-loops engine auto-classifies from the item wording, which is the
# same path the chat tool takes when it omits the field.
_LOOP_CATEGORIES = frozenset({"shopping", "todo", "followup"})  # arch:deterministic — mirrors capture_open_loop's enum

_EXT_MEDIA_TYPES = {  # arch:deterministic — image formats the vision path accepts; mirrors finance/ingest.py::_IMAGE_EXTS
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".heic": "image/jpeg",
    ".gif": "image/gif",
}

_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — engine fallback for missing/broken YAML; mirrors the shipped routing.yaml
    "enabled": True,
    # A photo with NO caption is the canonical drop-a-receipt flow. Asking a
    # model about it would spend a vision call per receipt to re-derive the
    # answer the default already has right. The `not_a_receipt` re-route
    # covers captionless non-receipts for free, after the fact.
    "require_caption": True,
    "min_confidence": 0.6,
    "timeout_seconds": 45.0,
    # A CEILING, not an allocation — it costs nothing on calls that never
    # approach it. Sized for the model's REASONING, not for the ~120 bytes of
    # JSON: a starved reasoning model returns an EMPTY completion, not
    # truncated JSON, so under-sizing this reads as "the model failed" and
    # gets chased into the prompt. (Measured twice on the receipt extractor —
    # see the output-budget note in CLAUDE.md's Development Notes.)
    "max_tokens": 16384,
    "temperature": 0.1,
    "destinations": ["open_loop", "project", "knowledge", "finance"],
    "prompt_template": (
        "You are routing ONE inbound attachment for a personal AI assistant. "
        "Decide what the user wants done with it.\n\n"
        "The user's caption: \"{caption}\"\n"
        "{shows_line}"
        "\nDestinations you may choose:\n{destinations}\n"
        "\n{candidates}\n"
        "Rules:\n"
        "- The caption is the strongest signal — it is what the user actually said.\n"
        "- `target` MUST be copied exactly from the candidate slugs listed above, "
        "or be an empty string. NEVER invent one.\n"
        "- For `open_loop`, write `item_text` as a short actionable item combining "
        "the caption's intent with what the image shows (e.g. caption \"To buy\" + "
        "a photo of saw chain -> \"buy saw chain\"). Name the specific product or "
        "brand when it is legible. Write it in the SAME LANGUAGE as the caption.\n"
        "- `confidence` is your honest probability (0.0-1.0) that this destination "
        "is what the user meant. Use a LOW value when the caption is ambiguous; "
        "a wrong confident answer is worse than an admitted uncertain one.\n"
        "- `shows` is one short factual sentence describing the image itself.\n\n"
        "Respond with ONLY JSON (no preamble, no code fence):\n"
        "{{\"destination\": \"<one of the destination names>\", "
        "\"target\": \"<candidate slug or empty string>\", "
        "\"item_text\": \"<only for open_loop, else empty string>\", "
        "\"category\": \"<shopping|todo|followup, only for open_loop>\", "
        "\"confidence\": 0.0, "
        "\"shows\": \"<one sentence>\", "
        "\"reason\": \"<one short sentence: why this destination>\"}}"
    ),
}


@dataclass(frozen=True)
class IntentVerdict:
    """One model judgment about what an attachment is for.

    Frozen: the caller attributes a route to this verdict and reports it to
    the user, so it must not be mutable after the fact.
    """

    destination: str
    target: str = ""
    target_label: str = ""
    item_text: str = ""
    category: str = ""
    confidence: float = 0.0
    shows: str = ""
    reason: str = ""
    # "vision" when the model saw the image, "text" when it was re-classified
    # from a description the receipt extractor had already produced. Surfaced
    # in the activity event so the two paths are distinguishable in the log.
    mode: str = "vision"


def resolve_intent_config(router: Any) -> dict[str, Any]:
    """The ``intent_classifier`` block, merged over the engine fallback.

    A partial YAML block still works — only declared keys override — so a
    config that sets nothing but ``min_confidence`` keeps the shipped prompt.
    Any failure yields the fallback: a broken skill file must degrade this
    tier to "disabled-ish defaults", never take down the channel handler that
    is trying to file a photo.
    """
    merged = dict(_FALLBACK_CONFIG)
    if router is None:
        return merged
    try:
        block = (router.config() or {}).get(_CONFIG_BLOCK)
    except Exception:
        log.debug("attachment-intent: router config unreadable", exc_info=True)
        return merged
    if not isinstance(block, dict):
        return merged
    for k, v in block.items():
        if v is not None:
            merged[k] = v
    return merged


def media_type_for(ext: str) -> str:
    """MIME type for an attachment extension, defaulting to JPEG.

    Telegram photos are always JPEG; the map exists for the document path,
    which carries the user's original file.
    """
    return _EXT_MEDIA_TYPES.get(str(ext or "").lower(), "image/jpeg")


class AttachmentIntentClassifier:
    """Asks a model what an attachment is for, and refuses unusable answers.

    Fail-soft at every boundary by construction: every public method returns
    ``None`` instead of raising, because its caller is a webhook handler
    holding a user's photo. A classifier that throws would lose the file; a
    classifier that returns ``None`` loses nothing at all — the caller
    proceeds exactly as it did before this tier existed.
    """

    def __init__(
        self, llm: Any, router: Any, *, activity: Any = None,
        model_router: Any = None,
    ) -> None:
        self._llm = llm
        self._router = router
        self._activity = activity
        # ModelRouter (optional) — lets the image-classify call ride the
        # turn's own vision-capable model instead of the facade's active
        # provider (llm/vision_route.py; the web WS describe shares the
        # same rule). None → provider default, the pre-2026-08-27 behavior.
        self._model_router = model_router

    # ── availability ────────────────────────────────────────────────

    def enabled(self) -> bool:
        """Whether this tier may run at all.

        Requires both the YAML switch and a wired LLM: an ``enabled: true``
        with no provider is a tier that would silently never fire, which is
        the dead-substrate failure mode (a config that claims a capability
        nothing delivers).
        """
        if self._llm is None:
            return False
        return bool(resolve_intent_config(self._router).get("enabled", True))

    def allowed_destinations(self) -> tuple[str, ...]:
        """Destinations this tier may return.

        The intersection of what the YAML enables and what the ROUTER can
        execute. Widening the YAML list alone cannot conjure a destination
        the channel has no delivery path for.
        """
        cfg = resolve_intent_config(self._router)
        declared = cfg.get("destinations")
        if not isinstance(declared, list):
            declared = list(_FALLBACK_CONFIG["destinations"])
        try:
            executable = set(self._router.destinations() or {})
        except Exception:
            log.debug("attachment-intent: destination lookup failed", exc_info=True)
            return ()
        return tuple(
            d for x in declared
            if (d := str(x).strip().lower()) in executable
        )

    # ── classification ──────────────────────────────────────────────

    async def classify(
        self,
        *,
        caption: str,
        image_bytes: bytes | None = None,
        ext: str = "",
        description: str = "",
        candidates: dict[str, list[dict]] | None = None,
    ) -> IntentVerdict | None:
        """Best verdict for this attachment, or ``None`` to fall through.

        Pass ``image_bytes`` for the vision path, or ``description`` alone to
        re-classify from a reading something else already produced. Passing
        neither is a programming error and yields ``None`` rather than a
        model call about nothing.
        """
        if not self.enabled():
            return None
        cfg = resolve_intent_config(self._router)
        caption = str(caption or "").strip()
        description = str(description or "").strip()

        if image_bytes is None and not description:
            return None
        # `require_caption` gates the EXPENSIVE path only. Its whole purpose
        # is to avoid spending a vision call per captionless receipt to
        # re-derive what the default already gets right — so it must not also
        # block the text path, which is re-reading a description something
        # else already paid for. Applying it there would leave every
        # captionless non-receipt (the photo of a lock) dead-ending exactly
        # as it did before this module existed.
        if (
            image_bytes is not None
            and not caption
            and bool(cfg.get("require_caption", True))
        ):
            return None

        destinations = self.allowed_destinations()
        if not destinations:
            return None

        candidates = candidates or {}
        prompt = self._build_prompt(
            cfg, caption=caption, description=description,
            destinations=destinations, candidates=candidates,
        )
        mode = "vision" if image_bytes is not None else "text"

        raw = await self._call(cfg, prompt, image_bytes, ext, mode)
        if raw is None:
            return None
        data = _extract_json_object(raw)
        if data is None:
            log.info(
                "attachment-intent: model returned no parseable JSON (%d chars, mode=%s)",
                len(raw), mode,
            )
            self._emit_failure("unparseable_response", mode, {"chars": len(raw)})
            return None
        return self._validate(data, destinations, candidates, cfg, mode)

    async def _call(
        self, cfg: dict, prompt: str, image_bytes: bytes | None, ext: str, mode: str,
    ) -> str | None:
        """One bounded model call. ``None`` on any failure.

        Never raises: a routing hint is not worth losing the user's photo
        over. Every failure is logged AND emitted as an activity event, so a
        classifier that has quietly stopped working is visible rather than
        looking like a system that simply never routes anything (Rule 12's
        "no silent fallbacks").
        """
        timeout = _positive_float(cfg.get("timeout_seconds"), 45.0)
        max_tokens = _positive_int(cfg.get("max_tokens"), 16384)
        temperature = _positive_float(cfg.get("temperature"), 0.1, minimum=0.0)
        try:
            if image_bytes is not None:
                from agntspace.llm.base import ImageContent

                image = ImageContent(
                    base64_data=base64.b64encode(image_bytes).decode("ascii"),
                    media_type=media_type_for(ext),
                )
                from agntspace.llm.vision_route import resolve_turn_vision_model

                resp = await asyncio.wait_for(
                    self._llm.complete_vision(
                        prompt=prompt, images=[image],
                        max_tokens=max_tokens, temperature=temperature,
                        model=resolve_turn_vision_model(self._model_router),
                    ),
                    timeout=timeout,
                )
            else:
                from agntspace.llm.base import Message

                resp = await asyncio.wait_for(
                    self._llm.complete(
                        messages=[Message(role="user", content=prompt)],
                        max_tokens=max_tokens, temperature=temperature,
                    ),
                    timeout=timeout,
                )
        except TimeoutError:
            log.info("attachment-intent: classifier timed out after %.0fs", timeout)
            self._emit_failure("timeout", mode, {"timeout_seconds": timeout})
            return None
        except Exception as exc:
            # Includes VisionUnavailableError — no vision model installed is a
            # real, common state on a local-only vault, and it must degrade to
            # today's routing rather than to an error in the user's chat.
            log.info("attachment-intent: classifier call failed: %s", exc)
            self._emit_failure("call_failed", mode, {"error": str(exc)[:200]})
            return None
        content = str(getattr(resp, "content", "") or "").strip()
        if not content:
            # The signature of a reasoning model starved by max_tokens: an
            # EMPTY completion, never truncated JSON. Named explicitly so the
            # next person reads "raise the ceiling", not "fix the prompt".
            log.info(
                "attachment-intent: empty completion at max_tokens=%d "
                "(reasoning may have consumed the whole budget)", max_tokens,
            )
            self._emit_failure("empty_response", mode, {"max_tokens": max_tokens})
            return None
        return content

    # ── prompt assembly ─────────────────────────────────────────────

    def _build_prompt(
        self,
        cfg: dict,
        *,
        caption: str,
        description: str,
        destinations: tuple[str, ...],
        candidates: dict[str, list[dict]],
    ) -> str:
        """Render the YAML template. Falls back to the shipped template when
        the configured one is unusable (missing a placeholder, wrong type) —
        a broken template must not silently send an empty prompt to a model
        and get a confident answer about nothing."""
        template = cfg.get("prompt_template")
        if not isinstance(template, str) or not template.strip():
            template = str(_FALLBACK_CONFIG["prompt_template"])
        fields = {
            "caption": caption or "(no caption)",
            "shows_line": (
                f"What the image shows: {description}\n" if description else ""
            ),
            "destinations": self._render_destinations(destinations),
            "candidates": self._render_candidates(destinations, candidates),
        }
        try:
            return template.format(**fields)
        except (KeyError, IndexError, ValueError):
            log.warning(
                "attachment-intent: configured prompt_template is unusable — "
                "using the shipped default", exc_info=True,
            )
            return str(_FALLBACK_CONFIG["prompt_template"]).format(**fields)

    def _render_destinations(self, destinations: tuple[str, ...]) -> str:
        """One line per destination, using the YAML's own label + description
        so the model is told what a destination MEANS in the same words the
        user's reply will use."""
        specs = {}
        try:
            specs = self._router.destinations() or {}
        except Exception:
            log.debug("attachment-intent: destination specs unreadable", exc_info=True)
        lines = []
        for name in destinations:
            spec = specs.get(name) or {}
            desc = str(spec.get("description") or spec.get("label") or name)
            lines.append(f"- {name}: {desc}")
        return "\n".join(lines)

    def _render_candidates(
        self, destinations: tuple[str, ...], candidates: dict[str, list[dict]],
    ) -> str:
        """The real projects / knowledge bases, by slug and title.

        Only for destinations that actually take a target. When there are
        none, say so explicitly rather than omitting the section — a model
        shown no list is far likelier to invent a plausible slug than one
        told the list is empty.
        """
        blocks: list[str] = []
        for name in destinations:
            rows = candidates.get(name) or []
            if not rows:
                continue
            listed = ", ".join(
                f"{r.get('slug')} ({r.get('title')})" if r.get("title") else str(r.get("slug"))
                for r in rows if r.get("slug")
            )
            if listed:
                blocks.append(f"Valid `target` slugs for {name}: {listed}")
        if not blocks:
            return "There are no named projects or knowledge bases — leave `target` empty."
        return "\n".join(blocks)

    # ── validation ──────────────────────────────────────────────────

    def _validate(
        self,
        data: dict,
        destinations: tuple[str, ...],
        candidates: dict[str, list[dict]],
        cfg: dict,
        mode: str,
    ) -> IntentVerdict | None:
        """Turn the model's dict into a verdict, or reject it.

        Everything the model said is treated as a proposal. The destination
        must be one we can execute, the target must be a slug that really
        exists, and the confidence must clear the floor. Rejection is a
        first-class outcome, not an error.
        """
        destination = str(data.get("destination") or "").strip().lower()
        if destination not in destinations:
            log.info(
                "attachment-intent: rejected destination %r (allowed: %s)",
                destination, ", ".join(destinations) or "none",
            )
            return None

        confidence = _clamp_confidence(data.get("confidence"))
        floor = _positive_float(cfg.get("min_confidence"), 0.6, minimum=0.0)
        if confidence < floor:
            log.info(
                "attachment-intent: %s at confidence %.2f below floor %.2f — "
                "falling through to the default route",
                destination, confidence, floor,
            )
            return None

        # A target must EXIST. The model is shown the real slugs, but a model
        # that returns "boat-felicia" for a vault holding "boalife-felicia" is
        # not close enough — a file in a project that does not exist is lost.
        target, target_label = self._match_target(
            str(data.get("target") or "").strip(),
            candidates.get(destination) or [],
        )

        category = str(data.get("category") or "").strip().lower()
        if category not in _LOOP_CATEGORIES:
            category = ""  # let the open-loops engine classify from the wording

        item_text = str(data.get("item_text") or "").strip()
        if destination == "open_loop" and not item_text:
            # The whole point of this destination is the item. Without one
            # there is nothing to add to the list, and filing the photo alone
            # would be a capture the user is told about but cannot see.
            log.info("attachment-intent: open_loop verdict carried no item_text — rejected")
            return None

        verdict = IntentVerdict(
            destination=destination,
            target=target,
            target_label=target_label,
            item_text=item_text,
            category=category,
            confidence=confidence,
            shows=str(data.get("shows") or "").strip(),
            reason=str(data.get("reason") or "").strip(),
            mode=mode,
        )
        self._emit_verdict(verdict)
        return verdict

    def _match_target(
        self, proposed: str, rows: list[dict],
    ) -> tuple[str, str]:
        """``(slug, title)`` for a proposed target, or ``("", "")``.

        Exact slug match first, then a title match, both accent-folded
        through the ONE slug generator so "Älvsala" folds identically on both
        sides. Anything else is dropped — the destination's fallback inbox is
        honest, an invented project is not.
        """
        if not proposed or not rows:
            return ("", "")
        from agntspace.text.slug import ascii_slug

        wanted = ascii_slug(proposed)
        if not wanted:
            return ("", "")
        for row in rows:
            slug = str((row or {}).get("slug") or "").strip()
            if slug and ascii_slug(slug) == wanted:
                return (slug, str(row.get("title") or "").strip() or slug)
        for row in rows:
            slug = str((row or {}).get("slug") or "").strip()
            title = str((row or {}).get("title") or "").strip()
            if slug and title and ascii_slug(title) == wanted:
                return (slug, title)
        log.info(
            "attachment-intent: proposed target %r matches no real candidate — "
            "using the destination's fallback inbox", proposed,
        )
        return ("", "")

    # ── observability ───────────────────────────────────────────────

    def _emit_verdict(self, verdict: IntentVerdict) -> None:
        self._emit(
            "attachment_intent_classified",
            f"Attachment read as {verdict.destination}"
            + (f" ({verdict.target_label or verdict.target})" if verdict.target else "")
            + f" at {verdict.confidence:.0%} confidence",
            {
                "destination": verdict.destination,
                "target": verdict.target,
                "confidence": verdict.confidence,
                "shows": verdict.shows,
                "reason": verdict.reason,
                "mode": verdict.mode,
            },
            "low",
        )

    def _emit_failure(self, kind: str, mode: str, details: dict) -> None:
        """A classifier that stopped working must be visible.

        Medium importance, deliberately: this tier failing is invisible from
        the outside — routing simply reverts to the default and looks like a
        system that never learned to route, which is the exact confusion this
        module exists to end.
        """
        self._emit(
            "attachment_intent_failed",
            f"Attachment intent classifier failed ({kind}) — used the default route",
            {"kind": kind, "mode": mode, **details},
            "medium",
        )

    def _emit(self, action: str, summary: str, details: dict, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="attachment_routing",
                action=action,
                summary=summary,
                details=details,
                importance=importance,
            )
        except Exception:
            log.debug("attachment-intent activity emit failed", exc_info=True)


# ── small numeric helpers ───────────────────────────────────────────


def _positive_float(value: Any, default: float, *, minimum: float = 0.001) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return default
    return out if out >= minimum else default


def _positive_int(value: Any, default: int) -> int:
    try:
        out = int(value)
    except (TypeError, ValueError):
        return default
    return out if out > 0 else default


def _clamp_confidence(value: Any) -> float:
    """Confidence as a number in [0, 1].

    A model that answers ``"high"`` or ``85`` instead of ``0.85`` must not
    become an accidental 0.0 (silently disabling the tier) or an accidental
    85.0 (silently defeating the floor). Percentages are folded; anything
    unparseable is 0.0, which fails closed to the default route.
    """
    try:
        out = float(value)
    except (TypeError, ValueError):
        return 0.0
    if out > 1.0:
        out = out / 100.0 if out <= 100.0 else 1.0
    return max(0.0, min(1.0, out))
