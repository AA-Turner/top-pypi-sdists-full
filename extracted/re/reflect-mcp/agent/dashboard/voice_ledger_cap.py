# @scry.entry
# id: code.voice-ledger-cap~db6e5762
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:list-reflect-asks", "list_reflect_asks", "scope:dashboard", "dashboard", "size-cap", "413"]
# summary: >
#   The size cap of the Overseer's list_reflect_asks answer: at most 20,000
#   characters of JSON however many asks the call has. A list holds compact
#   entries (running asks first, then unread, then newest), each result cut
#   to 200 characters, with total, shown and next_offset when asks are left
#   out; ask_id gives one ask's whole result in parts of 12,000 characters
#   (result_offset pages on). The summary says what was cut. A cut result is
#   not counted as given. Also: 413, response exceeds maximum allowed size,
#   ledger too large, cap_ledger, LEDGER_MAX_CHARS, resultTruncated,
#   next_offset, ask_id, result_offset, voice provider tool response limit,
#   ElevenLabs webhook, Gemini Live client tool.
# rationale: >
#   A call with dozens of asks made the unbounded ledger answer megabytes
#   long and the voice provider refused it with 413 (bug 2026-12-21), so the
#   Overseer could not read any ask. The cap keeps every answer small and
#   keeps every ask reachable by id.
# applies: >
#   changing list_reflect_asks, changing what the Overseer is told about
#   asks, debugging a tool-response size error, adding a field to the ask
#   ledger entry
# seeded_questions:
#   - "Why did list_reflect_asks fail with 413?"
#   - "How big can the list_reflect_asks answer be?"
#   - "How does the Overseer read one ask's whole result?"
#   - "list_reflect_asks ask_id offset result_offset"
#   - "voice ledger size cap"
# @scry.entry.end
"""The size cap of the list_reflect_asks answer.

list_reflect_asks used to answer every ask of the call, each with its
whole result, and the same text again in ``summary``. A long call made
that answer megabytes long and the voice provider refused it with 413,
"response exceeds maximum allowed size" (bug, 2026-12-21).

Now the answer is at most LEDGER_MAX_CHARS characters of JSON, however
many asks the call has:

- A list answer holds compact entries: running asks first, then asks
  whose result is unread, then the newest, as many as fit. Each result
  is cut to LIST_RESULT_MAX characters (``resultTruncated`` says so).
  The ones left out are counted, and ``next_offset`` pages on to them.
- ``ask_id`` answers one ask or addendum: the whole of its result, in
  parts of DETAIL_RESULT_MAX characters (``result_offset`` pages on).

The summary always says what was cut and how to get the rest, so the
Overseer is told. A result that was cut is not counted as given
(voice_server_tools.told_ids), so it stays unread until it is read in
full.

The same shaping is in static/voice/voice-ledger-cap.js, for a call
whose tools run in the page (Gemini Live). Change both together.
"""
from __future__ import annotations

import json
from typing import Optional

LEDGER_MAX_CHARS = 20000
LIST_RESULT_MAX = 200
LIST_REQUEST_MAX = 120
LIST_ADDENDA_MAX = 5
DETAIL_RESULT_MAX = 12000
DETAIL_ADDENDA_MAX = 20
_NOTE_RESERVE = 700


def _size(text: str) -> int:
    """Bytes of ``text`` on the wire (UTF-8)."""
    return len(text.encode("utf-8"))


def _json_size(value) -> int:
    """Bytes of ``value`` as the route sends it: compact JSON."""
    return _size(json.dumps(value, separators=(",", ":"),
                            ensure_ascii=False))


def _clip(text, limit: int) -> tuple[str, bool]:
    t = str(text or "")
    if len(t) <= limit:
        return t, False
    return t[:limit - 3] + "...", True


def _int(value, default: int = 0) -> int:
    try:
        return max(0, int(float(value)))
    except (TypeError, ValueError):
        return default


def _compact(e: dict) -> dict:
    """An entry with its request and result cut for a list."""
    out = dict(e)
    out.pop("addenda", None)
    out["request"], req_cut = _clip(e.get("request"), LIST_REQUEST_MAX)
    if req_cut:
        out["requestChars"] = len(str(e.get("request") or ""))
    if e.get("title"):
        out["title"], _ = _clip(e["title"], 120)
    res = e.get("result")
    if isinstance(res, str) and res:
        out["result"], cut = _clip(res, LIST_RESULT_MAX)
        if cut:
            out["resultTruncated"] = True
            out["resultChars"] = len(res)
    return out


def _compact_ask(a: dict, addenda_max: int) -> dict:
    out = _compact(a)
    added = list(a.get("addenda") or [])
    if added:
        keep = added[-addenda_max:]
        out["addenda"] = [_compact(x) for x in keep]
        if len(added) > len(keep):
            out["addendaOmitted"] = len(added) - len(keep)
    return out


def _priority(a: dict) -> tuple:
    """Sort key: running, then unread, then the rest; newest first."""
    from agent.dashboard import voice_server_tools as st  # noqa: PLC0415
    if a.get("status") == "pending":
        group = 0
    elif a.get("readState") == "unread":
        group = 1
    else:
        group = 2
    return (group, -st._ts(a.get("startedAt")), str(a.get("id") or ""))


def _any_cut(entries: list[dict]) -> bool:
    for e in entries:
        for x in [e] + list(e.get("addenda") or []):
            if x.get("resultTruncated") or x.get("requestChars"):
                return True
    return False


def _find(asks: list[dict], ask_id: str) -> Optional[dict]:
    for a in asks:
        if str(a.get("id")) == ask_id:
            return a
        for ad in a.get("addenda") or []:
            if str(ad.get("id")) == ask_id:
                return ad
    return None


def _detail(asks: list[dict], ask_id: str, result_offset: int,
            now: Optional[float]) -> dict:
    from agent.dashboard import voice_server_tools as st  # noqa: PLC0415
    target = _find(asks, ask_id)
    if target is None:
        return {"asks": [], "total": len(asks), "shown": 0,
                "summary": (f"No ask with id {ask_id} in this call's list. "
                            "Call list_reflect_asks without ask_id to see "
                            "the asks.")}
    entry = _compact_ask(target, DETAIL_ADDENDA_MAX)
    entry["request"] = str(target.get("request") or "")
    entry.pop("requestChars", None)
    res = target.get("result")
    entry.pop("resultTruncated", None)
    entry.pop("resultChars", None)
    where = ""
    if isinstance(res, str) and res:
        part = res[result_offset:result_offset + DETAIL_RESULT_MAX]
        entry["result"] = part
        end = result_offset + len(part)
        if result_offset:
            entry["resultOffset"] = result_offset
        if end < len(res):
            entry["resultTruncated"] = True
            entry["resultChars"] = len(res)
            entry["nextResultOffset"] = end
            where = (f" Characters {result_offset} to {end} of {len(res)} "
                     f"are in the result. For the rest call "
                     f"list_reflect_asks with ask_id={ask_id} and "
                     f"result_offset={end}.")
        else:
            where = " The whole of the result is in the answer."
    line = (f'[{target["id"]}] {st._read_words(target)}'
            f'"{st._cut(str(target.get("request") or ""))}"')
    summary = f"{line} -> {target.get('status')}.{where}"
    if _json_size(entry) > LEDGER_MAX_CHARS:
        entry["request"], _ = _clip(entry["request"], 2000)
    return {"asks": [entry], "total": len(asks), "shown": 1,
            "summary": summary}


def cap_ledger(asks: list[dict], params: Optional[dict] = None, *,
               max_chars: int = LEDGER_MAX_CHARS,
               now: Optional[float] = None) -> dict:
    """The answer of list_reflect_asks for a ledger's ``asks``:
    {asks, summary}, and total, shown and next_offset when the list is
    cut, at most ``max_chars``
    characters of JSON. ``params`` is what the Overseer passed: ask_id,
    offset, result_offset."""
    from agent.dashboard import voice_server_tools as st  # noqa: PLC0415
    p = params if isinstance(params, dict) else {}
    ask_id = st.clean_ask_id(p.get("ask_id"))
    if ask_id:
        return _detail(asks, ask_id, _int(p.get("result_offset")), now)
    offset = _int(p.get("offset"))
    order = sorted(asks, key=_priority)[offset:]
    chosen: list[dict] = []
    used = _NOTE_RESERVE
    for a in order:
        c = _compact_ask(a, LIST_ADDENDA_MAX)
        cost = _json_size(c) + _size(st.ledger_summary([c], now)) + 4
        if chosen and used + cost > max_chars:
            break
        chosen.append(c)
        used += cost
    chosen.sort(key=lambda a: (st._ts(a.get("startedAt")),
                               str(a.get("id") or "")))
    total = len(asks)
    out = {"asks": chosen}
    lines = [st.ledger_summary(chosen, now)]
    notes = []
    nxt = offset + len(chosen)
    if len(chosen) < total:
        out["total"] = total
        out["shown"] = len(chosen)
        notes.append(
            f"Showing {len(chosen)} of {total} asks: running ones first, "
            "then unread ones, then the newest.")
        if nxt < total:
            out["next_offset"] = nxt
            notes.append(
                f"{total - nxt} more are not shown: call list_reflect_asks "
                f"with offset={nxt} for the next ones.")
    if _any_cut(chosen):
        notes.append(
            "A result or request that ends in ... is cut: call "
            "list_reflect_asks with ask_id for the whole of it.")
    if notes:
        lines.append(" ".join(notes))
    out["summary"] = "\n".join(lines)
    return out
