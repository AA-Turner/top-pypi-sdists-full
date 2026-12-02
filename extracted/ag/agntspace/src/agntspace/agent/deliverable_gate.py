"""The chat front door for multi-step deliverables.

Owner, 2026-09-10: *"the agent silently died … I thought it would spin a team
of agents and work to the end."*

It had not died. A request to research the Nepal floods and build a deck went
to a local 14B model on a 16k-token prompt with ~18 tool definitions attached,
exceeded the 180-second request timeout twice, and the turn had nothing to fall
back on — a chat turn ties the socket, the model call and the deliverable to
one fate. The team machinery (delegation, the workflow catalog, supervisors,
the retrying work queue) was all reachable only THROUGH that call.

This module reads the message BEFORE the first slow call and decides whether it
is a commission rather than a question. When it is, the caller answers in
seconds and hands the work to a work-queue job.

**The engine decides nothing on its own.** Cue vocabularies, guards, the
confirm prompt and timeout, the kind→workflow map, the budget and the
acknowledgement sentences all live in
``defaults/skills/_meta/deliverable-intent/config/intent.yaml`` (Rule 12), in
every language a user might write in (Rule 11).

**It can only ever ADD a fast path.** Every failure mode — disabled, no cues,
no work queue, an unroutable kind, a confirm call that errors or times out —
returns "not a deliverable", and the normal chat path runs exactly as it did
before this module existed. A gate that can swallow a message is worse than no
gate.
"""
from __future__ import annotations

import json
import logging
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

SKILL = "deliverable-intent"
CONFIG_FILE = "intent.yaml"
JOB_TYPE = "deliverable"


@dataclass(frozen=True)
class DeliverableIntent:
    """A request the gate decided to hand to a team job."""

    kind: str                    # "presentation" | "report" | …
    workflow_id: str             # the catalog workflow that produces it
    topic: str                   # what it should be about, in the user's words
    language: str = "en"         # which acknowledgement to use
    matched_noun: str = ""       # why it fired — carried into the decision row
    matched_verb: str = ""
    confirmed_by_model: bool = False


@dataclass(frozen=True)
class GateConfig:
    """The strategy, loaded once. See ``config/intent.yaml``."""

    enabled: bool = True
    # kind -> language -> cues. The kind a request names IS the group its
    # noun matched in; the engine never classifies a word itself.
    nouns: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    verbs: dict[str, list[str]] = field(default_factory=dict)
    capability_prefixes: dict[str, list[str]] = field(default_factory=dict)
    min_words: int = 5
    confirm: dict[str, Any] = field(default_factory=dict)
    kinds: dict[str, str] = field(default_factory=dict)
    artifact_kinds: dict[str, str] = field(default_factory=dict)
    budget: dict[str, Any] = field(default_factory=dict)
    snapshot_cleanup: dict[str, Any] = field(default_factory=dict)
    acknowledgement: dict[str, str] = field(default_factory=dict)
    # What the FINISHED job says. Read by DeliverableJobRunner, not by the
    # gate — same file because it is the same user-facing flow, and splitting
    # it would give one conversation two vocabularies.
    report: dict[str, str] = field(default_factory=dict)
    report_failure: dict[str, str] = field(default_factory=dict)
    deliverable_labels: dict[str, dict[str, str]] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, raw: object) -> GateConfig:
        cfg = raw if isinstance(raw, dict) else {}

        def _langs(key: str) -> dict[str, list[str]]:
            block = cfg.get(key)
            if not isinstance(block, dict):
                return {}
            return {
                str(lang): [str(v) for v in vals if isinstance(v, str) and v]
                for lang, vals in block.items()
                if isinstance(vals, list)
            }

        cues = cfg.get("cues") if isinstance(cfg.get("cues"), dict) else {}
        cue_nouns = cues.get("nouns") if isinstance(cues, dict) else None
        cue_verbs = cues.get("verbs") if isinstance(cues, dict) else None

        def _by_kind(block: object) -> dict[str, dict[str, list[str]]]:
            if not isinstance(block, dict):
                return {}
            return {str(kind): _flatten(langs) for kind, langs in block.items()}

        def _flatten(block: object) -> dict[str, list[str]]:
            if not isinstance(block, dict):
                return {}
            return {
                str(lang): [str(v) for v in vals if isinstance(v, str) and v]
                for lang, vals in block.items()
                if isinstance(vals, list)
            }

        kinds_raw = cfg.get("kinds")
        artifact_kinds_raw = cfg.get("artifact_kinds")
        labels_raw = cfg.get("deliverable_labels")
        return cls(
            enabled=bool(cfg.get("enabled", True)),
            nouns=_by_kind(cue_nouns),
            verbs=_flatten(cue_verbs),
            capability_prefixes=_langs("capability_prefixes"),
            min_words=int(cfg.get("min_words", 5) or 0),
            confirm=cfg.get("confirm") if isinstance(cfg.get("confirm"), dict) else {},
            kinds={str(k): str(v) for k, v in (kinds_raw or {}).items()} if isinstance(kinds_raw, dict) else {},
            artifact_kinds={str(k): str(v) for k, v in artifact_kinds_raw.items()} if isinstance(artifact_kinds_raw, dict) else {},
            budget=cfg.get("budget") if isinstance(cfg.get("budget"), dict) else {},
            snapshot_cleanup=cfg.get("snapshot_cleanup") if isinstance(cfg.get("snapshot_cleanup"), dict) else {},
            acknowledgement={
                str(k): str(v) for k, v in (cfg.get("acknowledgement") or {}).items()
            } if isinstance(cfg.get("acknowledgement"), dict) else {},
            report={
                str(k): str(v) for k, v in (cfg.get("report") or {}).items()
            } if isinstance(cfg.get("report"), dict) else {},
            report_failure={
                str(k): str(v) for k, v in (cfg.get("report_failure") or {}).items()
            } if isinstance(cfg.get("report_failure"), dict) else {},
            deliverable_labels={
                str(lang): {str(k): str(v) for k, v in vals.items()}
                for lang, vals in (labels_raw or {}).items()
                if isinstance(vals, dict)
            } if isinstance(labels_raw, dict) else {},
        )


def load_config(skill_loader: object | None) -> GateConfig:
    """The gate's strategy, from the skill loader, else the shipped file.

    Never an empty config when the shipped file is readable: empty cues mean
    the gate silently never fires, which is the dead-substrate failure this
    codebase keeps paying for.
    """
    raw: object = None
    if skill_loader is not None and hasattr(skill_loader, "load_skill_config_file"):
        try:
            raw = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
        except Exception:
            log.debug("deliverable gate: skill config unreadable", exc_info=True)
            raw = None
    if not isinstance(raw, dict) or not raw:
        try:
            import yaml as _yaml

            from agntspace.setup.init import _find_defaults_dir

            shipped = (
                _find_defaults_dir() / "skills" / "_meta" / SKILL / "config" / CONFIG_FILE
            )
            raw = _yaml.safe_load(shipped.read_text(encoding="utf-8")) or {}
        except Exception:
            log.debug("deliverable gate: shipped config unreadable", exc_info=True)
            raw = {}
    return GateConfig.from_dict(raw)


# ── Pure matching ─────────────────────────────────────────────────────


def fold(text: str) -> str:
    """Lowercase, accent-folded, whitespace-collapsed. Unicode-aware so a
    Cyrillic or CJK message folds the same way a Latin one does (Rule 11)."""
    s = unicodedata.normalize("NFKD", (text or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip()


def _find_cue(folded: str, per_language: dict[str, list[str]]) -> tuple[str, str]:
    """First (language, cue) whose cue appears as a whole phrase. Longest cue
    first so "slide deck" wins over "deck" and reports the better reason."""
    best: tuple[str, str] = ("", "")
    best_len = 0
    for lang, cues in per_language.items():
        for cue in cues:
            c = fold(cue)
            if not c or len(c) <= best_len:
                continue
            if re.search(rf"(?<!\w){re.escape(c)}(?!\w)", folded):
                best, best_len = (lang, cue), len(c)
    return best


def match_cues(message: str, config: GateConfig) -> DeliverableIntent | None:
    """The cheap half: is this shaped like a commission? No model call.

    Returns an intent with an EMPTY topic — only the confirm step (or the
    caller) fills that in. ``None`` means "ordinary message", which is the
    answer for everything this function is not sure about.
    """
    if not config.enabled:
        return None
    text = (message or "").strip()
    if not text:
        return None
    folded = fold(text)
    if len(folded.split()) < max(0, config.min_words):
        return None
    for prefixes in config.capability_prefixes.values():
        for prefix in prefixes:
            if folded.startswith(fold(prefix)):
                return None

    kind, noun_lang, noun = _find_noun(folded, config.nouns)
    if not noun:
        return None
    verb_lang, verb = _find_cue(folded, config.verbs)
    if not verb:
        return None

    workflow_id = config.kinds.get(kind, "")
    if not workflow_id:
        # An unroutable kind must not gate: a job nothing can run is worse
        # than a slow turn.
        return None
    return DeliverableIntent(
        kind=kind,
        workflow_id=workflow_id,
        topic="",
        language=noun_lang or verb_lang or "en",
        matched_noun=noun,
        matched_verb=verb,
    )


def _find_noun(folded: str, by_kind: dict[str, dict[str, list[str]]]) -> tuple[str, str, str]:
    """(kind, language, cue) for the longest deliverable noun in the message.

    The KIND is whichever group the winning cue came from — the vocabulary
    decides, never the engine (Rule 12). Longest-match across all groups, so a
    message naming both ("a report and some slides") is answered by the more
    specific phrase rather than by dict order.
    """
    best: tuple[str, str, str] = ("", "", "")
    best_len = 0
    for kind, per_language in by_kind.items():
        lang, cue = _find_cue(folded, per_language)
        if cue and len(fold(cue)) > best_len:
            best, best_len = (kind, lang, cue), len(fold(cue))
    return best


def acknowledgement(intent: DeliverableIntent, job_id: int, config: GateConfig) -> str:
    """The sentence the agent replies with. Per language, `en` fallback; empty
    when the config carries none, which the caller treats as "do not gate" —
    an unacknowledged job is a job the user never learns about."""
    template = config.acknowledgement.get(intent.language) or config.acknowledgement.get("en") or ""
    if not template:
        return ""
    labels = config.deliverable_labels.get(intent.language) or config.deliverable_labels.get("en") or {}
    label = labels.get(intent.kind, intent.kind)
    topic = (intent.topic or "").strip()
    try:
        return template.format(deliverable=label, topic=topic, job=job_id)
    except Exception:
        log.debug("deliverable gate: acknowledgement template rejected its own keys", exc_info=True)
        return ""


# ── The confirm step (one fast-tier call, hard-bounded) ───────────────


def parse_confirmation(raw: str) -> tuple[bool, str, str]:
    """(is_deliverable, kind, topic) from the classifier's reply.

    Tolerant of a model that wraps its JSON in prose or a fence — but never
    of a model that says nothing useful: anything unparseable is False, which
    routes the message back to the normal chat path.
    """
    text = (raw or "").strip()
    if not text:
        return (False, "", "")
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return (False, "", "")
    try:
        data = json.loads(match.group(0))
    except Exception:
        return (False, "", "")
    if not isinstance(data, dict) or data.get("deliverable") is not True:
        return (False, "", "")
    return (True, str(data.get("kind") or "").strip(), str(data.get("topic") or "").strip())
