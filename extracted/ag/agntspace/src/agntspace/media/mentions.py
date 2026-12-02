"""Transcript mentions — who and what a talk names, checked against its text.

Pure engine (2026-11-10). The model is asked for one JSON object listing,
per category, the people, products, books, companies, ideas, advice, links
and numbers a transcript contains. This module keeps only what the
transcript itself supports (Rule 16) and renders the result:

* a NAME entry (person, product, book, company) survives only when the
  spelling it was heard as appears in the transcript. A model may propose a
  corrected spelling for a misheard name ("Thropic" -> "Anthropic"); the
  entry then shows both, and says the correction was the model's.
* a QUOTE entry (idea, advice) survives only when its quote is verbatim in
  the transcript.
* a URL entry survives only when the address appears in the transcript.
* a NUMBER entry survives only when both its value and its quote appear.

Each entry's timestamp is the paragraph that actually contains it, never
the model's word for it. Name corrections the owner made are applied before
checking and win over the model's (the correction loop, Rule 27).

Which categories exist, how each is checked, their headings and their graph
type are strategy and live in the media-transcribe skill's ``media.yaml``
(``derive.kinds.mentions``). This file only knows the four check kinds.
"""

from __future__ import annotations

import base64
import json
import re
import unicodedata
from dataclasses import dataclass

# The four ways an entry can be held against the transcript. Structural
# vocabulary, not strategy: a category in YAML names one of these.
CHECKS = ("name", "quote", "url", "number")  # arch:deterministic — schema, not strategy

_DATA_PREFIX = "<!-- media:mentions-data:"
_DATA_SUFFIX = " -->"
_PARA_RE = re.compile(r"^\*\*\[(\d+(?::\d{2}){1,2})\]\*\*\s*(.*)$")
_JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


@dataclass(frozen=True)
class Paragraph:
    seconds: int
    stamp: str
    text: str
    norm: str


def _norm(text: str) -> str:
    """Casefolded, NFKC, quote/dash-unified, whitespace-collapsed."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    text = (
        text.replace("‘", "'").replace("’", "'")
        .replace("“", '"').replace("”", '"')
        .replace("–", "-").replace("—", "-")
    )
    return re.sub(r"\s+", " ", text).casefold().strip()


def _stamp_seconds(stamp: str) -> int:
    parts = [int(p) for p in stamp.split(":")]
    total = 0
    for p in parts:
        total = total * 60 + p
    return total


def parse_paragraphs(body: str) -> list[Paragraph]:
    """The transcript's timed paragraphs (``**[m:ss]** text`` lines)."""
    out: list[Paragraph] = []
    for line in body.splitlines():
        m = _PARA_RE.match(line.strip())
        if not m:
            continue
        stamp, text = m.group(1), m.group(2)
        out.append(Paragraph(_stamp_seconds(stamp), stamp, text, _norm(text)))
    return out


def _contains_term(haystack: str, term: str) -> bool:
    """Whole-word containment of an already-normalized term.

    Word boundaries are Unicode-aware (``\\w``), so "Cole" does not match
    inside "Coles"' neighbour "Colette" and the check works in any script.
    """
    if not term:
        return False
    return re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", haystack) is not None


def parse_model_json(text: str) -> dict:
    """The model's JSON object, from a fenced block or the bare answer.

    Raises ``ValueError`` when no object can be read: an unreadable answer
    is a failed call, which the caller retries, never an empty result.
    """
    raw = str(text or "").strip()
    m = _JSON_FENCE.search(raw)
    candidate = m.group(1) if m else raw
    if not m:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("no JSON object in the mentions answer")
        candidate = candidate[start:end + 1]
    data = json.loads(candidate)
    if not isinstance(data, dict):
        raise ValueError("the mentions answer is not a JSON object")
    return data


def _corrections_index(corrections: list[dict] | None) -> dict[str, str]:
    """``heard`` (normalized) -> the owner's name. An empty name means
    "this is not a name": the entry is dropped (the negative answer)."""
    index: dict[str, str] = {}
    for c in corrections or []:
        if not isinstance(c, dict):
            continue
        heard = _norm(c.get("heard", ""))
        if heard:
            index[heard] = str(c.get("name") or "").strip()
    return index


def _clean(value, limit: int) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _paragraph_for(paragraphs: list[Paragraph], term: str, wanted: str) -> list[str]:
    """Stamps of paragraphs containing ``term``; ``wanted`` first if valid."""
    hits = [p.stamp for p in paragraphs if _contains_term(p.norm, term)]
    if wanted and wanted in hits:
        hits.remove(wanted)
        hits.insert(0, wanted)
    return hits


def _quote_stamp(paragraphs: list[Paragraph], quote_norm: str) -> str:
    probe = quote_norm[:60]
    for p in paragraphs:
        if probe and probe in p.norm:
            return p.stamp
    return ""


def verify(
    answer: dict,
    body: str,
    categories: list[dict],
    *,
    corrections: list[dict] | None = None,
    max_items: int = 25,
    max_times: int = 3,
) -> dict:
    """Keep what the transcript supports; count what it does not.

    ``categories`` are the YAML entries (``key``, ``check``, optional
    ``graph_type``). Returns ``{"categories": {key: [entry]}, "kept": n,
    "dropped": {key: n}}``. Never raises on a malformed entry — it is
    dropped and counted (Rule 20: a dropped entry is still a number the
    reader sees).
    """
    paragraphs = parse_paragraphs(body)
    whole = _norm(body)
    fixes = _corrections_index(corrections)
    out: dict[str, list[dict]] = {}
    dropped: dict[str, int] = {}
    kept_total = 0

    for cat in categories:
        key = str(cat.get("key") or "")
        check = str(cat.get("check") or "")
        if not key or check not in CHECKS:
            continue
        items = answer.get(key) or []
        if not isinstance(items, list):
            items = []
        kept: list[dict] = []
        seen: dict[str, dict] = {}
        lost = 0
        for item in items:
            if not isinstance(item, dict):
                lost += 1
                continue
            entry = _verify_one(item, check, paragraphs, whole, fixes, max_times, cat)
            if entry is None:
                lost += 1
                continue
            ident = _norm(entry.get("name") or entry.get("quote") or entry.get("url") or "")
            if ident in seen:
                prior = seen[ident]
                for t in entry.get("times", []):
                    if t not in prior["times"] and len(prior["times"]) < max_times:
                        prior["times"].append(t)
                continue
            if len(kept) >= max_items:
                lost += 1
                continue
            seen[ident] = entry
            kept.append(entry)
        out[key] = kept
        dropped[key] = lost
        kept_total += len(kept)
    return {"categories": out, "kept": kept_total, "dropped": dropped}


def _verify_one(
    item: dict, check: str, paragraphs: list[Paragraph], whole: str,
    fixes: dict[str, str], max_times: int, cat: dict | None = None,
) -> dict | None:
    wanted = _clean(item.get("time"), 12)
    note = _clean(item.get("note"), 240)
    if check == "name":
        name = _clean(item.get("name"), 120)
        heard = _clean(item.get("heard"), 120) or name
        heard_norm = _norm(heard)
        if not heard_norm or not _contains_term(whole, heard_norm):
            # Try the proposed name itself: a model that "corrected" a name
            # the transcript spells right still names something real.
            if name and _contains_term(whole, _norm(name)):
                heard, heard_norm = name, _norm(name)
            else:
                return None
        corrected_by = ""
        if heard_norm in fixes:
            owner_name = fixes[heard_norm]
            if not owner_name:
                return None  # the owner said this is not a name
            if _norm(owner_name) != heard_norm:
                corrected_by = "you"
            name = owner_name
        elif name and _norm(name) != heard_norm:
            corrected_by = "model"
        else:
            name = heard
        times = _paragraph_for(paragraphs, heard_norm, wanted)[:max_times]
        entry = {"name": name, "note": note, "times": times}
        if corrected_by:
            entry["heard"] = heard
            entry["corrected_by"] = corrected_by
        author = _clean(item.get("author"), 120)
        if author and _contains_term(whole, _norm(author)):
            entry["author"] = author
        role = _clean(item.get("role"), 80)
        if role:
            entry["role"] = role
        if item.get("sponsor") is True:
            entry["sponsor"] = True
        return entry
    if check == "quote":
        quote = _clean(item.get("quote"), 600).strip('"“”')
        qn = _norm(quote)
        if len(qn) < 8 or qn not in whole:
            return None
        text = _clean(item.get("text") or item.get("name"), 240)
        return {"text": text or quote, "quote": quote, "note": note,
                "times": [s for s in [_quote_stamp(paragraphs, qn)] if s]}
    if check == "url":
        url = _clean(item.get("url") or item.get("name"), 300)
        bare = _norm(re.sub(r"^https?://(www\.)?", "", url)).rstrip("/")
        if len(bare) < 4 or bare not in whole:
            return None
        return {"url": url, "note": note,
                "times": _paragraph_for(paragraphs, bare, wanted)[:max_times]}
    if check == "number":
        value = _clean(item.get("value") or item.get("name"), 60)
        quote = _clean(item.get("quote"), 600).strip('"“”')
        if not value or _norm(value) not in whole:
            return None
        # A figure, not a vague amount ("a few weeks"). Digits are the same
        # test in every script (Unicode \d).
        if (cat or {}).get("require_digit") and not re.search(r"\d", value):
            return None
        qn = _norm(quote)
        if len(qn) < 8 or qn not in whole or _norm(value) not in qn:
            return None
        return {"value": value, "quote": quote, "note": note,
                "times": [s for s in [_quote_stamp(paragraphs, qn)] if s]}
    return None


def encode_data(data: dict) -> str:
    """The verified result as one HTML comment line (base64 JSON).

    Base64 because the payload is user-adjacent text: a ``-->`` inside a
    quote would end a plain comment early.
    """
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return _DATA_PREFIX + base64.b64encode(raw).decode("ascii") + _DATA_SUFFIX


_OPEN = "<!-- media:derive:mentions -->"
_CLOSE = "<!-- /media:derive:mentions -->"


def _last_section(text: str) -> str | None:
    """The body of the LAST Mentions section, or ``None``.

    The engine appends its section at the end of the document, so the
    last one is the engine's. A marker earlier in the file (a title or
    transcript line a publisher wrote) is not.
    """
    text = str(text or "")
    start = text.rfind(_OPEN)
    if start == -1:
        return None
    end = text.find(_CLOSE, start)
    if end == -1:
        return None
    return text[start + len(_OPEN):end]


def _valid_data(data) -> bool:
    if not isinstance(data, dict):
        return False
    cats = data.get("categories")
    if not isinstance(cats, dict):
        return False
    return all(
        isinstance(k, str) and isinstance(v, list) and all(isinstance(e, dict) for e in v)
        for k, v in cats.items()
    )


def decode_data(text: str) -> dict | None:
    """The verified result embedded in a transcript, or ``None``.

    Read only from the last Mentions section (never the frontmatter or
    the transcript text, which a publisher controls), and only when its
    shape is the one :func:`verify` writes. Anything else is treated as
    no Mentions, never as an error that stops a search.
    """
    section = _last_section(text)
    if section is None:
        return None
    start = section.rfind(_DATA_PREFIX)
    if start == -1:
        return None
    rest = section[start + len(_DATA_PREFIX):]
    end = rest.find(_DATA_SUFFIX)
    if end == -1:
        return None
    try:
        data = json.loads(base64.b64decode(rest[:end].strip(), validate=True).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    return data if _valid_data(data) else None


def _times(entry: dict) -> str:
    return ", ".join(f"[{t}]" for t in entry.get("times") or [])


def render(data: dict, categories: list[dict], labels: dict) -> str:
    """Markdown for the Mentions section (without its ``##`` heading).

    ``labels`` carries the user-visible words (``inferred``, ``sponsor``,
    ``heard_as``, ``corrected_by_model``, ``corrected_by_you``, ``by``,
    ``checked``) from YAML, so nothing a reader sees is typed here.
    """
    lines: list[str] = []
    cats = data.get("categories") or {}
    for cat in categories:
        key = str(cat.get("key") or "")
        entries = cats.get(key) or []
        if not entries:
            continue
        lines.append(f"### {cat.get('heading') or key}")
        lines.append("")
        for e in entries:
            lines.append("- " + _render_entry(e, cat, labels))
        lines.append("")
    dropped = sum(int(v) for v in (data.get("dropped") or {}).values())
    checked = str(labels.get("checked") or "").format(kept=data.get("kept", 0), dropped=dropped)
    if checked:
        lines.append(f"*{checked}*")
    return "\n".join(lines).strip()


def _render_entry(e: dict, cat: dict, labels: dict) -> str:
    check = str(cat.get("check") or "")
    parts: list[str] = []
    if check == "name":
        head = f"**{e.get('name', '')}**"
        if e.get("heard"):
            who = labels.get("corrected_by_you") if e.get("corrected_by") == "you" else labels.get("corrected_by_model")
            head += f" ({str(labels.get('heard_as') or '').format(heard=e['heard'])}{', ' + who if who else ''})"
        parts.append(head)
        if e.get("author"):
            parts.append(str(labels.get("by") or "").format(author=e["author"]))
        if e.get("role"):
            role = e["role"]
            if cat.get("inferred") and labels.get("inferred"):
                role = f"{role} ({labels['inferred']})"
            parts.append(role)
        if e.get("note"):
            parts.append(e["note"])
        if e.get("sponsor") and labels.get("sponsor"):
            parts.append(str(labels["sponsor"]))
    elif check == "quote":
        parts.append(f"**{e.get('text', '')}**")
        if _norm(e.get("quote", "")) != _norm(e.get("text", "")):
            parts.append(f"\"{e.get('quote', '')}\"")
        if e.get("note"):
            parts.append(e["note"])
    elif check == "url":
        parts.append(f"<{e.get('url', '')}>")
        if e.get("note"):
            parts.append(e["note"])
    elif check == "number":
        parts.append(f"**{e.get('value', '')}**")
        if e.get("note"):
            parts.append(e["note"])
        parts.append(f"\"{e.get('quote', '')}\"")
    stamp = _times(e)
    text = " — ".join(p for p in parts if p)
    return f"{text} · {stamp}" if stamp else text


def is_bare_name(name: str) -> bool:
    """A single word in a cased script: "Tiffany", "Jeremy".

    Such a name identifies nobody on its own and would merge different
    people in the graph. Scripts without letter case (Chinese, Japanese,
    Thai, Arabic...) write full names without spaces, so a single token
    there is never treated as bare (Rule 11).
    """
    tokens = str(name or "").split()
    if len(tokens) != 1:
        return False
    word = tokens[0]
    return any(ch.isupper() or ch.islower() for ch in word)


def graph_entities(data: dict, categories: list[dict]) -> list[tuple[str, str]]:
    """``(entity_type, name)`` for the knowledge graph.

    Only name categories that declare a ``graph_type``; a sponsor read is an
    advertisement, not something the talk is about, so it is left out when
    the category says ``graph_sponsors: false``.
    """
    out: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    cats = data.get("categories") or {}
    for cat in categories:
        gtype = str(cat.get("graph_type") or "")
        if not gtype or cat.get("check") != "name":
            continue
        for e in cats.get(str(cat.get("key") or "")) or []:
            if e.get("sponsor") and not cat.get("graph_sponsors", False):
                continue
            name = str(e.get("name") or "").strip()
            if cat.get("graph_bare_names") is False and is_bare_name(name):
                continue
            pair = (gtype, name)
            if name and pair not in seen:
                seen.add(pair)
                out.append(pair)
    return out


def all_names(data: dict) -> list[dict]:
    """Every verified named entry, flattened, with its category key."""
    rows: list[dict] = []
    cats = data.get("categories") if isinstance(data, dict) else None
    for key, entries in (cats or {}).items():
        if not isinstance(entries, list):
            continue
        for e in entries:
            if isinstance(e, dict):
                rows.append({"category": str(key), **e})
    return rows



def ingest_view(raw_text: str) -> tuple[str, str] | None:
    """What ingest takes from a transcript that carries verified Mentions.

    Returns ``(entities_block, section_markdown)``: the entity lines in the
    ``- type: Name`` form ingest's graph step parses, and the Mentions
    section (heading included, data comment removed) for the wiki page.
    ``None`` when the transcript has no Mentions yet.
    """
    data = decode_data(raw_text)
    if data is None:
        return None
    pairs = data.get("graph_entities") or []
    entities_block = "\n".join(
        f"- {pair[0]}: {pair[1]}" for pair in pairs
        if isinstance(pair, list | tuple) and len(pair) == 2 and pair[0] and pair[1]
    )
    body = _last_section(raw_text) or ""
    section = "\n".join(
        line for line in body.splitlines()
        if not line.startswith(_DATA_PREFIX)
    ).strip()
    return entities_block, section


def model_view(result: dict) -> dict:
    """A search result shaped for a MODEL, not a screen.

    Transcripts are web content (``source_trust: untrusted_web``): titles,
    notes and quotes are chosen by whoever published the video. The model
    therefore gets them only inside one prompt-guard envelope, which also
    marks the turn as having read untrusted content (so a destructive action
    later in the turn asks first). Counts stay outside the envelope: they are
    the system's own numbers. Gated transcripts were already left out by the
    caller and are reported as ``withheld``.
    """
    from agntspace.security.prompt_guard import sanitize_for_llm

    lines: list[str] = []
    for row in result.get("items") or []:
        label = row.get("name") or row.get("text") or row.get("url") or row.get("value") or ""
        parts = [f"[{row.get('category', '')}] {label}"]
        if row.get("heard"):
            parts.append(f"(heard as {row['heard']})")
        for key in ("author", "role", "note"):
            if row.get(key):
                parts.append(f"{key}: {row[key]}")
        if row.get("quote") and row.get("quote") != label:
            parts.append(f"quote: \"{row['quote']}\"")
        if row.get("sponsor"):
            parts.append("sponsor read")
        times = ", ".join(row.get("times") or [])
        parts.append(f"video: {row.get('title', '')} ({row.get('source_url', '')}) at {times}")
        lines.append(" | ".join(parts))
    out: dict = {
        "ok": True,
        "total": int(result.get("total") or 0),
        "shown": len(lines),
        "has_more": bool(result.get("has_more")),
        "transcripts_without": int(result.get("transcripts_without") or 0),
        "withheld": int(result.get("withheld") or 0),
        "mentions": sanitize_for_llm("\n".join(lines), source="untrusted_web",
                                     context="transcript mentions") if lines else "",
    }
    notes: list[str] = []
    if out["withheld"]:
        notes.append(
            f"{out['withheld']} transcript(s) are in a gated folder and were not searched, "
            "because the current model is a cloud model. Switching to local mode includes them."
        )
    if out["transcripts_without"]:
        notes.append(
            f"{out['transcripts_without']} transcript(s) have no Mentions yet, so they were "
            "not searched. The user can run Mentions for them on the Media page."
        )
    if notes:
        out["note"] = " ".join(notes)
    return out
