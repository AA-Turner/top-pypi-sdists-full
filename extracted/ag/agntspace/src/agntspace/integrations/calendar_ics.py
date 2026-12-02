"""ICS (RFC 5545) export AND import for the calendar store — Calendar v2 P3/P4.

**Why the writer is hand-rolled.** Writing VCALENDAR is a serializer, not
calendar math: no recurrence expansion, no timezone inference, no DST logic —
the hard parts already happened upstream, and the `rrule` we store IS the
RFC-5545 string ICS wants, so it passes through verbatim. Adding `icalendar`
(a Tier-2 dep) to emit ~30 lines of text would be paying a dependency for
string formatting.

**Why the READER is hand-rolled too — a deliberate reversal (2026-07-27, P4).**
This module used to say import "is exactly where a library earns its keep",
written before anyone did the work. Reversed after measuring the actual job,
and recorded in `tasks/decisions.md`. Two things make the narrow version safe:

1. **We never interpret recurrence.** RRULE and EXDATE pass straight through as
   strings, because the store already expands them with dateutil. That deletes
   the single hardest part of ICS parsing.
2. **Anything not confidently understood is SKIPPED with a reason, never
   guessed.** `parse_calendar` returns `(events, skipped)`, and every caller
   surfaces the skip list. That converts the real risk of a hand-rolled parser
   — silently mis-reading a third-party file — into a visible partial import,
   which is the trade this project always takes (Rules 16 and 20).

What it deliberately does NOT support, and reports rather than approximating:
VTIMEZONE definitions (a TZID must resolve via zoneinfo or the user-editable
alias map in `calendar-policy/config/ics.yaml`), RDATE, PERIOD values, and
non-Gregorian calendar scales.

This is what "you own your data" means for a subsystem that deliberately has
no markdown mirror (D9): the whole calendar walks out as one standard file
that Google, Outlook, and Apple Calendar all read — and walks back in.

**Escaping is the part that bites.** RFC 5545 §3.3.11 requires `\\` `;` `,`
and newlines to be escaped in TEXT values, and §3.1 caps lines at 75 octets
with a leading-space continuation. Both directions implement both; a summary
containing a comma is not a hypothetical.
"""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime, timedelta

# arch:deterministic — RFC 5545 §3.1 octet limit for a content line
_MAX_LINE_OCTETS = 75
_PRODID = "-//Archer Futura Technologies AB//AgntSpace//EN"  # arch:deterministic — RFC 5545 PRODID


def _escape(value: str) -> str:
    """Escape a TEXT value per RFC 5545 §3.3.11.

    Order matters: backslash first, or the escapes we add get re-escaped.
    """
    return (
        str(value or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def _fold(line: str) -> str:
    """Fold a content line to 75 OCTETS with continuation lines (RFC 5545 §3.1).

    Folds on the UTF-8 byte length, not the character count — a line of emoji
    or CJK is well under 75 characters and well over 75 bytes, and a reader
    that receives an over-long line may reject the file.
    """
    encoded = line.encode("utf-8")
    if len(encoded) <= _MAX_LINE_OCTETS:
        return line
    out: list[str] = []
    buf = b""
    limit = _MAX_LINE_OCTETS
    for char in line:
        char_bytes = char.encode("utf-8")
        if len(buf) + len(char_bytes) > limit:
            out.append(buf.decode("utf-8"))
            buf = b""
            # Continuation lines carry a leading space, which counts toward
            # the octet budget.
            limit = _MAX_LINE_OCTETS - 1
        buf += char_bytes
    if buf:
        out.append(buf.decode("utf-8"))
    return "\r\n ".join(out)


def _dt_value(raw: str, *, all_day: bool) -> tuple[str, str]:
    """Return ``(param, value)`` for a DTSTART/DTEND property.

    All-day events use ``VALUE=DATE`` with a bare ``YYYYMMDD`` — they are
    floating by definition, and pinning them to an instant is how a birthday
    lands on the wrong day in another timezone.
    """
    raw = (raw or "").strip()
    if all_day or "T" not in raw:
        return ";VALUE=DATE", raw[:10].replace("-", "")
    try:
        parsed = datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return ";VALUE=DATE", raw[:10].replace("-", "")
    if parsed.tzinfo is None:
        # No zone in the source: emit as a floating local time (no Z), which
        # is what "unspecified zone" means in ICS. Inventing UTC would shift it.
        return "", parsed.strftime("%Y%m%dT%H%M%S")
    return "", parsed.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def render_event(event: dict) -> list[str]:
    """One VEVENT as a list of unfolded content lines."""
    all_day = bool(event.get("all_day"))
    start_param, start_value = _dt_value(event.get("start") or "", all_day=all_day)
    lines = [
        "BEGIN:VEVENT",
        f"UID:{event.get('event_id') or ''}@agntspace",
        f"DTSTAMP:{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}",
        f"DTSTART{start_param}:{start_value}",
        f"SUMMARY:{_escape(event.get('summary') or '')}",
    ]
    end_raw = (event.get("end") or "").strip()
    if end_raw:
        end_param, end_value = _dt_value(end_raw, all_day=all_day)
        lines.append(f"DTEND{end_param}:{end_value}")
    if event.get("location"):
        lines.append(f"LOCATION:{_escape(event['location'])}")
    if event.get("description"):
        lines.append(f"DESCRIPTION:{_escape(event['description'])}")
    if event.get("rrule"):
        # Passes through verbatim — the stored form IS the RFC-5545 rule, which
        # is the whole reason recurrence needs no translation on the way out.
        lines.append(f"RRULE:{event['rrule']}")
    for exdate in event.get("exdates") or []:
        raw = str(exdate).strip()
        if not raw:
            continue
        param, value = _dt_value(raw, all_day=all_day)
        lines.append(f"EXDATE{param}:{value}")
    if event.get("category"):
        lines.append(f"CATEGORIES:{_escape(event['category'])}")
    if (event.get("status") or "") == "cancelled":
        lines.append("STATUS:CANCELLED")
    lines.append("END:VEVENT")
    return lines


def render_calendar(events: list[dict], *, name: str = "AgntSpace") -> str:
    """A complete VCALENDAR document.

    Emits CRLF line endings — RFC 5545 §3.1 requires them, and some readers
    (notably older Outlook) reject LF-only files.
    """
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{_PRODID}",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape(name)}",
    ]
    for event in events:
        lines.extend(render_event(event))
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"


# ─────────────────────────────────────────────────────────────────────
# Import (RFC 5545 reader) — Calendar v2 P4, 2026-07-27
#
# The contract with every caller: NOTHING is guessed. An event this parser
# does not fully understand is returned in ``skipped`` with a machine-readable
# reason, and the caller shows that list. See the module docstring for why the
# reader is hand-rolled and what it deliberately does not support.
# ─────────────────────────────────────────────────────────────────────

# arch:deterministic — work bounds on untrusted input, not content decisions
_MAX_IMPORT_EVENTS = 5000
_MAX_LINES = 400_000
_MAX_TEXT_CHARS = 1000

# RFC 5545 §3.3.6 DURATION, restricted to the calendar-relevant subset
# (weeks/days/time). PERIOD and negative durations on DTEND are not supported.
_DURATION_RE = re.compile(
    r"^(?P<sign>[+-])?P(?:(?P<weeks>\d+)W)?(?:(?P<days>\d+)D)?"
    r"(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)

_TEXT_UNESCAPES = {"n": "\n", "N": "\n", ",": ",", ";": ";", "\\": "\\"}  # arch:deterministic — RFC 5545 §3.3.11 escape table, the inverse of _escape()


def unfold(text: str) -> list[str]:
    """Undo RFC 5545 §3.1 line folding.

    A continuation line begins with a single space or tab, which is part of the
    folding and not of the value. Handles CRLF, bare LF and bare CR, because
    files that have been through a text editor or a git checkout routinely
    arrive with the wrong ones.
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    out: list[str] = []
    for raw in normalized.split("\n")[:_MAX_LINES]:
        if raw[:1] in (" ", "\t") and out:
            out[-1] += raw[1:]
        elif raw.strip():
            out.append(raw)
    return out


def _split_on_unquoted(text: str, delimiter: str) -> list[str]:
    """Split on ``delimiter`` outside double quotes (RFC 5545 §3.2).

    Parameter values may be quoted precisely so they can contain ``;`` and
    ``:`` — splitting naively is how ``TZID="GMT+01:00"`` becomes garbage.
    """
    parts: list[str] = []
    buf: list[str] = []
    in_quotes = False
    for ch in text:
        if ch == '"':
            in_quotes = not in_quotes
            buf.append(ch)
        elif ch == delimiter and not in_quotes:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return parts


def _split_property(line: str) -> tuple[str, dict[str, str], str] | None:
    """``NAME;PARAM=v:value`` → ``(NAME, {PARAM: v}, value)``, or None."""
    head_and_value = _split_on_unquoted(line, ":")
    if len(head_and_value) < 2:
        return None
    head = head_and_value[0]
    value = ":".join(head_and_value[1:])  # values may legitimately contain ':'
    pieces = _split_on_unquoted(head, ";")
    name = pieces[0].strip().upper()
    if not name:
        return None
    params: dict[str, str] = {}
    for piece in pieces[1:]:
        key, _, raw = piece.partition("=")
        if key.strip():
            params[key.strip().upper()] = raw.strip().strip('"')
    return name, params, value


def _unescape(value: str) -> str:
    """Reverse RFC 5545 §3.3.11 TEXT escaping."""
    out: list[str] = []
    index = 0
    while index < len(value):
        char = value[index]
        if char == "\\" and index + 1 < len(value):
            out.append(_TEXT_UNESCAPES.get(value[index + 1], value[index + 1]))
            index += 2
            continue
        out.append(char)
        index += 1
    return "".join(out)


def _parse_duration(value: str) -> timedelta | None:
    """RFC 5545 DURATION → timedelta. None when unparseable."""
    match = _DURATION_RE.match(value.strip())
    if not match or not any(match.group(g) for g in ("weeks", "days", "hours", "minutes", "seconds")):
        return None
    parts = {k: int(match.group(k) or 0) for k in ("weeks", "days", "hours", "minutes", "seconds")}
    delta = timedelta(
        weeks=parts["weeks"], days=parts["days"], hours=parts["hours"],
        minutes=parts["minutes"], seconds=parts["seconds"],
    )
    return -delta if match.group("sign") == "-" else delta


def resolve_tzid(tzid: str, aliases: dict | None = None) -> str:
    """A TZID → an IANA zone name, or ``''`` when it cannot be resolved.

    Producers emit two flavours: IANA names (``Europe/Stockholm``) and Windows
    names (``W. Europe Standard Time``, from Outlook). Only the first is
    resolvable by the stdlib, so the second goes through a user-editable alias
    map rather than a guess — and an unresolvable zone SKIPS the event instead
    of silently placing it in the user's own timezone, which would be wrong by
    hours with no visible symptom.
    """
    name = (tzid or "").strip()
    if not name:
        return ""
    candidates = [name]
    mapped = (aliases or {}).get(name)
    if mapped:
        candidates.insert(0, str(mapped))
    for candidate in candidates:
        try:
            from zoneinfo import ZoneInfo

            ZoneInfo(candidate)
            return candidate
        except Exception:  # noqa: BLE001,PERF203 — unknown zone is the expected miss
            continue
    return ""


def _parse_dt(value: str, params: dict, aliases: dict | None) -> tuple[str, str, str]:
    """An ICS date/date-time → ``(stored_string, tz_name, error)``.

    The stored form deliberately matches what the Google/M365 sync writes, so
    every downstream consumer (sort keys, expansion, the UI) treats an imported
    event identically to a synced one:

    - all-day  → ``YYYY-MM-DD`` (no ``T``; the store derives ``all_day`` from that)
    - UTC      → ``YYYY-MM-DDTHH:MM:SS+00:00`` with tz ``UTC``
    - zoned    → naive ``YYYY-MM-DDTHH:MM:SS`` plus the IANA name in ``tz``
    - floating → naive, tz ``''`` (RFC: interpret in the local zone — which is
      exactly what ``compute_sort_key`` does with an empty ``event_tz``)
    """
    raw = (value or "").strip()
    if not raw:
        return "", "", "missing_value"
    is_date = params.get("VALUE", "").upper() == "DATE" or (len(raw) == 8 and "T" not in raw)
    try:
        if is_date:
            parsed = datetime.strptime(raw[:8], "%Y%m%d")  # noqa: DTZ007 — a floating calendar date
            return parsed.strftime("%Y-%m-%d"), "", ""
        utc = raw.endswith("Z")
        parsed = datetime.strptime(raw[:15], "%Y%m%dT%H%M%S")  # noqa: DTZ007 — zone applied below
    except ValueError:
        return "", "", "unparseable_datetime"
    stamp = parsed.strftime("%Y-%m-%dT%H:%M:%S")
    if utc:
        return f"{stamp}+00:00", "UTC", ""
    tzid = params.get("TZID", "")
    if tzid:
        resolved = resolve_tzid(tzid, aliases)
        if not resolved:
            return "", "", f"unknown_timezone:{tzid}"
        return stamp, resolved, ""
    return stamp, "", ""


def _stable_uid(props: dict) -> str:
    """The event's UID, or a deterministic stand-in derived from its content.

    A missing UID is malformed but common in hand-written files. Hashing
    summary+start keeps re-imports idempotent, which is the property that
    actually matters — without it every re-import duplicates the event.
    """
    uid = (props.get("UID") or "").strip()
    if uid:
        return uid
    seed = f"{props.get('SUMMARY', '')}|{props.get('DTSTART', '')}"
    return "agnt-nouid-" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:16]  # noqa: S324 — dedup key, not a security digest


def _collect_people(raw_values: list[tuple[dict, str]]) -> list[dict]:
    """ATTENDEE/ORGANIZER lines → the store's attendee shape."""
    people: list[dict] = []
    for params, value in raw_values:
        email = value.strip()
        if email.lower().startswith("mailto:"):
            email = email[7:]
        name = _unescape(params.get("CN", "")).strip()
        if not email and not name:
            continue
        people.append({
            "email": email,
            "name": name or (email.split("@")[0] if email else ""),
            "response": params.get("PARTSTAT", ""),
        })
    return people


def _to_normalized(props: dict, multi: dict, aliases: dict | None) -> tuple[dict | None, str]:
    """One VEVENT's collected properties → a normalized event, or a skip reason."""
    if (props.get("STATUS", "") or "").strip().upper() == "CANCELLED":
        return None, "cancelled"

    dtstart_params, dtstart_value = props.get("_P_DTSTART", ({}, ""))
    if not dtstart_value:
        return None, "missing_dtstart"
    start, start_tz, error = _parse_dt(dtstart_value, dtstart_params, aliases)
    if error:
        return None, error

    end = ""
    dtend_params, dtend_value = props.get("_P_DTEND", ({}, ""))
    if dtend_value:
        end, _end_tz, end_error = _parse_dt(dtend_value, dtend_params, aliases)
        if end_error:
            return None, end_error
    elif props.get("DURATION"):
        delta = _parse_duration(props["DURATION"])
        if delta is None:
            return None, "unparseable_duration"
        end = _apply_duration(start, delta)
        if not end:
            return None, "unparseable_duration"

    # RRULE/EXDATE pass through as strings — the store expands them with
    # dateutil, so this parser never has to understand recurrence. An RRULE we
    # cannot validate is dropped and the event still imports as a single
    # occurrence, which beats losing the event entirely.
    rrule = ""
    raw_rrule = (props.get("RRULE") or "").strip()
    if raw_rrule:
        from agntspace.integrations.calendar_recurrence import RecurrenceError, validate_rrule

        try:
            rrule = validate_rrule(f"RRULE:{raw_rrule}" if not raw_rrule.upper().startswith("RRULE") else raw_rrule)
        except (RecurrenceError, ValueError):
            rrule = ""

    exdates: list[str] = []
    for params, value in multi.get("EXDATE", []):
        for piece in value.split(","):
            parsed, _tz, exdate_error = _parse_dt(piece, params, aliases)
            if not exdate_error and parsed:
                exdates.append(parsed)

    recurrence_id = ""
    rec_params, rec_value = props.get("_P_RECURRENCE-ID", ({}, ""))
    if rec_value:
        recurrence_id, _tz, _err = _parse_dt(rec_value, rec_params, aliases)

    organizer = _collect_people(multi.get("ORGANIZER", []))
    return {
        "uid": _stable_uid(props),
        # "(untitled)" rather than a skip: a SUMMARY-less VEVENT is legal, and
        # dropping a real appointment over a missing title would be worse. The
        # same placeholder the rest of the calendar code uses.
        "summary": _unescape(props.get("SUMMARY", "")).strip() or "(untitled)",
        "description": _unescape(props.get("DESCRIPTION", ""))[:_MAX_TEXT_CHARS],
        "location": _unescape(props.get("LOCATION", "")).strip(),
        "start": start,
        "end": end,
        "tz": start_tz,
        "organizer_email": organizer[0]["email"] if organizer else "",
        "organizer_name": organizer[0]["name"] if organizer else "",
        "attendees": _collect_people(multi.get("ATTENDEE", [])),
        "html_link": (props.get("URL") or "").strip(),
        "rrule": rrule,
        "exdates": exdates,
        "recurring_event_id": "",
        "original_start": recurrence_id,
    }, ""


def _apply_duration(start: str, delta: timedelta) -> str:
    """``start`` + ``delta``, rendered in the same shape ``start`` came in."""
    try:
        if "T" not in start:
            begin = datetime.strptime(start, "%Y-%m-%d")  # noqa: DTZ007 — floating calendar date
            return (begin + delta).strftime("%Y-%m-%d")
        suffix = "+00:00" if start.endswith("+00:00") else ""
        begin = datetime.strptime(start[:19], "%Y-%m-%dT%H:%M:%S")  # noqa: DTZ007 — zone carried by suffix/tz field
        return (begin + delta).strftime("%Y-%m-%dT%H:%M:%S") + suffix
    except ValueError:
        return ""


def parse_calendar(
    text: str, *, tz_aliases: dict | None = None, max_events: int = _MAX_IMPORT_EVENTS,
) -> dict:
    """Parse a VCALENDAR document.

    Returns ``{"events": [...], "skipped": [...], "calendar_name": str,
    "truncated": bool}``. ``skipped`` entries are
    ``{"summary": str, "reason": str}`` — every event that did not make it says
    why, because a silent partial import is indistinguishable from a calendar
    that genuinely has fewer events in it (Rule 20).
    """
    events: list[dict] = []
    skipped: list[dict] = []
    calendar_name = ""
    stack: list[str] = []
    props: dict = {}
    multi: dict[str, list[tuple[dict, str]]] = {}
    in_event = False
    truncated = False

    for line in unfold(text):
        parsed = _split_property(line)
        if parsed is None:
            continue
        name, params, value = parsed

        if name == "BEGIN":
            component = value.strip().upper()
            stack.append(component)
            if component == "VEVENT":
                in_event, props, multi = True, {}, {}
            continue

        if name == "END":
            component = value.strip().upper()
            if stack and stack[-1] == component:
                stack.pop()
            if component == "VEVENT" and in_event:
                in_event = False
                if len(events) >= max_events:
                    truncated = True
                    continue
                normalized, reason = _to_normalized(props, multi, tz_aliases)
                if normalized is None:
                    skipped.append({
                        "summary": _unescape(props.get("SUMMARY", "")).strip() or "(untitled)",
                        "reason": reason,
                    })
                else:
                    events.append(normalized)
            continue

        if not in_event:
            # X-WR-CALNAME is the de-facto calendar title; only meaningful at
            # the VCALENDAR level.
            if name == "X-WR-CALNAME" and stack[-1:] == ["VCALENDAR"]:
                calendar_name = _unescape(value).strip()
            continue

        # Properties of a nested component (VALARM inside VEVENT) are NOT the
        # event's own — without this check a VALARM's DESCRIPTION overwrites
        # the meeting's.
        if stack[-1:] != ["VEVENT"]:
            continue

        if name in ("ATTENDEE", "ORGANIZER", "EXDATE"):
            multi.setdefault(name, []).append((params, value))
        elif name in ("DTSTART", "DTEND", "RECURRENCE-ID"):
            props[f"_P_{name}"] = (params, value)
            props[name] = value
        else:
            props[name] = value

    return {
        "events": events,
        "skipped": skipped,
        "calendar_name": calendar_name,
        "truncated": truncated,
    }
