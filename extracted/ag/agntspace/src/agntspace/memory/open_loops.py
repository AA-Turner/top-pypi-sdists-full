"""Open loops (intent capture) — Layer C of the input-awareness floor.

The 2026-06-24 recall-floor verify proved that actionable intents like
"To buy at Bauhaus: chain, flower pots" sit in the journal (FTS-indexed) but
never reach retrieval's candidate pool for a vague "what do I need to buy?" —
BM25 ranks news + the user's own past questions higher, and the intent's signal
is diluted by surrounding journal-template prose. The fusion ranker can only
re-rank what the search layers *retrieve*; the intent never arrives to be ranked.

This module extracts those action-items into clean, concentrated open loops so
they become directly retrievable on their own terms.

Skill-driven (Rule 12): the cue phrases + categories live in
``intent-capture/config/cues.yaml`` (multilingual). The engine here owns no
strategy — it only executes the cue matching the skill config declares.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, replace

# The one-url canonical form lives in text/urls.py (shared with the news
# watcher since 2026-10-03); same behaviour, so stored loop keys are unchanged.
from agntspace.text.urls import normalize_url as _normalize_url

log = logging.getLogger(__name__)

# Strip a leading journal bullet + optional "HH:MM —"/"HH:MM -" timestamp prefix:
# "- 18:06 — To buy…" -> "To buy…", "* foo" -> "foo", "- bar" -> "bar".
_BULLET_TS = re.compile(r"^\s*[-*]\s*(?:\d{1,2}:\d{2}\s*[—\-]\s*)?")  # arch:deterministic — journal bullet/timestamp prefix, a structural format token, not content strategy

_DEFAULT_MIN_CHARS = 4

# Degraded-mode default for the rich-note join threshold — cues.yaml `notes:`
# is the source of truth (see `load_note_config`).
_DEFAULT_NOTE_INLINE_CHARS = 400  # arch:deterministic — degraded-mode fallback only


@dataclass(frozen=True)
class OpenLoop:
    """One actionable intent captured from journal-style text."""

    text: str          # the actionable item, lightly cleaned (verbatim wording)
    category: str      # shopping | followup | todo | … (from the cue config)
    source_line: str   # the raw line it was extracted from
    source_date: str = ""  # the journal date it came from (YYYY-MM-DD), if known
    # Which chat turn captured this, and which writer did it. Both writers fire
    # on the SAME turn — the cue scanner when the message lands, the
    # `capture_open_loop` tool seconds later — so these are what let the
    # deliberate capture supersede the automatic scan of the same message rather
    # than twin it. Empty means unknown (journal-sourced, or a row written before
    # these fields existed), and supersede then simply never fires: an unknown
    # turn can never match, so old rows degrade to today's behaviour.
    capture_turn: str = ""
    capture_source: str = ""   # "chat_cue" | "tool" | "" (journal / legacy)


def flatten_cues(cues_config: dict | None) -> dict[str, list[str]]:
    """Flatten the skill's ``{category: {lang: [phrases]}}`` config into
    ``{category: [all phrases, lowercased]}``, preserving category order so the
    caller's specificity ordering (shopping before todo) drives first-match-wins.

    Tolerant of shapes: a category mapping to a bare list is treated as one
    language. Non-string / empty phrases are dropped. Returns ``{}`` on junk.
    """
    if not isinstance(cues_config, dict):
        return {}
    categories = cues_config.get("categories", cues_config)
    if not isinstance(categories, dict):
        return {}
    out: dict[str, list[str]] = {}
    for category, langs in categories.items():
        phrases: list[str] = []
        if isinstance(langs, dict):
            for lang_phrases in langs.values():
                if isinstance(lang_phrases, list):
                    phrases.extend(lang_phrases)
        elif isinstance(langs, list):
            phrases.extend(langs)
        cleaned = [p.strip().lower() for p in phrases if isinstance(p, str) and p.strip()]
        if cleaned:
            out[str(category)] = cleaned
    return out


def clean_line(line: str) -> str:
    """Strip the journal bullet + timestamp prefix; keep the user's wording."""
    return _BULLET_TS.sub("", line or "").strip()


def _is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch == "_"


def cue_in(low: str, phrase: str) -> bool:
    """True when ``phrase`` occurs in ``low`` on WORD boundaries.

    A cue is a word or phrase, never a fragment of one. Substring matching let
    ``call`` fire inside "scientifically" and "recalled", ``email`` inside
    "emails", ``handla`` inside "obehandlat" — measured on the live vault
    (2026-09-14): 9 of the 11 junk rows on the user's list were exactly that.
    The YAML author had written ``"call "`` with a trailing space as the
    boundary, and :func:`flatten_cues` stripped it. Unicode-aware (Rule 11):
    ``str.isalnum`` is the boundary test, so "köpa" is bounded by "å" the same
    way "buy" is bounded by "y". A phrase ending in punctuation ("to do:") is
    bounded by its own last character.
    """
    if not phrase:
        return False
    start = 0
    n = len(phrase)
    while True:
        i = low.find(phrase, start)
        if i == -1:
            return False
        left_ok = i == 0 or not _is_word_char(low[i - 1])
        end = i + n
        right_ok = (
            end >= len(low)
            or not _is_word_char(low[end])
            or not _is_word_char(phrase[-1])
        )
        if left_ok and right_ok:
            return True
        start = i + 1


def extract_open_loops(
    text: str,
    cues: dict[str, list[str]],
    *,
    min_chars: int = _DEFAULT_MIN_CHARS,
    identity_cfg: dict | None = None,
) -> list[OpenLoop]:
    """Extract open loops from journal-style ``text`` using flattened ``cues``.

    ``cues`` is ``{category: [phrase, …]}`` (already flattened across languages
    via :func:`flatten_cues`). Case-insensitive substring match on each cleaned
    line; first matching category wins (cues ordered by specificity). Skips
    template hint lines (italic ``*…*``), blanks, and lines shorter than
    ``min_chars``. Deduplicates by :func:`loop_identity`, so "buy a drill" and
    "need to buy the drill" in one journal are one item. Captures verbatim —
    never paraphrases (Rule 16).
    """
    if not text or not cues:
        return []
    out: list[OpenLoop] = []
    seen: set[str] = set()
    for raw in text.splitlines():
        stripped = raw.strip()
        # Journal template hint lines are italic placeholders (*…*), not intents.
        # Check the RAW line — clean_line() strips a leading "*" as a bullet, and
        # an italic marker ("*text*") is distinguished from a bullet ("* text")
        # by the absence of a space after the opening "*".
        if (
            len(stripped) > 2
            and stripped.startswith("*")
            and stripped.endswith("*")
            and stripped[1] != " "
        ):
            continue
        cleaned = clean_line(raw)
        if len(cleaned) < min_chars:
            continue
        low = cleaned.lower()
        for category, phrases in cues.items():
            if any(cue_in(low, p) for p in phrases):
                key = loop_identity(cleaned, identity_cfg)
                if key in seen:
                    break
                seen.add(key)
                out.append(OpenLoop(text=cleaned, category=category, source_line=raw.strip()))
                break
    return out


def gather_open_loops(
    entries: list[tuple[str, str]],
    cues: dict[str, list[str]],
    *,
    min_chars: int = _DEFAULT_MIN_CHARS,
    identity_cfg: dict | None = None,
) -> list[OpenLoop]:
    """Extract + dedupe open loops across multiple dated journal entries.

    ``entries`` is ``[(date, text), …]`` (newest first preferred). Each entry's
    open loops are tagged with its date; duplicates (same cleaned text) keep the
    FIRST occurrence — so passing newest-first means an item keeps its most
    recent date. Returns a flat list in encounter order.
    """
    out: list[OpenLoop] = []
    seen: set[str] = set()
    for date, text in entries:
        for loop in extract_open_loops(text, cues, min_chars=min_chars,
                                       identity_cfg=identity_cfg):
            key = loop_identity(loop.text, identity_cfg)
            if key in seen:
                continue
            seen.add(key)
            out.append(replace(loop, source_date=str(date or "")))
    return out


# Display titles for the shipped categories; unknown categories title-case.
_CATEGORY_TITLES = {  # arch:deterministic — display labels for the open-loops export, not matching strategy
    "shopping": "Shopping",
    "todo": "To Do",
    "followup": "Follow-up",
}


def render_open_loops_markdown(loops: list[OpenLoop], *, date_label: str = "",
                               identity_cfg: dict | None = None) -> str:
    """Render open loops into a clean, concentrated, BM25-friendly markdown doc.

    Grouped by category, each item a bullet with its source date. This is the
    high-salience store retrieval surfaces for a vague query — concentrated so
    the actionable text isn't diluted by journal-template prose (the 2026-06-24
    recall-floor verify's core finding). Authorship frontmatter follows Rule 4
    (agent-authored; the ``secretary`` specialist owns intent capture).
    """
    lines = [
        "---",
        "author: agent",
        "agent: secretary",
        f"date: {date_label}" if date_label else "date:",
        "type: open-loops",
        "---",
        "",
        # Keyword-rich title + items lead immediately. A retrieval snippet is
        # trimmed to a small char budget, so the actual items must come FIRST —
        # an intro paragraph here would push them past the trim (2026-06-24: the
        # model saw "Open Loops…" but not the items, and answered "no specifics").
        "# Open Loops — what you still need to buy, do, and follow up on",
        "",
    ]
    if not loops:
        lines.append("_No open loops right now._")
        return "\n".join(lines) + "\n"

    # Stable category order: shipped categories first (in their canonical order),
    # then any others alphabetically.
    canonical = list(_CATEGORY_TITLES.keys())
    present = {lp.category for lp in loops}
    ordered = [c for c in canonical if c in present] + sorted(present - set(canonical))
    for category in ordered:
        lines.append(f"## {_CATEGORY_TITLES.get(category, category.title())}")
        for lp in loops:
            if lp.category != category:
                continue
            suffix = f"  _({lp.source_date})_" if lp.source_date else ""
            # Trailing `^id` is Obsidian's block-id syntax: invisible in reading
            # view, a stable handle in the agent's block (see :func:`loop_id`).
            lines.append(f"- {lp.text}{suffix} ^{loop_id(lp.text, identity_cfg)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def loop_id(text: str, identity_cfg: dict | None = None) -> str:
    """Stable short handle for one item — 7 hex chars of its identity's SHA-1.

    Why an id at all (2026-09-14): the agent shows the user the list in its
    OWN words ("Fire extinguisher for Felicia" for the stored line "Must buy to
    boat Felicia: fire extinguisher, epoxy filler.") and then marks it done in
    those words, which match nothing. Ten ``resolve_open_loop`` calls on the
    live vault, 7 of 10 items still listed. The id is what the agent copies
    instead of retyping. Derived, never stored: the same text always renders
    the same id, so a rebuild keeps every handle the user's conversation holds.

    The id depends on ``identity_cfg`` (the vault's cues.yaml `identity:`), so
    every writer and reader of ids must resolve the SAME config — see
    :func:`current_open_loops`, which loads it from ``vault_root`` when a
    caller does not carry one, rather than silently using the bundled copy.
    """
    import hashlib  # noqa: PLC0415

    return hashlib.sha1(loop_identity(text, identity_cfg).encode("utf-8")).hexdigest()[:7]


_ID_SUFFIX_RE = re.compile(r"\s*\^([0-9a-f]{7})\s*$")  # arch:deterministic — the block-id syntax render_open_loops_markdown emits


def strip_loop_id(line: str) -> tuple[str, str]:
    """Split a rendered bullet into ``(line_without_id, id)``; id is ``""`` when absent."""
    m = _ID_SUFFIX_RE.search(line or "")
    if not m:
        return (line or "").rstrip(), ""
    return line[: m.start()].rstrip(), m.group(1)


# ── Enumerations (2026-09-14) ────────────────────────────────────────────────
# "Must buy to boat Felicia: fire extinguisher, epoxy filler." is TWO items the
# user will buy on two different days, and the store held it as one line —
# so buying the extinguisher could never take it off the list. Every rendered
# bullet is one item, or the ids above mean nothing. The split is structural
# (an enumeration is punctuation, not language) but its knobs are strategy and
# live in cues.yaml ``split:``; the guard is that EVERY fragment must look like
# an item, so a spec like `12", 3/8", 45 links` is never cut into three.

_FALLBACK_SPLIT: dict = {  # arch:deterministic — degraded-mode only; cues.yaml `split:` is source of truth
    "enabled": True,
    "require_lead_colon": True,
    "separators": [", ", "; "],
    "max_fragment_chars": 48,
    "max_fragment_words": 6,
    "min_fragment_letters": 2,
}

_LETTER_RUN_RE = re.compile(r"[^\W\d_]{2,}")  # arch:deterministic — "has a word of ≥2 letters", Unicode-aware


def load_split_config(vault_root: str | None = None) -> dict:
    """The ``split:`` block of cues.yaml. Boot-safe: degrades to the fallback."""
    import yaml  # noqa: PLC0415

    for p in _cues_yaml_candidates(vault_root):
        try:
            if not p.is_file():
                continue
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            block = data.get("split") if isinstance(data, dict) else None
            if isinstance(block, dict) and block:
                merged = dict(_FALLBACK_SPLIT)
                merged.update(block)
                return merged
        except Exception:
            continue
    return dict(_FALLBACK_SPLIT)


def _split_line(text: str, cfg: dict) -> list[str]:
    """One line → its items, or ``[text]`` when it is not a safe enumeration.

    ``lead: a, b, c`` keeps the lead on every fragment ("Must buy to boat
    Felicia: fire extinguisher") so context survives verbatim (Rule 16) and the
    item still classifies under the same cue. Rejects the split outright —
    never partially — when there is no colon-introduced list (a comma in prose
    is a clause, not an item — measured: a journal quote became three
    "follow-ups"), or when any fragment is empty, over the char / word caps, or
    has no run of letters (``3/8"``): a wrong split loses an item, and this
    store's one unforgivable failure is dropping something the user stated.
    """
    seps = [str(s) for s in (cfg.get("separators") or []) if str(s)]
    if not seps:
        return [text]
    max_len = int(cfg.get("max_fragment_chars", 48) or 0)
    max_words = int(cfg.get("max_fragment_words", 6) or 0)
    min_letters = int(cfg.get("min_fragment_letters", 2) or 0)
    letters = re.compile(rf"[^\W\d_]{{{max(min_letters, 1)},}}") if min_letters > 1 else _LETTER_RUN_RE
    lead, _, tail = text.partition(": ")
    if not tail and cfg.get("require_lead_colon", True):
        return [text]
    body = tail if tail else text
    lead = lead if tail else ""
    parts = [body]
    for sep in seps:
        parts = [frag for chunk in parts for frag in chunk.split(sep)]
    if len(parts) < 2:
        return [text]
    frags = [f.strip().strip(".;,") for f in parts]
    for f in frags:
        if (
            not f
            or (max_len and len(f) > max_len)
            or (max_words and len(f.split()) > max_words)
            or not letters.search(f)
            or any(ch in f for ch in "{}<>")  # a JSON / markup fragment is not an item
        ):
            return [text]
    return [f"{lead}: {f}" if lead else f for f in frags]


def split_enumerations(loops: list[OpenLoop], split_cfg: dict | None = None,
                       *, identity_cfg: dict | None = None) -> list[OpenLoop]:
    """One :class:`OpenLoop` per item. Fragments inherit category, date and
    provenance; ``source_line`` keeps the whole original line. Deduped by
    identity afterwards so a fragment can't twin an item captured on its own."""
    cfg = split_cfg if isinstance(split_cfg, dict) else _FALLBACK_SPLIT
    if not cfg.get("enabled", True):
        return list(loops)
    out: list[OpenLoop] = []
    seen: set[str] = set()
    for lp in loops:
        for frag in _split_line(lp.text, cfg):
            key = loop_identity(frag, identity_cfg)
            if not key or key in seen:
                continue
            seen.add(key)
            out.append(lp if frag == lp.text else replace(lp, text=frag))
    return out


OPEN_LOOPS_PATH = "memory/open-loops.md"  # arch:deterministic — fixed export location (its "open-loops" segment drives the high salience prior in retrieval._salience_for)


def write_open_loops(
    entries: list[tuple[str, str]],
    cues: dict[str, list[str]],
    writer: object,
    *,
    path: str = OPEN_LOOPS_PATH,
    today: str = "",
    trust_reason: str = "open_loops_materialize",
    vault_reader: object = None,
) -> dict:
    """Materialize open loops from dated journal ``entries`` into the concentrated
    high-salience file at ``path`` via ``writer`` (duck-typed VaultWriter).

    Returns ``{count, categories, path}``. Writes even when empty (a clean
    "no open loops" doc) so a cleared list doesn't leave a stale file. The
    write carries ``trust_reason`` so it passes the VaultWriter runtime guard
    from a boot/background context.

    E — chat/tool-captured loops are merged in so this regeneration can't wipe
    them. ``vault_reader`` defaults to ``writer`` (both carry ``.paths``, which
    is all the ledger read needs).
    """
    loops = split_enumerations(merge_captured(
        gather_open_loops(entries, cues),
        load_captured_loops(vault_reader if vault_reader is not None else writer),
    ))
    content = render_open_loops_markdown(loops, date_label=today)
    writer.write(path, content, trust_reason=trust_reason)
    return {
        "count": len(loops),
        "path": path,
        "categories": sorted({lp.category for lp in loops}),
    }


# Degraded-mode cues if neither the vault override nor bundled defaults load.
# Keeps materialize functional on a broken install; the YAML is the real source.
_FALLBACK_CUES: dict[str, list[str]] = {  # arch:deterministic — degraded-mode fallback only; intent-capture/config/cues.yaml is the source of truth
    "shopping": ["to buy", "need to buy", "must buy", "buy at", "pick up from", "shopping list"],
    "followup": ["follow up", "reply to", "get back to"],
    "todo": ["need to", "remember to", "must ", "don't forget"],
}


def _cues_yaml_candidates(vault_root: str | None = None) -> list:
    """Candidate paths for cues.yaml: vault override → bundled defaults. Never
    resolve via ``parents[N]`` — that's dev-only and breaks in the wheel."""
    from pathlib import Path  # noqa: PLC0415

    rel = ("skills", "core", "intent-capture", "config", "cues.yaml")
    candidates: list[Path] = []
    if vault_root:
        candidates.append(Path(vault_root) / "agntspace" / "system" / Path(*rel))
    try:
        from agntspace.setup.init import _find_defaults_dir  # noqa: PLC0415
        ddir = _find_defaults_dir()
        if ddir:
            candidates.append(Path(ddir) / Path(*rel))
    except Exception:
        pass
    return candidates


def load_intent_cues(vault_root: str | None = None) -> dict[str, list[str]]:
    """Load + flatten the intent-capture cues (vault override → bundled defaults
    → hardcoded fallback). Boot-safe: any failure degrades to the fallback,
    never raises."""
    import yaml  # noqa: PLC0415

    for p in _cues_yaml_candidates(vault_root):
        try:
            if p.is_file():
                flat = flatten_cues(yaml.safe_load(p.read_text(encoding="utf-8")))
                if flat:
                    return flat
        except Exception:
            continue
    return {k: list(v) for k, v in _FALLBACK_CUES.items()}


# Degraded-mode question prefixes — cues.yaml is the source of truth.
_FALLBACK_QUESTION_PREFIXES: list[str] = [  # arch:deterministic — degraded-mode fallback only
    "what", "which", "who", "when", "where", "why", "how", "do i", "did i",
    "have i", "is there", "are there", "can you", "should i",
]

# Structural interrogative punctuation. Language-agnostic (Rule 11): ASCII "?"
# plus the CJK fullwidth form. This is a format token, not a cue phrase.
_QUESTION_MARKS = ("?", "？")  # arch:deterministic — punctuation, not content strategy


def load_note_config(vault_root: str | None = None) -> dict:
    """E — the ``notes:`` block of cues.yaml (Rule 12: the join threshold is
    strategy). Boot-safe: any failure degrades to the shipped default."""
    import yaml  # noqa: PLC0415

    for p in _cues_yaml_candidates(vault_root):
        try:
            if p.is_file():
                raw = yaml.safe_load(p.read_text(encoding="utf-8"))
                block = raw.get("notes") if isinstance(raw, dict) else None
                if isinstance(block, dict):
                    return block
        except Exception:
            continue
    return {"max_inline_chars": _DEFAULT_NOTE_INLINE_CHARS}


def _note_inline_chars(note_cfg: dict | None) -> int:
    """Read the join threshold out of a note config, tolerating junk."""
    if isinstance(note_cfg, dict):
        try:
            value = int(note_cfg.get("max_inline_chars", _DEFAULT_NOTE_INLINE_CHARS))
            if value > 0:
                return value
        except (TypeError, ValueError):
            pass
    return _DEFAULT_NOTE_INLINE_CHARS


def load_question_prefixes(vault_root: str | None = None) -> list[str]:
    """E — interrogative prefixes for the CHAT capture path (Rule 12: strategy in
    YAML). Boot-safe: degrades to ``_FALLBACK_QUESTION_PREFIXES``, never raises."""
    import yaml  # noqa: PLC0415

    for p in _cues_yaml_candidates(vault_root):
        try:
            if not p.is_file():
                continue
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            block = data.get("question_prefixes") if isinstance(data, dict) else None
            out: list[str] = []
            if isinstance(block, dict):
                for lang_list in block.values():
                    if isinstance(lang_list, list):
                        out.extend(str(x).strip().lower() for x in lang_list if str(x).strip())
            elif isinstance(block, list):
                out.extend(str(x).strip().lower() for x in block if str(x).strip())
            if out:
                return out
        except Exception:
            continue
    return list(_FALLBACK_QUESTION_PREFIXES)


def is_question(text: str, question_prefixes: list[str] | None = None) -> bool:
    """E — True when a line ASKS rather than STATES an intent.

    Load-bearing for chat capture: "what do I need to buy?" contains the shopping
    cue "need to buy" verbatim, so without this the engine captures the user's own
    question as a shopping item every time they ask what to buy.
    """
    s = clean_line(text)
    if not s:
        return False
    if s.endswith(_QUESTION_MARKS):
        return True
    low = s.lower()
    return any(low.startswith(p) for p in (question_prefixes or []))


_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s*)?")  # arch:deterministic — markdown list-item prefix, a format token


def note_extraction_lines(
    title: str, body: str, *, max_inline_chars: int = _DEFAULT_NOTE_INLINE_CHARS,
) -> list[str]:
    """E — turn one rich note into the lines the cue extractor should see.

    Matching is per-line, and a note routinely splits one intent across its two
    halves: the cue in the title ("need to buy", "Shopping list"), the payload
    in the body (a link, an item). Emitted as separate lines, neither half
    matches anything useful — the title is a payload-less cue and the body is a
    payload with no cue. So a note short enough to be a single intent is joined
    into one ``title: body`` line, which is the same shape the chat capture path
    already stores verbatim ("note to buy: https://kjell.com/…").

    Above ``max_inline_chars`` the note is a DOCUMENT, not an item, and it
    contributes only ONE candidate: its title anchored to its opening line.
    The rest of the body is deliberately not mined. Measured the day this
    shipped — feeding every line of a 2.6k clipped article to the cue matcher
    turned three of its sentences into to-dos ("…so they never have to" hit
    the "have to" cue, "you only need to be one step ahead" hit "need to", an
    invoice anecdote hit "email "). None was the user's intent; all three
    landed in a list the user relies on being theirs. A clipping is knowledge
    — it is reachable through the note itself, through search, and through the
    journal in the prompt. The open-loops store indexes INTENTS.

    Verbatim throughout — user words are concatenated, never paraphrased
    (Rule 16). Returns ``[]`` for an empty note.
    """
    title = (title or "").strip()
    body_lines = [ln.strip() for ln in (body or "").splitlines() if ln.strip()]
    # A body that IS a list is one item per bullet, each anchored to the title
    # ("To buy: <url>", "To buy: Buckets…"). Collapsing it produced ONE line
    # with the bullets still inside it ("To buy: -   <url> -   Buckets…"),
    # which the user's "done" could never match (2026-09-14).
    items = [_LIST_ITEM_RE.sub("", ln).strip() for ln in body_lines]
    if body_lines and all(_LIST_ITEM_RE.match(ln) for ln in body_lines) and all(items):
        return [f"{title}: {it}" if title else it for it in items]
    collapsed = " ".join(body_lines)
    if not title:
        if not collapsed:
            return []
        return [collapsed] if len(collapsed) <= max_inline_chars else [body_lines[0]]
    if not collapsed:
        return [title]
    composite = f"{title}: {collapsed}"
    if len(composite) <= max_inline_chars:
        return [composite]
    # Document: one candidate, title-anchored so a cue-bearing title can
    # never stand alone as an item with no payload.
    return [f"{title}: {body_lines[0]}"]


def _read_note_body(vault_reader: object, date: str, slug: str) -> tuple[str, str] | None:
    """Read a per-note file through the reader. ``None`` when unreadable."""
    from agntspace.journal.service import note_relpath  # noqa: PLC0415

    relpath = note_relpath(date, slug)
    try:
        if not vault_reader.exists(relpath):  # type: ignore[attr-defined]
            return None
        doc = vault_reader.read(relpath)  # type: ignore[attr-defined]
    except Exception:
        return None
    meta = getattr(doc, "metadata", None) or {}
    title = str(meta.get("title", "") or "").strip() if isinstance(meta, dict) else ""
    return title, str(getattr(doc, "content", "") or "").strip()


def inline_rich_notes(
    text: str,
    date: str,
    vault_reader: object,
    *,
    max_inline_chars: int = _DEFAULT_NOTE_INLINE_CHARS,
) -> str:
    """E — replace every rich-note stub in a daily journal with the note itself.

    A note with a title, an image, a list or more than one paragraph is written
    to its own file, leaving ``- HH:MM — [[notes/<date>/<slug>|label]]`` behind.
    Walking daily files alone therefore misses every one of them — the defect
    that let a "what do I need to buy?" answer omit an item written that
    morning (2026-08-06).

    The stub line never survives either way: resolved, it becomes the note's
    own lines; unresolvable, it is dropped. Leaving it would feed the extractor
    raw wikilink text that still contains the cue ("need to buy"), minting a
    junk loop whose body is markup.
    """
    if not text or "[[notes/" not in text:
        return text
    from agntspace.journal.service import (  # noqa: PLC0415
        NOTE_STUB_RE,
        effective_note_title,
    )

    def _replace(match: re.Match[str]) -> str:
        timestamp, slug, label = match.group(1), match.group(2), (match.group(3) or "")
        note = _read_note_body(vault_reader, date, slug)
        if note is None:
            return ""
        lines = note_extraction_lines(
            effective_note_title(label, note[0]), note[1],
            max_inline_chars=max_inline_chars,
        )
        # Re-prefix each line as a normal journal one-liner so `clean_line`
        # strips it the same way it strips a quick note, and `source_line`
        # keeps the timestamp the user's note was written at.
        return "\n".join(f"- {timestamp} — {ln}" for ln in lines)

    return NOTE_STUB_RE.sub(_replace, text)


def gather_journal_texts(
    vault_reader: object,
    *,
    limit: int = 60,
    max_inline_chars: int = _DEFAULT_NOTE_INLINE_CHARS,
) -> list[tuple[str, str]]:
    """Read the recent user-journal days as ``[(date, text), …]``, newest first,
    with every rich-note stub replaced by the note's content.

    ONE walk. It had two copies — ``materialize_from_reader`` and
    ``materialize_curated``, the second commented "reuse the reader-walk from
    materialize_from_reader" while in fact duplicating it — so the note blind
    spot had to be fixed twice or half-fixed once.

    Fail-soft at every step: a broken reader yields no entries, an unreadable
    day is skipped, an unreadable note drops its stub. Never raises.
    """
    entries: list[tuple[str, str]] = []
    try:
        files = list(vault_reader.list_files(directory="journal/user", pattern="*.md"))  # type: ignore[attr-defined]
    except Exception:
        files = []
    for path in sorted(files, key=lambda p: getattr(p, "name", str(p)), reverse=True)[:limit]:
        name = getattr(path, "name", str(path))
        stem = getattr(path, "stem", name.rsplit(".", 1)[0])
        try:
            doc = vault_reader.read(f"journal/user/{name}")  # type: ignore[attr-defined]
        except Exception:
            continue
        text = getattr(doc, "content", "") or ""
        if not text.strip():
            continue
        date = stem.replace("user-journal_", "")
        entries.append((date, inline_rich_notes(
            text, date, vault_reader, max_inline_chars=max_inline_chars,
        )))
    return entries


def materialize_from_reader(
    vault_reader: object,
    writer: object,
    cues: dict[str, list[str]],
    *,
    limit: int = 60,
    today: str = "",
    max_inline_chars: int = _DEFAULT_NOTE_INLINE_CHARS,
) -> dict:
    """Gather recent user-journal entries via the reader and materialize the
    open-loops store. Fail-soft: a broken reader yields a clean empty store,
    never raises."""
    entries = gather_journal_texts(
        vault_reader, limit=limit, max_inline_chars=max_inline_chars,
    )
    return write_open_loops(entries, cues, writer, today=today, vault_reader=vault_reader)


# ── Curation lifecycle (2026-07-05) — the store had NO prune path: cue
# extraction only ADDS, the 60-file window never slides on a <60-file vault, so
# test entries / diary paragraphs / already-bought items persisted forever and
# the ambient block recited them as current. These give the store a lifecycle:
# C=date cap, D=resolved ledger, A+B=LLM curation. All fail-open — a broken
# curator or LLM must NEVER empty the store or crash a materialize. ──


_FALLBACK_CURATION: dict = {  # arch:deterministic — degraded-mode; curation.yaml is source of truth
    "max_age_days": 60,
    "enable_llm_curation": True,
    "curate_on_save": True,
    "curate_on_boot": False,
    "model_tier": "fast",
    "completion_cues": {
        "en": ["bought", "purchased", "picked up", "done with", "finished",
               "completed", "no longer need", "already have", "(test)"],
    },
    "prompt": "",
}

RESOLVED_LOOPS_PATH = "memory/resolved-open-loops.json"  # arch:deterministic — fixed ledger location
CAPTURED_LOOPS_PATH = "memory/captured-open-loops.json"  # arch:deterministic — fixed ledger location


def load_curation_config(vault_root: str | None = None) -> dict:
    """Load the open-loops curation policy (vault override → bundled defaults →
    hardcoded fallback). Boot-safe: any failure degrades to ``_FALLBACK_CURATION``."""
    from pathlib import Path  # noqa: PLC0415

    import yaml  # noqa: PLC0415

    rel = ("skills", "core", "intent-capture", "config", "curation.yaml")
    candidates: list[Path] = []
    if vault_root:
        candidates.append(Path(vault_root) / "agntspace" / "system" / Path(*rel))
    try:
        from agntspace.setup.init import _find_defaults_dir  # noqa: PLC0415
        ddir = _find_defaults_dir()
        if ddir:
            candidates.append(Path(ddir) / Path(*rel))
    except Exception:
        pass
    for p in candidates:
        try:
            if p.is_file():
                data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
                block = data.get("curation") if isinstance(data, dict) else None
                if isinstance(block, dict) and block:
                    merged = dict(_FALLBACK_CURATION)
                    merged.update(block)
                    return merged
        except Exception:
            continue
    return dict(_FALLBACK_CURATION)


def loop_key(text: str) -> str:
    """Normalized identity of an open loop — lowercased, whitespace-collapsed,
    trailing punctuation stripped. Used by the resolved ledger so "Buy a drill."
    and "buy a drill" resolve the same item."""
    return re.sub(r"\s+", " ", (text or "").strip().lower()).rstrip(" .,:;!?—-")


# ── Item IDENTITY (2026-08-06) ───────────────────────────────────────────────
# ``loop_key`` above is the STORAGE key and must NOT change: resolved-open-loops
# .json on every live vault holds raw loop_keys, and redefining it would silently
# un-resolve everything the user has already crossed off. So sameness gets its
# own key.
#
# The bug: two writers capture one intent on one turn — the chat cue scanner
# stores the user's line verbatim, the ``capture_open_loop`` tool stores the item
# the agent lifted out of it — and identity was exact text, so one intent became
# two rows. Measured on the live vault: a fire extinguisher listed twice from a
# single message, and (the same defect from the resolve side) a bicycle pump
# marked done under two spellings with a third spelling still pending.
#
# ``loop_identity`` strips that lead-in and normalizes URLs, so the spellings
# collide. Everything it strips is strategy and lives in cues.yaml (Rule 12).

_FALLBACK_IDENTITY: dict = {  # arch:deterministic — degraded-mode only; cues.yaml is source of truth
    "max_lead_in_chars": 32,
    "lead_ins": {"en": ["note to buy", "need to buy", "have to buy", "must buy",
                        "remember to buy", "to buy", "buy", "purchase",
                        "pick up", "remember to", "need to", "have to", "must",
                        "don't forget to", "i should", "to do:", "todo:"]},
    "articles": {"en": ["a", "an", "the", "some", "this", "that", "my", "our"]},
    "connectives": {"en": ["and", "or", "plus", "also", "with", "for", "from",
                           "at", "to", "of", "in", "on", "too", "as", "well"]},
}

# Identity is computed per item inside dedup loops; re-reading the YAML per call
# would turn an O(n) merge into n file reads.
_IDENTITY_CACHE: dict[str, dict] = {}


def _flatten_lang_lists(block: object) -> list[str]:
    """Flatten a ``{lang: [words]}`` block (or a bare list) into one lowercase
    list. Same shape-tolerance as :func:`flatten_cues` (Rule 11)."""
    out: list[str] = []
    if isinstance(block, dict):
        for lang_list in block.values():
            if isinstance(lang_list, list):
                out.extend(str(x).strip().lower() for x in lang_list if str(x).strip())
    elif isinstance(block, list):
        out.extend(str(x).strip().lower() for x in block if str(x).strip())
    return out


def load_identity_config(vault_root: str | None = None) -> dict:
    """Load the ``identity:`` block from cues.yaml (vault override → bundled
    defaults → hardcoded fallback). Boot-safe: never raises."""
    import yaml  # noqa: PLC0415

    for p in _cues_yaml_candidates(vault_root):
        try:
            if not p.is_file():
                continue
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            block = data.get("identity") if isinstance(data, dict) else None
            if isinstance(block, dict) and block:
                merged = dict(_FALLBACK_IDENTITY)
                merged.update(block)
                return merged
        except Exception:
            continue
    return dict(_FALLBACK_IDENTITY)


def _identity_defaults(vault_root: str = "") -> dict:
    """Cached identity config for callers that don't carry one."""
    hit = _IDENTITY_CACHE.get(vault_root or "")
    if hit is None:
        hit = load_identity_config(vault_root)
        _IDENTITY_CACHE[vault_root or ""] = hit
    return hit


# Excludes []() so a markdown link's own syntax can't be eaten into the URL:
# `\S+` matched `https://x](https://x)` as ONE token, and the trailing-paren
# strip below then left `…x](https://x`, a mangled key that matched nothing.
_URL_RE = re.compile(r"https?://[^\s<>\[\]()]+", re.IGNORECASE)  # arch:deterministic — URL token shape, not content strategy

# `[label](url)` MEANS the url, rendered as label — so for identity purposes it
# IS the url (2026-08-07). Without this, the same product pasted as a markdown
# link and as a bare URL were two items: the exact bug fixed on 2026-08-06,
# wearing markdown. Dropping the label is safe *as a key*: two labels on one URL
# are one item, one label on two URLs stays two. Display text is untouched.
# Note this only rewrites the LINK, not the line — "ask Sam about [plans](url)"
# keeps its sentence and so cannot collide with a shopping item for that url.
_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(\s*<?(\S+?)>?\s*\)")  # arch:deterministic — markdown link syntax

def unwrap_markdown_links(text: str) -> str:
    """Replace ``[label](url)`` with just ``url`` (see :data:`_MD_LINK_RE`)."""
    return _MD_LINK_RE.sub(lambda m: m.group(1), text or "")


def normalize_urls(text: str) -> str:
    """Replace every URL token in ``text`` with its canonical form."""
    return _URL_RE.sub(lambda m: _normalize_url(m.group(0).rstrip(".,;:!?")), text or "")


def _word_bounded(hay: str, start: int, end: int) -> bool:
    """True when ``hay[start:end]`` sits on word boundaries. Without this, the
    lead-in "buy a" strikes inside "buy apples" and the item becomes "pples"."""
    before_ok = start == 0 or not (hay[start - 1].isalnum() or hay[start - 1] == "_")
    after_ok = end >= len(hay) or not (hay[end].isalnum() or hay[end] == "_")
    return before_ok and after_ok


def strip_lead_in(text: str, identity_cfg: dict) -> str:
    """Drop the leading intent phrase + a following article, leaving the PAYLOAD.

        "note to buy: <url>"                    -> "<url>"
        "remember i need to buy a bicycle pump" -> "bicycle pump"
        "need to buy a bicycle pump"            -> "bicycle pump"
        "need to call Sam"                      -> "call sam"

    Strips through the LATEST-ENDING lead-in that STARTS within
    ``max_lead_in_chars``: "remember i need to buy" has to come off as a unit,
    while the window stops one buried mid-sentence from eating the sentence down
    to its tail.

    Uses ``identity.lead_ins``, NOT the classification cues — those name the
    action verb ("call ", "email "), and stripping the verb would fuse "call
    Sam" and "email Sam" into one item. Whole-word matching keeps "buy" out of
    "buy apples". Fail-safe: if stripping would leave nothing the original text
    is its own payload, so an item can never normalize to empty and then collide
    with every other empty one.
    """
    low = (text or "").strip().lower()
    if not low:
        return ""
    window = int(identity_cfg.get("max_lead_in_chars", 32) or 0)
    end = 0
    for p in _flatten_lang_lists(identity_cfg.get("lead_ins")):
        i = low.find(p)
        if i == -1 or (window > 0 and i > window):
            continue
        if i + len(p) > end and _word_bounded(low, i, i + len(p)):
            end = i + len(p)
    if not end:
        return low
    rest = low[end:].lstrip(" \t:;,.-—–>")
    # Whole-word only: "a new pump" strips its article, "apple" keeps its "a".
    for art in sorted(_flatten_lang_lists(identity_cfg.get("articles")), key=len, reverse=True):
        if rest.startswith(art + " "):
            rest = rest[len(art) + 1:].lstrip()
            break
    return rest or low


def loop_identity(text: str, identity_cfg: dict | None = None, *,
                  vault_root: str = "") -> str:
    """SAMENESS key — what makes two spellings of one intent a single item.

    Deliberately separate from :func:`loop_key`, which stays the on-disk storage
    key so the existing resolved ledger keeps matching with no migration.
    """
    cfg = identity_cfg if identity_cfg is not None else _identity_defaults(vault_root)
    # Unwrap BEFORE the lead-in strip, not after: a lead-in can sit inside the
    # link LABEL ("[need to buy this](url)"), and stripping it first would cut
    # the syntax in half and leave "this](url)" for the unwrap to fail on.
    return loop_key(normalize_urls(strip_lead_in(unwrap_markdown_links(text), cfg)))


def covers_payload(payload: str, items: list[str], connectives: list[str]) -> bool:
    """True when ``items`` account for everything in ``payload`` — i.e. replacing
    the line that produced ``payload`` with ``items`` loses NOTHING.

        "milk and eggs" + ["milk", "eggs"] -> True   (leftover: "and")
        "milk and eggs" + ["milk"]         -> False  (leftover: "eggs")

    This is the guard on same-turn supersede. A subsystem whose entire job is to
    never silently drop an item does not get to delete a line on a guess, so
    anything substantive left over means the line stays.
    """
    rest = (payload or "").lower()
    if not rest:
        return False
    for it in sorted((i.lower() for i in items if i), key=len, reverse=True):
        rest = rest.replace(it, " ")
    stop = set(connectives)
    return all(w in stop for w in re.findall(r"\w+", rest))


def _parse_iso(d: str) -> tuple[int, int, int] | None:
    m = re.match(r"^\s*(\d{4})-(\d{2})-(\d{2})", d or "")
    if not m:
        return None
    try:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _age_days(source_date: str, today_date: str) -> int | None:
    """Whole days between ``source_date`` and ``today_date`` (both YYYY-MM-DD).
    None when either is unparseable (→ caller keeps the item, never drops on a
    parse failure)."""
    import datetime as _dt  # noqa: PLC0415

    s, t = _parse_iso(source_date), _parse_iso(today_date)
    if s is None or t is None:
        return None
    try:
        return (_dt.date(*t) - _dt.date(*s)).days
    except ValueError:
        return None


def filter_by_age(loops: list[OpenLoop], max_age_days: int, today_date: str) -> list[OpenLoop]:
    """C — drop loops whose source date is older than ``max_age_days``. A loop
    with no/unparseable date is KEPT (can't age-out what we can't date).
    ``max_age_days <= 0`` disables the cap."""
    if not max_age_days or max_age_days <= 0:
        return list(loops)
    out: list[OpenLoop] = []
    for lp in loops:
        age = _age_days(lp.source_date, today_date)
        if age is None or age <= max_age_days:
            out.append(lp)
    return out


def _sidecar_path(vault_obj: object, logical_path: str):
    """Physical path of a JSON sidecar via the object's VaultPaths. Both the
    reader and writer carry ``.paths``. Returns None when unresolvable.

    Sidecars MUST be read/written by DIRECT file I/O — NOT through
    VaultReader/VaultWriter, which parse a leading ``{`` as YAML frontmatter and
    hand back an EMPTY body (the compile-state trap CLAUDE.md warns about;
    caught 2026-07-05 when a seeded ledger read back empty)."""
    from pathlib import Path  # noqa: PLC0415

    paths = getattr(vault_obj, "paths", None)
    if paths is not None and hasattr(paths, "resolve"):
        try:
            resolved = paths.resolve(logical_path)
        except Exception:
            return None
        # Rule 22: `Path(<MagicMock>)` does not raise — it stringifies to
        # "<MagicMock id=...>" and the next mkdir creates a real directory
        # named after the mock at the repo root. A resolver that did not
        # return something path-shaped has failed, so say so.
        if not isinstance(resolved, (str, Path)):
            return None
        return Path(resolved)
    return None


def _resolved_ledger_path(vault_obj: object):
    """Physical path of the resolved ledger (see :func:`_sidecar_path`)."""
    return _sidecar_path(vault_obj, RESOLVED_LOOPS_PATH)


def _captured_ledger_path(vault_obj: object):
    """Physical path of the captured ledger (see :func:`_sidecar_path`)."""
    return _sidecar_path(vault_obj, CAPTURED_LOOPS_PATH)


def load_resolved_ledger(vault_reader: object) -> dict[str, str]:
    """D — ``{loop_key: resolved_at}`` for everything the user marked done.

    ``resolved_at`` is ``"YYYY-MM-DD"`` or ``""`` for a row written before the
    ledger carried dates (2026-09-14). The date is what lets a resolution be a
    TOMBSTONE rather than a permanent ban: "bicycle pump" crossed off in July
    must not swallow "need to buy a new bicycle pump" written in October. Read
    by DIRECT file I/O from ``resolved-open-loops.json``; fail-soft to empty.
    """
    import json  # noqa: PLC0415

    p = _resolved_ledger_path(vault_reader)
    if p is None or not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    keys = data.get("keys")
    dates = data.get("resolved_at")
    dates = dates if isinstance(dates, dict) else {}
    if not isinstance(keys, list):
        return {}
    return {str(k): str(dates.get(str(k)) or "") for k in keys}


def load_resolved_keys(vault_reader: object) -> set[str]:
    """D — the set of loop keys the user/agent explicitly marked done."""
    return set(load_resolved_ledger(vault_reader))


def _write_resolved_ledger(p, ledger: dict[str, str]) -> None:
    import json  # noqa: PLC0415

    payload = {
        # `keys` stays the primary list so every older reader keeps working.
        "keys": sorted(ledger),
        "resolved_at": {k: d for k, d in sorted(ledger.items()) if d},
    }
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def add_resolved_keys(vault_writer: object, keys: list[str], *, vault_reader: object = None,
                      trust_reason: str = "open_loops_resolve",
                      resolved_at: str = "") -> set[str]:
    """D — mark loop keys resolved (idempotent union) and persist the ledger by
    DIRECT file I/O. Returns the full resolved set after the write. Fail-soft:
    still returns the merged set on a write error (caller excludes in-memory).

    ``resolved_at`` (YYYY-MM-DD) bounds the tombstone: only items dated on or
    before it are excluded. Empty keeps the pre-2026-09-14 meaning (forever).
    """
    p = _resolved_ledger_path(vault_writer) or (_resolved_ledger_path(vault_reader) if vault_reader else None)
    ledger = load_resolved_ledger(vault_reader if vault_reader is not None else vault_writer)
    for k in keys:
        if k and k.strip():
            key = loop_key(k)
            # A later resolution of the same key moves its tombstone forward.
            if resolved_at or key not in ledger:
                ledger[key] = resolved_at or ledger.get(key, "")
    if p is not None:
        try:
            _write_resolved_ledger(p, ledger)
        except Exception:
            log.debug("resolved-ledger write failed (non-fatal)", exc_info=True)
    return set(ledger)


def remove_resolved_keys(vault_writer: object, keys: list[str], *, vault_reader: object = None,
                         identity_cfg: dict | None = None,
                         trust_reason: str = "open_loops_unresolve") -> set[str]:
    """D — un-resolve loop keys (the inverse of :func:`add_resolved_keys`).

    Needed because capture must beat the resolved ledger: the user bought a
    drill (→ resolved), then needs ANOTHER drill. Without this, re-capturing the
    same wording would be silently swallowed by ``exclude_resolved`` and the item
    would never reach the list — the exact silent-drop this whole change exists to
    kill. ``identity_cfg`` must match capture and rendering so a vault's custom
    lead-ins do not leave an equivalent item resolved, or reopen a distinct one.
    Returns the resolved set after the write. Fail-soft."""
    p = _resolved_ledger_path(vault_writer) or (
        _resolved_ledger_path(vault_reader) if vault_reader is not None else None
    )
    existing = load_resolved_ledger(vault_reader if vault_reader is not None else vault_writer)
    wanted = [k for k in keys if k and k.strip()]
    drop = {loop_key(k) for k in wanted}
    drop_ids = {loop_identity(k, identity_cfg) for k in wanted}
    # Identity too, or the un-resolve misses the very spellings `exclude_resolved`
    # now matches on — re-capturing an item would land it straight back in the
    # resolved set's blind spot and vanish again.
    merged = {k: d for k, d in existing.items()
              if k not in drop and loop_identity(k, identity_cfg) not in drop_ids}
    if merged == existing:
        return set(merged)
    if p is not None:
        try:
            _write_resolved_ledger(p, merged)
        except Exception:
            log.debug("resolved-ledger un-resolve write failed (non-fatal)", exc_info=True)
    return set(merged)


# ── Matching by WORDS (2026-09-14) ───────────────────────────────────────────
# The agent restates items in its own words and the user answers in theirs:
# "fire extinguisher for Felicia" against the stored "Must buy to boat
# Felicia: fire extinguisher". Exact-key matching made every such resolution
# a silent no-op. Token containment answers "are all the words of the shorter
# side in the longer one?", which is what both sides mean. Thresholds are
# strategy (curation.yaml `resolve:`); the engine only scores.

_FALLBACK_RESOLVE: dict = {  # arch:deterministic — degraded-mode only; curation.yaml `resolve:` is source of truth
    "min_containment": 1.0,
    "min_tokens": 2,
    "tool_min_containment": 0.75,
    "tool_min_tokens": 1,
}

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)  # arch:deterministic — Unicode word tokenizer, not content strategy


def load_resolve_config(vault_root: str | None = None) -> dict:
    """The ``resolve:`` block of curation.yaml. Boot-safe: degrades to the fallback."""
    from pathlib import Path  # noqa: PLC0415

    import yaml  # noqa: PLC0415

    rel = ("skills", "core", "intent-capture", "config", "curation.yaml")
    candidates: list[Path] = []
    if vault_root:
        candidates.append(Path(vault_root) / "agntspace" / "system" / Path(*rel))
    try:
        from agntspace.setup.init import _find_defaults_dir  # noqa: PLC0415
        ddir = _find_defaults_dir()
        if ddir:
            candidates.append(Path(ddir) / Path(*rel))
    except Exception:
        pass
    for p in candidates:
        try:
            if p.is_file():
                data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
                block = data.get("resolve") if isinstance(data, dict) else None
                if isinstance(block, dict) and block:
                    merged = dict(_FALLBACK_RESOLVE)
                    merged.update(block)
                    return merged
        except Exception:
            continue
    return dict(_FALLBACK_RESOLVE)


def item_tokens(text: str, identity_cfg: dict | None = None) -> frozenset[str]:
    """The content words of an item: lowercased, URLs unwrapped and split on
    their punctuation, lead-ins / articles / connectives dropped (the identity
    vocabulary from cues.yaml — Rule 11/12). "need to buy a new bicycle pump"
    → {new, bicycle, pump}."""
    cfg = identity_cfg if identity_cfg is not None else _identity_defaults()
    payload = strip_lead_in(unwrap_markdown_links(text), cfg)
    stop = set(_flatten_lang_lists(cfg.get("articles"))) | set(_flatten_lang_lists(cfg.get("connectives")))
    stop |= {w for p in _flatten_lang_lists(cfg.get("lead_ins")) for w in _TOKEN_RE.findall(p)}
    # A token with no letter ("1", "32", "495") never identifies an item on
    # its own: a model passing an ORDINAL ("1") must match nothing, not the
    # first item that happens to contain a 1. "cr2032" and "125w" keep.
    return frozenset(
        t for t in _TOKEN_RE.findall(payload.lower())
        if t not in stop and any(ch.isalpha() for ch in t)
    )


def match_score(query: str, item: str, identity_cfg: dict | None = None) -> tuple[float, int]:
    """``(containment, shared)`` — the share of the SMALLER side's words found
    in the other, and how many words that is. Symmetric on purpose: the user's
    "bought the chain" is inside the stored Bauhaus line, and a stored
    "chain for infrared heater" is inside a resolution of the whole Bauhaus
    run; both mean the same item is done."""
    return _containment(item_tokens(query, identity_cfg), item_tokens(item, identity_cfg))


def _containment(a: frozenset[str], b: frozenset[str]) -> tuple[float, int]:
    if not a or not b:
        return (0.0, 0)
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    shared = len(small & big)
    return (shared / len(small), shared)


def _dated_on_or_before(item_date: str, tombstone: str) -> bool:
    """True when the tombstone covers the item: no date on either side keeps
    the pre-dated-ledger meaning (covers everything)."""
    if not tombstone or not item_date:
        return True
    a, b = _parse_iso(item_date), _parse_iso(tombstone)
    if a is None or b is None:
        return True
    return a <= b


def exclude_resolved(loops: list[OpenLoop], resolved: set[str] | dict[str, str],
                     *, identity_cfg: dict | None = None,
                     resolve_cfg: dict | None = None) -> list[OpenLoop]:
    """D — drop loops the user has marked done.

    Three tests, any one enough: the raw storage key (every key already on disk
    keeps working), :func:`loop_identity` (one spelling resolves the ITEM), and
    word containment at the ``resolve:`` thresholds — the 2026-09-14 case,
    where the ledger held the agent's paraphrase of every item and matched none
    of them. A dated tombstone only covers items dated on or before it.
    """
    if not resolved:
        return list(loops)
    ledger = resolved if isinstance(resolved, dict) else {k: "" for k in resolved}
    cfg = resolve_cfg if isinstance(resolve_cfg, dict) else _FALLBACK_RESOLVE
    min_c = float(cfg.get("min_containment", 1.0) or 1.0)
    min_t = int(cfg.get("min_tokens", 2) or 1)
    by_identity: dict[str, str] = {}
    for k, d in ledger.items():
        ident = loop_identity(k, identity_cfg)
        if ident not in by_identity or d > by_identity[ident]:
            by_identity[ident] = d
    # Tokenize the ledger ONCE — it is the outer term of an O(loops × keys)
    # scan that runs on every rebuild.
    key_tokens = {k: item_tokens(k, identity_cfg) for k in ledger}

    def _covered(lp: OpenLoop) -> bool:
        key, ident = loop_key(lp.text), loop_identity(lp.text, identity_cfg)
        if key in ledger and _dated_on_or_before(lp.source_date, ledger[key]):
            return True
        if ident in by_identity and _dated_on_or_before(lp.source_date, by_identity[ident]):
            return True
        mine = item_tokens(lp.text, identity_cfg)
        if not mine:
            return False
        for k, d in ledger.items():
            if not _dated_on_or_before(lp.source_date, d):
                continue
            c, n = _containment(key_tokens[k], mine)
            if c >= min_c and n >= min_t:
                return True
        return False

    return [lp for lp in loops if not _covered(lp)]


def classify_text(text: str, cues: dict[str, list[str]]) -> str | None:
    """Category of a single free-form item via the cue config, or None when no cue
    matches. First match wins (cues ordered by specificity), same as the
    line-scanner. Used by the capture tool, where the user has ALREADY signalled
    intent explicitly — so a no-match means "couldn't classify", not "not an
    intent", and the caller supplies its own default."""
    low = clean_line(text).lower()
    if not low:
        return None
    for category, phrases in cues.items():
        if any(cue_in(low, p) for p in phrases):
            return category
    return None


# ── E — the CAPTURED ledger (2026-07-15). Until now the store was materialized
# from ``journal/user/*.md`` ALONE, so an intent stated in CHAT — the channel
# where users most naturally say "need to buy X" — could never become an open
# loop. It was silently dropped, and because the agent had no tool to add one
# either, it answered "Logged for follow-up" with nothing behind it (a Rule 16
# fabrication caused by a Rule 21 capability gap).
#
# The ledger is a durable JSON sidecar because materialize REGENERATES the store
# from the journal on every rebuild — an item written straight to open-loops.md
# would be wiped by the next journal edit. Captured loops are merged back in as
# first-class candidates, so they still flow through C (age cap), D (resolved
# exclude) and A+B (LLM curation) exactly like journal-sourced ones. ──


def load_captured_loops(vault_reader: object) -> list[OpenLoop]:
    """E — open loops captured outside the journal (chat, tool). Read by DIRECT
    file I/O from ``captured-open-loops.json``; fail-soft to empty. Malformed
    records are skipped individually so one bad row can't empty the ledger."""
    import json  # noqa: PLC0415

    p = _captured_ledger_path(vault_reader)
    if p is None or not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return []
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    out: list[OpenLoop] = []
    for rec in items:
        if not isinstance(rec, dict):
            continue
        text = str(rec.get("text") or "").strip()
        if not text:
            continue
        out.append(OpenLoop(
            text=text,
            category=str(rec.get("category") or "todo"),
            source_line=str(rec.get("source_line") or text),
            source_date=str(rec.get("source_date") or ""),
            capture_turn=str(rec.get("capture_turn") or ""),
            capture_source=str(rec.get("capture_source") or ""),
        ))
    return out


def _superseded_by(
    existing: list[OpenLoop], incoming: list[OpenLoop],
    identity_cfg: dict | None,
) -> set[int]:
    """Indices of ``existing`` rows that ``incoming`` replaces outright.

    Fires only when the tool captured during a turn whose cue-scanner rows are
    already on the ledger, and only when the tool's items COVER the scanner line
    — the agent lifting "<url>" out of "note to buy: <url>" replaces it, whereas
    an agent that captured just "milk" out of "need to buy milk and eggs" does
    not, so that line stays and the eggs survive.

    Returns an empty set on anything unknown (no turn, legacy rows, journal
    loops), which is the safe direction: at worst the twin remains visible, and
    identity dedup has already collapsed the common case.
    """
    turns = {lp.capture_turn for lp in incoming
             if lp.capture_source == "tool" and lp.capture_turn}
    if not turns:
        return set()
    cfg = identity_cfg if identity_cfg is not None else _identity_defaults()
    connectives = _flatten_lang_lists(cfg.get("connectives"))
    payloads = [strip_lead_in(lp.text, cfg) for lp in incoming]
    return {
        i for i, lp in enumerate(existing)
        if lp.capture_source == "chat_cue" and lp.capture_turn in turns
        and covers_payload(strip_lead_in(lp.text, cfg), payloads, connectives)
    }


def add_captured_loops(
    vault_writer: object,
    loops: list[OpenLoop],
    *,
    vault_reader: object = None,
    identity_cfg: dict | None = None,
) -> tuple[list[OpenLoop], list[OpenLoop]]:
    """E — append captured loops to the ledger (idempotent union by
    :func:`loop_identity`) and persist by DIRECT file I/O.

    Returns ``(all_loops, newly_added)``. ``newly_added`` is what the CALLER may
    truthfully tell the user it captured — an already-known item adds nothing and
    must not be reported as a fresh capture (Rule 16).

    RAISES ``OSError`` when there IS something new but it cannot be persisted.
    This must not degrade to ``newly_added=[]``: that is indistinguishable from
    "already on the list", so the agent would cheerfully report the item as
    handled when it never reached disk — the very fabrication this ledger exists
    to prevent. An empty ``newly_added`` therefore means exactly one thing:
    everything was already captured.

    CONCURRENCY — this function MUST stay synchronous with no ``await``. Its two
    callers race by design on the same turn: the chat cue engine fires when the
    user message lands, the ``capture_open_loop`` tool fires seconds later in the
    same event loop. Read-modify-write over a JSON file is only safe here because
    a sync function runs to completion without yielding to the loop, making it
    atomic against the other caller. Adding an ``await`` anywhere in this body
    would open a lost-update window between the read and the write — in the one
    subsystem whose entire job is to never silently drop an item. (Cross-PROCESS
    is not a concern: only chat paths in the web process write this ledger;
    ``materialize_curated`` in the scheduler only reads it.)
    """
    import json  # noqa: PLC0415

    reader = vault_reader if vault_reader is not None else vault_writer
    existing = load_captured_loops(reader)

    # The deliberate capture replaces this turn's automatic scan of the same
    # message (see :func:`_superseded_by` for the loses-nothing guard).
    drop_idx = _superseded_by(existing, loops, identity_cfg)
    if drop_idx:
        existing = [lp for i, lp in enumerate(existing) if i not in drop_idx]

    seen = {loop_identity(lp.text, identity_cfg) for lp in existing}
    merged = list(existing)
    added: list[OpenLoop] = []
    for lp in loops:
        key = loop_identity(lp.text, identity_cfg)
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(lp)
        added.append(lp)
    # A supersede with nothing new still has to reach disk — the row it removed
    # would otherwise be back on the next read.
    if not added and not drop_idx:
        return merged, []  # genuinely nothing new — safe to report as such

    p = _captured_ledger_path(vault_writer) or (
        _captured_ledger_path(vault_reader) if vault_reader is not None else None
    )
    if p is None:
        raise OSError("captured-loops ledger path unresolvable (no VaultPaths)")
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {"items": [
            {"text": lp.text, "category": lp.category,
             "source_line": lp.source_line, "source_date": lp.source_date,
             "capture_turn": lp.capture_turn, "capture_source": lp.capture_source}
            for lp in merged
        ]}
        p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        raise
    except Exception as e:  # pragma: no cover — json/encoding pathologies
        raise OSError(f"captured-loops ledger write failed: {e}") from e
    return merged, added


async def capture_attachment_loop(
    vault_reader: object,
    vault_writer: object,
    *,
    item_text: str,
    category: str = "",
    attachment_logical_path: str = "",
    caption: str = "",
    root_dir: str = "",
) -> tuple[bool, int]:
    """Capture ONE open loop that came from an inbound photo/file.

    Returns ``(added, total_on_list)``. ``added`` is False when the item was
    already known — the caller MUST NOT report a fresh capture in that case
    (Rule 16: the same contract ``add_captured_loops`` documents, and the
    reason ``capture_open_loop`` reports added and already-known separately).

    This is the delivery path for the ``open_loop`` attachment destination
    (2026-08-16). It exists so a channel does not hand-roll a second writer
    for this ledger: the sequence below — un-resolve, add, re-materialize —
    is exactly what the ``capture_open_loop`` tool does, and a channel that
    skipped the un-resolve step would silently drop any item the user had
    previously ticked off, while one that skipped the re-materialize would
    write an item that does not appear in the agent's ambient block until
    something else happens to rebuild it.

    **The photo's path rides in ``source_line``, not in a new field.**
    ``add_captured_loops`` serializes an explicit list of keys, so an
    ``attachment`` field added to :class:`OpenLoop` would be dropped on write
    with no error — in the one subsystem whose entire job is never to lose an
    item. ``source_line`` is documented as "the raw line it was extracted
    from", and for a photo capture the honest source really is the caption
    plus the file it came with.

    Wrapped in ``trusted_scope`` because ``materialize_curated`` writes
    ``memory/open-loops.md`` through the VaultWriter: a channel webhook has
    authorized no contract action, so without it every capture would raise
    ``ContractBypassError``. Same reasoning (and same shape) as
    ``ReceiptIngest._capture_follow_ups``.
    """
    from agntspace.infra.timezone import local_today  # noqa: PLC0415

    item_text = str(item_text or "").strip()
    if not item_text or vault_writer is None:
        return (False, 0)

    cues = load_intent_cues(root_dir)
    identity_cfg = load_identity_config(root_dir)
    today = local_today()

    category = str(category or "").strip().lower()
    if category not in _ATTACHMENT_LOOP_CATEGORIES:
        # Same fallback ladder the tool uses: classify from the wording, and
        # land on the generic To Do list rather than dropping an item the
        # user deliberately sent a photo for.
        category = classify_text(item_text, cues) or "todo"

    source_bits = [b for b in (caption.strip(), attachment_logical_path.strip()) if b]
    loop = OpenLoop(
        text=clean_line(item_text),
        category=category,
        source_line=" — ".join(source_bits) or item_text,
        source_date=today,
        capture_source="attachment",
    )

    scope = getattr(vault_writer, "trusted_scope", None)
    if scope is None:  # pragma: no cover — stub writers in tests
        return _do_capture_attachment_loop(
            vault_reader, vault_writer, loop, cues, identity_cfg, today,
        )
    with scope("attachment_open_loop_capture"):
        added, total = _do_capture_attachment_loop(
            vault_reader, vault_writer, loop, cues, identity_cfg, today,
        )
        # Re-materialize so the item is in the ambient block on the next turn.
        # llm=None skips the curator deliberately — a just-captured item must
        # never be curated away on arrival.
        try:
            result = await materialize_curated(
                vault_reader, vault_writer, cues,
                curation_cfg=load_curation_config(root_dir),
                identity_cfg=identity_cfg, llm=None,
                today=today, today_date=today,
            )
            total = int(result.get("count", 0) or 0) or total
        except Exception:
            # The item IS on the ledger — that write already succeeded and
            # raised on failure. A materialize failure costs freshness of the
            # rendered list, not the capture, so it must not be reported as a
            # failed capture. Keep the LEDGER count rather than dropping to
            # zero: reporting "0 items on the list" right after adding one is
            # a number that contradicts the sentence beside it (Rule 20).
            log.warning("open-loop attachment capture: materialize failed", exc_info=True)
    return (added, total)


def _do_capture_attachment_loop(
    vault_reader: object,
    vault_writer: object,
    loop: OpenLoop,
    cues: dict[str, list[str]],
    identity_cfg: dict,
    today: str,
) -> tuple[bool, int]:
    """Ledger half of :func:`capture_attachment_loop` (sync, no ``await``).

    Kept synchronous and separate on purpose: ``add_captured_loops`` is only
    atomic against its concurrent callers because it never yields, so the
    un-resolve + add pair must not have an await threaded through it.
    """
    # Capture beats the resolved ledger — re-adding something previously
    # marked done must un-resolve it, or `exclude_resolved` would eat it.
    remove_resolved_keys(
        vault_writer, [loop.text], vault_reader=vault_reader, identity_cfg=identity_cfg,
    )
    _all, added = add_captured_loops(
        vault_writer, [loop], vault_reader=vault_reader, identity_cfg=identity_cfg,
    )
    return (bool(added), len(_all))


# Categories `capture_attachment_loop` accepts verbatim. Mirrors the
# `capture_open_loop` tool's enum; anything else is re-classified from the
# item's own wording rather than trusted.
_ATTACHMENT_LOOP_CATEGORIES = frozenset({"shopping", "todo", "followup"})  # arch:deterministic — mirrors capture_open_loop's enum


# ── Chat filter (2026-09-14) ─────────────────────────────────────────────────
# Chat is also where the user OPERATES the agent — "call browser_submit on
# ref_13", "Use the read_inbox tool", "Reply with JSON only: {…}", "Shopping
# list please". Every one of those matched a cue and landed on the list as a
# to-do (11 of 35 rows on the live vault). Three signals separate an
# instruction to the machinery from an intent: the line names a registered
# tool (mechanical — the registry is the source, never a hand-kept list),
# carries code or a JSON literal (syntax), or is a REQUEST / too long to be an
# item (strategy — cues.yaml `chat_filter:`).

_FALLBACK_CHAT_FILTER: dict = {  # arch:deterministic — degraded-mode only; cues.yaml `chat_filter:` is source of truth
    "max_line_chars": 200,
    "request_markers": {"en": ["please", "show me", "give me", "list my", "tell me"]},
    "directive_markers": {"en": ["screen_id", "ref_", "the tool", "tool call",
                                 "system prompt", "agent"]},
}

_CODE_SPAN_RE = re.compile(r"`[^`]+`")  # arch:deterministic — markdown inline code, a format token
_JSON_LITERAL_RE = re.compile(r"\{\s*\"[^\"]+\"\s*:")  # arch:deterministic — a JSON object literal, a format token
_IDENTIFIER_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+")  # arch:deterministic — snake_case token shape


def load_chat_filter_config(vault_root: str | None = None) -> dict:
    """The ``chat_filter:`` block of cues.yaml. Boot-safe: degrades to the fallback."""
    import yaml  # noqa: PLC0415

    for p in _cues_yaml_candidates(vault_root):
        try:
            if not p.is_file():
                continue
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            block = data.get("chat_filter") if isinstance(data, dict) else None
            if isinstance(block, dict) and block:
                merged = dict(_FALLBACK_CHAT_FILTER)
                merged.update(block)
                return merged
        except Exception:
            continue
    return dict(_FALLBACK_CHAT_FILTER)


def is_agent_directive(line: str, chat_cfg: dict | None = None, *,
                       known_tool_names: set[str] | frozenset[str] | None = None) -> bool:
    """True when a chat line is addressed to the agent's machinery or asks for
    something now, rather than stating an intent to keep.

    A line naming a registered tool ("call browser_submit", "use the
    read_inbox tool") is an instruction, whatever cue it also carries. So is
    one with inline code or a JSON literal. ``request_markers`` catch "shopping
    list please" (a request FOR the list, captured as an item on it) and
    ``directive_markers`` the operator vocabulary; ``max_line_chars`` stops a
    pasted brief from becoming a to-do. Whole-word (``cue_in``) except a
    marker that ends in ``_`` (``ref_``), which is a prefix by construction.
    """
    cfg = chat_cfg if isinstance(chat_cfg, dict) else _FALLBACK_CHAT_FILTER
    s = clean_line(line)
    if not s:
        return False
    max_len = int(cfg.get("max_line_chars", 0) or 0)
    if max_len and len(s) > max_len:
        return True
    if _CODE_SPAN_RE.search(s) or _JSON_LITERAL_RE.search(s):
        return True
    if known_tool_names:
        for ident in _IDENTIFIER_RE.findall(s):
            if ident.lower() in known_tool_names:
                return True
    low = s.lower()
    for marker in _flatten_lang_lists(cfg.get("request_markers")) + _flatten_lang_lists(cfg.get("directive_markers")):
        if marker.endswith("_"):
            if marker in low:
                return True
        elif cue_in(low, marker):
            return True
    return False


def capture_from_text(
    text: str,
    cues: dict[str, list[str]],
    *,
    source_date: str = "",
    min_chars: int = _DEFAULT_MIN_CHARS,
    question_prefixes: list[str] | None = None,
    capture_turn: str = "",
    capture_source: str = "",
    chat_cfg: dict | None = None,
    known_tool_names: set[str] | frozenset[str] | None = None,
) -> list[OpenLoop]:
    """E — cue-extract open loops from free-form (chat) text, dated ``source_date``.

    Same engine as the journal path (:func:`extract_open_loops`) against the same
    ``cues.yaml`` — a chat line and a journal line mean the same thing, which is
    the whole point: "need to buy X" must register wherever the user says it.
    Captures verbatim, never paraphrases (Rule 16).

    Differs from the journal path in TWO ways: interrogative lines are dropped
    (:func:`is_question`) — journals state; chat asks — and so are lines that
    operate the agent (:func:`is_agent_directive`). "what do I need to buy?"
    carries the shopping cue verbatim, and "call browser_submit" carries the
    follow-up one; without both filters the user's own question and their
    instructions land on their list. Deliberately conservative: a skipped line
    is recoverable via the ``capture_open_loop`` tool, whereas a false capture
    pollutes a list the user trusts.
    """
    qp = question_prefixes if question_prefixes is not None else load_question_prefixes()
    ccfg = chat_cfg if chat_cfg is not None else load_chat_filter_config()
    kept_lines = [
        ln for ln in (text or "").splitlines()
        if not is_question(ln, qp)
        and not is_agent_directive(ln, ccfg, known_tool_names=known_tool_names)
    ]
    if not kept_lines:
        return []
    loops = extract_open_loops("\n".join(kept_lines), cues, min_chars=min_chars)
    stamp = {k: v for k, v in (
        ("source_date", source_date),
        ("capture_turn", capture_turn),
        ("capture_source", capture_source),
    ) if v}
    if not stamp:
        return loops
    return [replace(lp, **stamp) for lp in loops]


def merge_captured(
    journal_loops: list[OpenLoop], captured_loops: list[OpenLoop],
    *, identity_cfg: dict | None = None,
) -> list[OpenLoop]:
    """E — fold the captured ledger into the journal-derived candidates.

    Deduped by :func:`loop_identity`, journal-sourced wins a tie (it carries the
    user's own dated record). Pure — the caller owns loading + persisting.
    """
    out = list(journal_loops)
    seen = {loop_identity(lp.text, identity_cfg) for lp in out}
    for lp in captured_loops:
        key = loop_identity(lp.text, identity_cfg)
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(lp)
    return out


def _flatten_completion_cues(curation_cfg: dict) -> list[str]:
    block = curation_cfg.get("completion_cues") if isinstance(curation_cfg, dict) else None
    out: list[str] = []
    if isinstance(block, dict):
        for lang_list in block.values():
            if isinstance(lang_list, list):
                out.extend(str(x).strip().lower() for x in lang_list if str(x).strip())
    elif isinstance(block, list):
        out.extend(str(x).strip().lower() for x in block if str(x).strip())
    return out


def extract_completion_context(entries: list[tuple[str, str]], completion_cues: list[str],
                               *, max_lines: int = 25) -> str:
    """B — pull journal lines that mention a completion cue ("bought the drill")
    so the LLM curator has the evidence to drop a now-done open item. Verbatim
    (Rule 16), capped."""
    if not completion_cues:
        return ""
    hits: list[str] = []
    for _date, text in entries:
        for raw in (text or "").splitlines():
            cleaned = clean_line(raw)
            low = cleaned.lower()
            if len(cleaned) >= 4 and any(c in low for c in completion_cues):
                hits.append(cleaned)
                if len(hits) >= max_lines:
                    return "\n".join(f"- {h}" for h in hits)
    return "\n".join(f"- {h}" for h in hits)


def format_candidates_for_curation(loops: list[OpenLoop]) -> str:
    """Pure — number the candidates 1..N for the LLM keep/drop prompt."""
    return "\n".join(f"{i}. [{lp.category}] {lp.text}" for i, lp in enumerate(loops, 1))


def parse_keep_indices(llm_text: str, n: int) -> set[int] | None:
    """Pure — parse the LLM's JSON keep-array into a set of 1..N indices.
    Returns None (→ caller FAILS OPEN, keeps all) when the output is missing /
    unparseable / out of range, so a confused model never silently empties the
    store. An explicit empty array ``[]`` IS honored (the model kept nothing)."""
    import json  # noqa: PLC0415

    if not isinstance(llm_text, str):
        return None
    m = re.search(r"\[[\s\d,]*\]", llm_text)
    if not m:
        return None
    try:
        arr = json.loads(m.group(0))
    except Exception:
        return None
    if not isinstance(arr, list):
        return None
    keep: set[int] = set()
    for x in arr:
        if isinstance(x, int) and 1 <= x <= n:
            keep.add(x)
        elif isinstance(x, float) and x.is_integer() and 1 <= int(x) <= n:
            keep.add(int(x))
    return keep


def apply_keep(loops: list[OpenLoop], keep: set[int]) -> list[OpenLoop]:
    """Pure — keep loops whose 1-based index is in ``keep``."""
    return [lp for i, lp in enumerate(loops, 1) if i in keep]


async def curate_with_llm(loops: list[OpenLoop], llm: object, curation_cfg: dict,
                          *, completion_context: str = "", model: str | None = None) -> list[OpenLoop]:
    """A+B — LLM keep/drop pass over cue-extracted candidates. FAIL-OPEN: no LLM,
    empty input, malformed output, or ANY exception → return ``loops`` unchanged.
    The LLM may only DROP (Rule 16 — it never sees or emits item TEXT to rewrite,
    only chooses which numbers to keep)."""
    if llm is None or not loops:
        return list(loops)
    prompt_tmpl = str(curation_cfg.get("prompt") or "").strip()
    if not prompt_tmpl:
        return list(loops)
    try:
        from agntspace.llm.base import Message  # noqa: PLC0415

        cues = ", ".join(_flatten_completion_cues(curation_cfg)) or "(none)"
        items = format_candidates_for_curation(loops)
        prompt = prompt_tmpl.replace("{items}", items).replace("{completion_cues}", cues)
        if completion_context:
            prompt = (
                "Recent journal lines that may indicate completed items:\n"
                f"{completion_context}\n\n" + prompt
            )
        call_kwargs = {
            "messages": [Message(role="user", content=prompt)],
            "max_tokens": 256,
            "temperature": 0.0,
        }
        if model:
            call_kwargs["model"] = model
        resp = await llm.complete(**call_kwargs)  # type: ignore[attr-defined]
        keep = parse_keep_indices(getattr(resp, "content", "") or "", len(loops))
        if keep is None:
            return list(loops)  # fail-open on unparseable output
        return apply_keep(loops, keep)
    except Exception:
        log.debug("open-loops LLM curation failed (non-fatal, keeping all)", exc_info=True)
        return list(loops)


def current_open_loops(
    vault_reader: object,
    cues: dict[str, list[str]],
    *,
    curation_cfg: dict | None = None,
    identity_cfg: dict | None = None,
    note_cfg: dict | None = None,
    split_cfg: dict | None = None,
    resolve_cfg: dict | None = None,
    vault_root: str = "",
    limit: int = 60,
    today_date: str = "",
) -> tuple[list[tuple[str, str]], list[OpenLoop], int, dict]:
    """The deterministic half of the pipeline — what is on the list RIGHT NOW,
    before any LLM has an opinion. ONE function, because the store writer and
    the ``resolve_open_loop`` tool must agree on the candidate set: a tool that
    matched against a different list than the one rendered would resolve
    items the user never saw. Returns ``(journal_entries, candidates,
    raw_count, identity_cfg)``; the entries ride along for the curator's
    completion context.

    A config the caller does not carry is loaded from ``vault_root`` — the
    VAULT copy, never the bundled one — because the ids in the rendered block
    are derived from ``identity_cfg`` and the tool resolves them with the
    vault's: two callers on two copies would mint two id vocabularies for one
    list. The boot and journal-save rebuilds pass only ``vault_root``.
    """
    cfg = curation_cfg if isinstance(curation_cfg, dict) else _FALLBACK_CURATION
    if identity_cfg is None:
        identity_cfg = load_identity_config(vault_root)
    if split_cfg is None:
        split_cfg = load_split_config(vault_root)
    if resolve_cfg is None:
        resolve_cfg = load_resolve_config(vault_root)

    # Gather — the SHARED walk, so rich notes are resolved here exactly as they
    # are for materialize_from_reader (this used to be a second copy).
    entries = gather_journal_texts(
        vault_reader, limit=limit,
        max_inline_chars=_note_inline_chars(note_cfg),
    )

    # E — chat/tool-captured loops join as first-class candidates BEFORE the
    # filters, so they age out (C), resolve (D) and curate (A+B) exactly like
    # journal-sourced ones. Merged on every rebuild because this function
    # REGENERATES the store from the journal — an item written straight to
    # open-loops.md would be wiped by the next journal edit.
    candidates = merge_captured(
        gather_open_loops(entries, cues, identity_cfg=identity_cfg),
        load_captured_loops(vault_reader), identity_cfg=identity_cfg,
    )
    # One bullet per ITEM — after the merge so a fragment and a stand-alone
    # capture of the same thing collapse together.
    candidates = split_enumerations(candidates, split_cfg, identity_cfg=identity_cfg)
    raw_count = len(candidates)

    # C — date cap.
    candidates = filter_by_age(candidates, int(cfg.get("max_age_days", 60) or 0), today_date)
    # D — resolved-ledger exclusion.
    candidates = exclude_resolved(
        candidates, load_resolved_ledger(vault_reader),
        identity_cfg=identity_cfg, resolve_cfg=resolve_cfg,
    )
    return entries, candidates, raw_count, identity_cfg


@dataclass(frozen=True)
class LoopMatch:
    """One ``resolve_open_loop`` input and what it matched on the current list."""

    query: str
    matched: OpenLoop | None
    # Every candidate that tied for best when nothing won outright — reported
    # so the caller can pick by id instead of the engine guessing.
    ambiguous: tuple[OpenLoop, ...] = ()


def match_open_loops(queries: list[str], loops: list[OpenLoop], *,
                     identity_cfg: dict | None = None,
                     resolve_cfg: dict | None = None) -> list[LoopMatch]:
    """Find each query on the list: by id (``^abc1234`` / ``#abc1234`` /
    ``abc1234``), then exact key or identity, then word containment at the
    ``tool_*`` thresholds. A tie for best is reported as ambiguous and matches
    NOTHING — an honest "which one?" beats resolving the wrong item.
    """
    cfg = resolve_cfg if isinstance(resolve_cfg, dict) else _FALLBACK_RESOLVE
    min_c = float(cfg.get("tool_min_containment", 0.75) or 0.0)
    min_t = int(cfg.get("tool_min_tokens", 1) or 1)
    by_id = {loop_id(lp.text, identity_cfg): lp for lp in loops}
    out: list[LoopMatch] = []
    for raw in queries:
        q = (raw or "").strip()
        if not q:
            continue
        handle = q.lstrip("^#").strip().lower()
        if handle in by_id:
            out.append(LoopMatch(q, by_id[handle]))
            continue
        key, ident = loop_key(q), loop_identity(q, identity_cfg)
        exact = [lp for lp in loops
                 if loop_key(lp.text) == key or loop_identity(lp.text, identity_cfg) == ident]
        if len(exact) == 1:
            out.append(LoopMatch(q, exact[0]))
            continue
        scored = []
        for lp in loops:
            c, n = match_score(q, lp.text, identity_cfg)
            if c >= min_c and n >= min_t:
                scored.append(((c, n), lp))
        if not scored:
            out.append(LoopMatch(q, None))
            continue
        best = max(s for s, _ in scored)
        winners = [lp for s, lp in scored if s == best]
        if len(winners) == 1:
            out.append(LoopMatch(q, winners[0]))
        else:
            out.append(LoopMatch(q, None, tuple(winners)))
    return out


async def materialize_curated(
    vault_reader: object,
    vault_writer: object,
    cues: dict[str, list[str]],
    *,
    curation_cfg: dict | None = None,
    identity_cfg: dict | None = None,
    note_cfg: dict | None = None,
    split_cfg: dict | None = None,
    resolve_cfg: dict | None = None,
    vault_root: str = "",
    llm: object = None,
    model: str | None = None,
    limit: int = 60,
    today: str = "",
    today_date: str = "",
) -> dict:
    """The full curated pipeline: :func:`current_open_loops` (gather → split →
    C date cap → D resolved-ledger exclude) → A+B (LLM curation, when enabled +
    llm present) → write. Every stage fail-open; a broken stage degrades to the
    prior candidate set. Returns ``{count, path, categories, dropped}``."""
    cfg = curation_cfg if isinstance(curation_cfg, dict) else _FALLBACK_CURATION
    today_date = today_date or today

    entries, candidates, raw_count, identity_cfg = current_open_loops(
        vault_reader, cues, curation_cfg=cfg, identity_cfg=identity_cfg,
        note_cfg=note_cfg, split_cfg=split_cfg, resolve_cfg=resolve_cfg,
        vault_root=vault_root, limit=limit, today_date=today_date,
    )
    # A+B — LLM curation (opt-in + llm present).
    if bool(cfg.get("enable_llm_curation", True)) and llm is not None:
        ctx = extract_completion_context(entries, _flatten_completion_cues(cfg))
        candidates = await curate_with_llm(
            candidates, llm, cfg, completion_context=ctx, model=model,
        )

    content = render_open_loops_markdown(candidates, date_label=today, identity_cfg=identity_cfg)
    try:
        await vault_writer.awrite(OPEN_LOOPS_PATH, content, trust_reason="open_loops_materialize")  # type: ignore[attr-defined]
    except Exception:
        log.debug("curated open-loops write failed", exc_info=True)
    return {
        "count": len(candidates),
        "dropped": max(0, raw_count - len(candidates)),
        "path": OPEN_LOOPS_PATH,
        "categories": sorted({lp.category for lp in candidates}),
    }
