# @scry.entry
# id: code.capture-checks~b09848c5
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:auto-capture", "auto-capture", "topic:loose-ends", "loose-ends",
#        "topic:secrets", "secrets", "topic:memory", "memory",
#        "scope:lib", "lib"]
# summary: >
#   The checks code makes on every item the capture model returns, and the
#   merge of new items with the ones found so far. Cited lines must exist
#   and be the originator's; code copies the quote; items with a secret, a
#   key prefix, 7 or more digits (written or spoken) or "password is" are
#   rejected whole; family, money, never and unlabelled items are dropped
#   and only counted; done and replaced need one of his lines. Also:
#   capture checks, sensitivity pj question 1438, family and money not
#   captured, same_as, settles, held_by, duplicate line, gist 200.
# rationale: >
#   The model's reply is not trusted: what may be kept about the
#   originator is decided by code.
# applies: >
#   changing what the capture pass may keep, debugging a rejected or
#   missing item, changing how items are merged or settled
# seeded_questions:
#   - "What does code check on a captured item?"
#   - "Why was a capture item rejected?"
#   - "Are family and money items kept by capture?"
#   - "capture settles done replaced held evidence"
# implements:
#   - "design.capture-pass-facts-loose-ends~2fb608d2"
# @scry.entry.end
"""Checks and merge for captured items (design sections 2 and 6).

A dropped or rejected item leaves a count in ``stats`` and nothing else.
"""
from __future__ import annotations

import re
from collections import Counter

from agent.lib import secret_redact
from agent.lib.capture.reader import Entry, iso

GIST_MAX = 200
TOPIC_MAX = 60
KINDS = ("loose_end", "fact")
SETTLES = ("done", "replaced", "held")

KEY_PREFIX = re.compile(
    r"(?<![A-Za-z0-9])(?:sk-|sk_live_|sk_test_|pk_live_|rk_live_|whsec_|ghp_|gho_"
    r"|github_pat_|glpat-|xox[abprs]-|AKIA|AIza|re_[A-Za-z0-9]{8}|r8_|hf_"
    r"|-----BEGIN)[A-Za-z0-9_\-]*")
_ISO = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?Z?)?")
_DIGITS = re.compile(r"\d(?:[ \-.()/]{0,2}\d){6,}")
_WORD = r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)"
_SPOKEN = re.compile(
    rf"\b(?:(?:double|triple)[ \-]+)?{_WORD}"
    rf"(?:(?:[\s,.\-]+|\s+dash\s+|\s+uh\s+|\s+um\s+)(?:(?:double|triple)[ \-]+)?{_WORD}\b){{6,}}",
    re.I)
_PASSWORD = re.compile(
    r"\b(?:pass ?word|pass ?code|pass ?phrase|pin)(?:\s+(?:number|code))?\s*"
    r"(?:is\b|'s\b|’s\b)", re.I)
# A backstop behind the model's label (question 1438: none is captured). The
# quote is kept with the item, so a line that also speaks of family or his own
# money drops the item. Words that are ordinary in project talk ("cost",
# "brother", "bank") count only after "my".
_FAMILY = re.compile(
    r"\b(?:mom|mum|mommy|dad|daddy|grandma|grandpa|wife|husband|girlfriend"
    r"|boyfriend|fianc[eé]e?)\b(?!\s+jokes?)"
    r"|\bmy (?:mother|father|brother|sister|son|daughter|kids?|children|parents"
    r"|family|aunt|uncle|cousin|niece|nephew|partner)\b", re.I)
_MONEY = re.compile(
    r"\b(?:salary|paycheck|mortgage|credit card)\b"
    r"|\bmy (?:pay|taxes|savings|debts?|loans?|rent|bank|401k)\b", re.I)


def private_in(text: str) -> str:
    """``"family"`` or ``"money"`` when the words speak of either, else ""."""
    if _FAMILY.search(text):
        return "family"
    return "money" if _MONEY.search(text) else ""


def secret_in(text: str) -> bool:
    """True when the text holds something that must not be kept."""
    bare = _ISO.sub(" ", text)
    return bool(secret_redact.find(text) or KEY_PREFIX.search(text)
                or _DIGITS.search(bare) or _SPOKEN.search(text)
                or _PASSWORD.search(text))


def _cut(text: str, n: int) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[: n - 3].rsplit(" ", 1)[0] + "..."


def _cited(raw, mine: dict[int, Entry]) -> list[Entry] | None:
    """The lines ``raw`` cites, or None when one of them is not a line of
    his that the model was shown."""
    if not isinstance(raw, list) or not raw:
        return None
    out = []
    for n in raw:
        try:
            line = mine.get(int(str(n).strip(" []")))
        except (TypeError, ValueError):
            return None
        if line is None:
            return None
        if line not in out:
            out.append(line)
    return sorted(out, key=lambda e: e.ms)


def line_key(e: Entry) -> list:
    """A line's key: its conversation and time, no words."""
    return [e.conv, iso(e.ms)]


def check_item(raw: dict, mine: dict[int, Entry], stats: Counter) -> dict | None:
    """One new item of the model's reply, checked, or None."""
    if not isinstance(raw, dict):
        stats["rejected_shape"] += 1
        return None
    label = str(raw.get("sensitivity") or "").strip().lower()
    if label != "none":
        stats["dropped_" + (label if label in ("family", "money", "never")
                            else "unlabelled")] += 1
        return None
    kind = str(raw.get("kind") or "").strip().lower().replace(" ", "_")
    if kind not in KINDS:
        stats["rejected_kind"] += 1
        return None
    lines = _cited(raw.get("lines"), mine)
    if lines is None:
        stats["rejected_lines"] += 1
        return None
    gist = _cut(raw.get("gist"), GIST_MAX)
    topic = _cut(raw.get("topic"), TOPIC_MAX) or "Other"
    if not gist:
        stats["rejected_shape"] += 1
        return None
    quote = " / ".join(" ".join(e.text.split()) for e in lines)
    held = str(raw.get("held_by") or "").strip()
    held = "" if held.lower() in ("null", "none") else _cut(held, 200)
    private = private_in("\n".join((quote, gist, topic)))
    if private:
        stats["dropped_" + private] += 1
        return None
    if secret_in("\n".join((quote, gist, topic, held))):
        stats["rejected_secret"] += 1
        return None
    state = "active" if kind == "fact" else ("held" if held else "open")
    return {"kind": kind, "state": state, "topic": topic, "gist": gist,
            "quote": quote, "at": iso(lines[0].ms), "held_by": held,
            "source": lines[0].kind, "lines": [line_key(e) for e in lines],
            "quotes": [{"at": iso(e.ms), "source": e.kind,
                        "text": " ".join(e.text.split())} for e in lines]}


def merge(found: list[dict], reply: dict, window: list[Entry], stats: Counter) -> None:
    """Add one window's checked items and settles to ``found``, in place.
    Ids are ``i<n>`` here; the list numbers them when it is written."""
    mine = {e.id: e for e in window if e.id is not None}
    before = {x["id"]: x for x in found}
    cited = {(x["kind"], tuple(k)) for x in found for k in x["lines"]}
    for raw in reply.get("items") or []:
        item = check_item(raw, mine, stats)
        if item is None:
            continue
        if all((item["kind"], tuple(k)) in cited for k in item["lines"]):
            stats["duplicate"] += 1
            continue
        same = before.get(str(raw.get("same_as") or ""))
        if same is not None and same["kind"] == item["kind"]:
            for k, q in zip(item["lines"], item["quotes"]):
                if k not in same["lines"]:
                    same["lines"].append(k)
                    same["quotes"].append(q)
                    same["quote"] += " / " + q["text"]
            if item["held_by"] and same["state"] == "open":
                same["state"], same["held_by"] = "held", item["held_by"]
            stats["merged"] += 1
            continue
        item["id"] = f"i{len(found) + 1}"
        found.append(item)
    by_id = {x["id"]: x for x in found}
    for raw in reply.get("settles") or []:
        _settle(raw, by_id, mine, stats)


def _settle(raw, by_id: dict, mine: dict[int, Entry], stats: Counter) -> None:
    if not isinstance(raw, dict):
        return
    item = by_id.get(str(raw.get("item") or ""))
    state = str(raw.get("state") or "").strip().lower()
    if item is None or state not in SETTLES:
        stats["rejected_settle"] += 1
        return
    lines = _cited(raw.get("lines"), mine)
    if state in ("done", "replaced"):
        if lines is None or (state == "replaced") != (item["kind"] == "fact"):
            stats["rejected_settle"] += 1
            return
    elif item["kind"] != "loose_end" or item["state"] != "open":
        stats["rejected_settle"] += 1
        return
    item["state"] = state
    stats["settled_" + state] += 1
