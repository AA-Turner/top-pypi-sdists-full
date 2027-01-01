"""Bounded, stateless delivery of one requested MCP result.

The source owns collection ordering. This module owns delivery of a source page:
request -> authenticated read -> useful page, its whole rows, or exact fragment -> final text cap.
Cursors carry positions, fingerprints and the request's own arguments, never
source contents or credentials.
"""

from __future__ import annotations

import base64
import hashlib
import json
import zlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from ...foundation.token_budget.token_budget import Budget, count_tokens, serialize
from ...shared.reads.search_contract import EntityType, EnvelopeState, MissingMarker
from .context import delivery_context
from .notes_excerpt import LEAST_NOTE_CHARS, Size, fit_notes, get_notes, get_room, make_longer_notes

PREFIX = "prb2_"
_MAX_CURSOR = 4096
_MAX_STATE = 8192


class ContinuationError(ValueError):
    """A bounded, actionable error safe to expose to the caller."""


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


#: What a cursor is NOT bound to: the cursor itself, and the delivery budget,
#: which may change mid-walk.
_UNBOUND = frozenset({"cursor", "token_budget"})

_INVALID = "Invalid continuation; restart the read."
_MISMATCH = (
    "Invalid continuation or changed request/scope: send the same arguments as the "
    "call that returned this cursor, or repeat that read without cursor."
)
#: A cursor that does not decode was not copied exactly: 23 of 24 refused cursors
#: in a week of daemon traces (2026-10-17) were a model's mis-copy -- a character
#: changed or added in ~370 -- and `_MISMATCH` sent it looking at its arguments,
#: which were right, so it sent the same broken cursor again until the run failed.
_DAMAGED = (
    "Invalid continuation: this cursor was not copied exactly. Repeat that read "
    "without cursor, or copy `next_cursor` character for character."
)


def binding(tool: str, arguments: dict, scope: str) -> str:
    args = {k: v for k, v in arguments.items() if k not in _UNBOUND}
    return _digest(serialize([tool, args, scope]))[:32]


#: The most canonical-JSON bytes of arguments a cursor carries. A cursor rides
#: every page and is counted against `token_budget` like the content: 54 bytes
#: (a transcript view and its grep) cost ~47 o200k tokens, 425 bytes (a ten-run
#: series) ~260, and a fifty-run series ~1,050 -- half a default page, on every
#: page. At this cap the worst case is ~150. Past it the cursor is hash-only, as
#: every cursor was before.
_MAX_CARRIED = 160


@dataclass(frozen=True)
class Request:
    """What a cursor is bound to (`id`, the `binding` hash) and the arguments it
    CARRIES, so a continuation may leave them out.

    A cursor used to carry the hash alone, so a continuation that dropped one
    argument -- `view_options={"grep": ...}` on page two of a transcript read --
    was refused as a changed request, and the refusal told the reader to start
    the read over. It did, and spent the steps again.

    Only OPTIONAL arguments that differ from the tool's declared default are
    carried. An omitted one is the default, so carrying it says nothing; a
    required one (`refs`, `query`) is in every call, so carrying it -- a
    session ref is ~55 more tokens -- could never fill anything in.
    """

    id: str
    arguments: dict


def bind(tool: str, arguments: dict, scope: str, defaults: Mapping[str, Any]) -> str | Request:
    """The request a read's cursors are bound to: a `Request` that carries its
    optional non-default arguments, or the bare hash when they pass
    `_MAX_CARRIED`."""
    request_id = binding(tool, arguments, scope)
    carried = {
        k: v
        for k, v in arguments.items()
        if k in defaults and k not in _UNBOUND and not _same(v, defaults[k])
    }
    try:
        size = len(serialize(carried).encode())
    except ValueError:
        return request_id
    return Request(request_id, carried) if size <= _MAX_CARRIED else request_id


def _same(a: Any, b: Any) -> bool:
    # Canonical JSON: an enum and its string, or a tuple and a list, are one value.
    try:
        return serialize(a) == serialize(b)
    except ValueError:
        return a == b


def _is_default(key: str, value: Any, defaults: Mapping[str, Any]) -> bool:
    return key in defaults and _same(value, defaults[key])


def _pack(value: dict) -> str | None:
    packed = serialize(value).encode()
    if len(packed) > _MAX_STATE:
        return None
    cursor = PREFIX + base64.urlsafe_b64encode(zlib.compress(packed)).decode().rstrip("=")
    return cursor if len(cursor) <= _MAX_CURSOR else None


def encode(state: dict, request: str | Request) -> str:
    """A cursor for `state`. A `Request` also carries its arguments unless that
    would pass the size caps; then the cursor is hash-only, as every cursor was
    before, and continues only a call that repeats the arguments."""
    if isinstance(request, Request):
        value = _pack({"a": request.arguments, "b": request.id, "s": state})
        if value is not None:
            return value
        request = request.id
    value = _pack({"b": request, "s": state})
    if value is None:
        raise ContinuationError("Continuation request is too large; narrow the request.")
    return value


def _unpack(cursor: str) -> dict:
    """The cursor's JSON object. ValueError (or KeyError/TypeError/zlib.error)
    on anything malformed; checks nothing about which request it belongs to."""
    raw = cursor[len(PREFIX) :]
    compressed = base64.b64decode(raw + "=" * (-len(raw) % 4), altchars=b"-_", validate=True)
    inflater = zlib.decompressobj()
    unpacked = inflater.decompress(compressed, _MAX_STATE + 1)
    if len(unpacked) > _MAX_STATE or not inflater.eof or inflater.unused_data:
        raise ValueError
    value = json.loads(unpacked)
    if not isinstance(value, dict) or not isinstance(value.get("s"), dict):
        raise ValueError
    if "a" in value and not isinstance(value["a"], dict):
        raise ValueError
    return value


def decode(cursor: str | None, request: str | Request) -> dict:
    if not cursor or not isinstance(cursor, str) or not cursor.startswith(PREFIX):
        return {"native": cursor}
    if len(cursor) > _MAX_CURSOR:
        raise ContinuationError(_INVALID)
    request_id = request.id if isinstance(request, Request) else request
    try:
        value = _unpack(cursor)
    except (ValueError, KeyError, TypeError, zlib.error):
        raise ContinuationError(_DAMAGED) from None
    try:
        if value["b"] != request_id:
            raise ValueError
        state = value["s"]
        for key in ("offset", "length", "index", "row"):
            if key in state and (type(state[key]) is not int or state[key] < 0):
                raise ValueError
        if state.get("native") is not None and not isinstance(state["native"], str):
            raise ValueError
        if state.get("after") is not None and not isinstance(state["after"], str):
            raise ValueError
        if state.get("source_pin") is not None and not isinstance(state["source_pin"], str):
            raise ValueError
        if "source_budget" in state:
            Budget(state["source_budget"])
        return state
    except (ValueError, KeyError, TypeError, zlib.error):
        raise ContinuationError(_MISMATCH) from None


def resume(
    arguments: dict,
    defaults: Mapping[str, Any],
    validate: Callable[[dict], dict] | None = None,
) -> dict:
    """`arguments` with every optional one the caller left out taken from its cursor.

    Left out means absent or equal to the tool's declared default: FastMCP
    fills defaults in before a tool runs, so an omitted `view_options` and an
    explicit null are the same call. A non-default value that differs from
    the cursor's -- or one the cursor's call left at the default -- is
    refused, naming the argument, before anything is read. Required arguments
    are never carried or filled; the binding hash still refuses a changed one.
    `token_budget` is not bound and may change. A cursor that carries no
    arguments (hash-only: made before cursors carried them, or too big to) and
    a non-Probe cursor are returned untouched, for `decode` to judge as before.

    `validate` re-checks the merged arguments with the tool's own schema: a
    carried value is JSON, and the source expects what FastMCP would have
    built from it (an enum, not its string).
    """
    cursor = arguments.get("cursor")
    if not isinstance(cursor, str) or not cursor.startswith(PREFIX) or len(cursor) > _MAX_CURSOR:
        return arguments
    try:
        carried = _unpack(cursor).get("a")
    except (ValueError, KeyError, TypeError, zlib.error):
        return arguments
    if carried is None:
        return arguments
    merged, filled, differs = dict(arguments), False, []
    optional = set(defaults) - _UNBOUND
    for key in sorted((set(carried) | set(arguments)) & optional):
        omitted = key not in arguments or _is_default(key, arguments[key], defaults)
        if omitted:
            if key in carried:
                merged[key], filled = carried[key], True
        elif key not in carried or not _same(arguments[key], carried[key]):
            differs.append(key)
    if differs:
        names = ", ".join(f"`{key}`" for key in differs)
        raise ContinuationError(
            "send the same arguments as the call that returned this cursor, with the "
            f"cursor; {names} {'differs' if len(differs) == 1 else 'differ'} (an argument "
            "you leave out is taken from the cursor)."
        )
    if not filled or validate is None:
        return merged
    try:
        return validate(merged)
    except ValueError:
        raise ContinuationError(_INVALID) from None


def _next(payload: dict) -> str | None:
    value = payload.get("next_cursor")
    return value if isinstance(value, str) and value else None


def omit_defaults(envelope: dict) -> dict:
    """Drop envelope keys that only restate the default answer.

    The reader is a model, and every key it sees is something to weigh. A
    `completeness` of complete-with-nothing-missing, a null `next_cursor` and an
    empty batch `missing` say "this is all of it" in ~30 tokens per envelope --
    per ROW in an `entity` batch -- ahead of the content that was asked for.
    ABSENCE IS THE CONTRACT (the server instructions say so): no `completeness`
    means complete, no `next_cursor` means nothing more to fetch, no `missing`
    means every ref resolved; an empty `evidence` says nothing either. Anything
    else -- partial, no_match, a marker, a cursor -- is kept exactly as built.

    Envelope level only, never inside `data`: a payload's own `completeness`
    (reproduce) or `next_cursor` is content, not bookkeeping.
    """
    out = dict(envelope)
    completeness = out.get("completeness")
    if (
        isinstance(completeness, dict)
        and set(completeness) <= {"state", "missing"}
        and completeness.get("state", EnvelopeState.COMPLETE) == EnvelopeState.COMPLETE
        and not completeness.get("missing")
    ):
        del out["completeness"]
    for key in ("next_cursor", "missing", "evidence"):
        if key in out and not out[key]:
            del out[key]
    return out


def batch_row(ref: str, envelope: dict) -> dict:
    """One `entity` batch row: the ref BESIDE its answer, not wrapped around it.

    A row used to be `{"ref", "data": <that ref's whole envelope>}`, so the
    answer sat at `rows[i].data.data` -- a box inside a box, and a reader had to
    guess which `data` held it. The envelope's keys now sit on the row. This is
    the RAW row, used as-is by a direct multi-ref call, which has no top-level
    cursor; what `_batch` sends is `_batch_row_on_the_wire`.
    """
    return {**envelope, "ref": ref}


def _batch_row_on_the_wire(ref: str, envelope: dict) -> dict:
    """A `_batch` row: `{ref, data}`, plus `completeness` when that row is partial
    and `next_cursor` when that entity has more -- except a row CUT FOR SIZE.

    Only a page's last row can hold a cursor (`_batch` returns right after it),
    and it is always the batch's top-level one. A row keeps that copy when it is
    the row's only sign of more: a view that ended at its fetch window reports
    `complete` plus a cursor, the complete block is omitted, and the top-level
    cursor alone also means "more refs to come". A row marked
    `truncated_by_token_budget` already says the cursor continues THIS row, so
    the copy only costs room: ~200 o200k tokens, which at `token_budget=512`
    left a two-ref notes read no room for a character of the note ("Request
    metadata exceeds this budget"). Verbose rows follow the same rule: the copy
    is delivery's duplicate, not bookkeeping the source built. Only `_batch`
    applies this -- it is the one place a top-level cursor is guaranteed.
    """
    row = batch_row(ref, envelope)
    missing = (row.get("completeness") or {}).get("missing") or []
    if MissingMarker.TRUNCATED_BY_TOKEN_BUDGET in missing:
        row.pop("next_cursor", None)
    return row


def _get_compact_unless_verbose(envelope: dict, args: dict) -> dict:
    """`verbose=True` is the debugging shape: it keeps every key the source built."""
    return envelope if args.get("verbose") else omit_defaults(envelope)


def _advance_state(state: dict, native: str) -> dict:
    advanced = {
        k: v
        for k, v in state.items()
        if k not in {"offset", "length", "row", "hash", "format", "path", "after", "source_budget", "source_pin"}
    }
    advanced["native"] = native
    return advanced


def _read(
    call: Callable[[dict], dict],
    arguments: dict,
    state: dict,
    request: str | Request,
    *,
    reserve: int = 0,
    is_batch: bool = False,
) -> dict:
    # `request` rides along so a source that sizes its page around a stand-in
    # cursor encodes that stand-in exactly as delivery will encode the real one;
    # `reserve`, so one that fits exactly leaves room for a batch's wrapper.
    with delivery_context(
        state.get("source_snapshot"), request, reserve, is_batch, page_pin=state.get("source_pin")
    ) as delivery:
        payload = call(arguments)
    if delivery.snapshot is not None:
        state["source_snapshot"] = delivery.snapshot
    else:
        # The source cleared it (only the decisions view does, past its first page; with no snapshot in, this
        # is a no-op): later cursors stop carrying it.
        state.pop("source_snapshot", None)
    # A fragment re-reads this page: the pin makes it read what the first fragment did (`_advance_state` drops it).
    if delivery.page_pin is not None:
        state["source_pin"] = delivery.page_pin
    else:
        state.pop("source_pin", None)
    return payload


def _source_state(payload: dict) -> dict:
    source = payload.get("completeness")
    if not isinstance(source, dict):
        return {"state": "complete", "missing": []}
    # The old service flags an atomic payload as overflowing its approximate
    # row budget. Delivery now pages that payload exactly; it is not a source gap.
    missing = [m for m in source.get("missing", []) if m != "token_budget_exceeded"]
    if missing == source.get("missing", []):
        return source
    return {
        **source,
        "missing": missing,
        "state": "complete"
        if not missing and source.get("state") == "partial"
        else source.get("state", "complete"),
    }


def _get_stable_payload(payload: dict) -> dict:
    # Only transport bookkeeping is excluded. Scientific values and source
    # completeness remain part of the fingerprint.
    return {k: v for k, v in payload.items() if k not in {"as_of", "scope"}}


def _get_text_document(tool: str, args: dict, payload: dict) -> tuple[list, str] | None:
    """Locate a requested authored document, not an arbitrary long field."""
    data = payload.get("data", payload)
    if not isinstance(data, dict):
        return None
    prefix = ["data"] if "data" in payload else []
    if tool != "entity":
        return None
    view = args.get("view", "card")
    # Sub-note excerpts carry authored caveats alongside the main document.
    # Reconstruct the full JSON page so completing a text fragment cannot hide them.
    if data.get("sub_notes"):
        return None
    if view == "summary":
        for key in ("project_summary", "experiment_summary"):
            doc = data.get(key)
            if not isinstance(doc, dict):
                continue
            # The page AND its person block (what `--summary` replaces): page the whole JSON,
            # as for sub-notes, so neither text can fall out of a first-page context.
            if isinstance(doc.get("markdown"), str) and doc.get("document"):
                return None
            for field in ("markdown", "document"):
                if isinstance(doc.get(field), str):
                    return prefix + [key, field], doc[field]
    if view == "readme":
        doc = data.get("readme")
        if isinstance(doc, dict) and isinstance(doc.get("markdown"), str):
            return prefix + ["readme", "markdown"], doc["markdown"]
    if view == "notes":
        for key in ("project_notes", "experiment_notes", "run_notes", "notes"):
            doc = data.get(key)
            if isinstance(doc, str):
                return prefix + [key], doc
            if isinstance(doc, dict):
                for field in ("body", "text", "notes"):
                    if isinstance(doc.get(field), str):
                        return prefix + [key, field], doc[field]
    refs = args.get("refs") or []
    if (
        view != "record"
        and len(refs) == 1
        and (
            refs[0] == "team-note"
            # A sub-note's card IS its document, as the team note's is.
            or refs[0].startswith(
                ("team_note:", "team-note:", f"{EntityType.SUB_NOTE.value}:")
            )
        )
    ):
        entity = data.get("entity")
        if isinstance(entity, dict) and isinstance(entity.get("body"), str):
            return prefix + ["entity", "body"], entity["body"]
    return None


def page(
    payload: dict,
    tool: str,
    args: dict,
    state: dict,
    request: str | Request,
    budget: Budget,
    *,
    finish: Callable[[dict], dict] | None = None,
) -> dict:
    """Fit a whole source page, else its whole rows (`_send_rows`), else emit exact, resumable fragments of it.

    `finish` wraps a page (for example, a batch item) BEFORE every size check.
    Cursor state includes the original native page cursor: advancing a fragment
    never accidentally advances the underlying collection too.
    """
    wrap = finish or (lambda value: value)
    next_native = state.get("after") if "after" in state else _next(payload)
    if next_native:
        next_cursor = encode(_advance_state(state, next_native), request)
    else:
        next_cursor = None
    whole = dict(payload)
    if "completeness" in whole:
        whole["completeness"] = _source_state(payload)
    if "next_cursor" in whole or next_cursor:
        whole["next_cursor"] = next_cursor
    # _source_state can turn the service's partial into complete (the atomic
    # overflow marker is not a gap here), so defaults are dropped AFTER it.
    whole = _get_compact_unless_verbose(whole, args)
    if "offset" not in state and "row" not in state:
        # wrapped once: the answer sent is the one measured
        finished = wrap(fit_notes(whole, lambda candidate: budget.fits(wrap(candidate))))
        if budget.fits(finished):
            return finished

    longest_notes = get_notes(payload)
    # A page sent in parts carries the shortest excerpt: a later part re-reads the same bytes under any budget.
    payload = fit_notes(payload, lambda _candidate: False)
    stable = _get_stable_payload(payload)
    if "completeness" in stable:
        stable["completeness"] = _source_state(payload)
    # The rejoined JSON is the same answer the whole-fit path would have sent.
    stable = _get_compact_unless_verbose(stable, args)
    document = _get_text_document(tool, args, stable)
    path = None
    if document is not None:
        path, text = document
        length = state.get("length", len(text))
        if length > len(text):
            raise ContinuationError("source_changed: content was deleted; restart the read.")
        # A document view returns that document in text fragments. Hash only
        # the original prefix, not live identity/version bookkeeping. A full
        # raw result remains available through entity(view="record").
        content = text[:length]
    else:
        length = 0
        content = serialize(stable)
    fingerprint = _digest(content)
    if state.get("hash", fingerprint) != fingerprint:
        raise ContinuationError("source_changed: requested content changed; restart the read.")
    if document is None and "offset" not in state:
        rows = _send_rows(payload, stable, args, state, request, budget, wrap, fingerprint, next_native, next_cursor)
        if rows is not None:
            return rows
    sha256 = fingerprint
    if document is None and "row" in state:
        # A later budget fits no whole row of the rest (`token_budget` may change between calls): the rest's rows
        # go out as exact fragments of their own JSON, from the row the cursor names, never the rows already sent.
        key = _get_rows_key(stable)
        if key is None:
            raise ContinuationError("source_changed: requested content changed; restart the read.")
        content = serialize({"data": {key: stable["data"][key][state["row"]:]}})
        sha256 = _digest(content)
    offset = state.get("offset", 0)
    if offset >= len(content) and (offset or content):
        raise ContinuationError("Invalid continuation position; restart the read.")

    context = None
    if offset == 0 and tool == "entity" and args.get("view") in {"notes", "summary", "readme"}:
        data = stable.get("data", {})
        # `notes_version` too: a writer pins its replace to the version its text came
        # from (`probe notes write --base-version`), and a paged note shows it nowhere else.
        context = {
            key: data[key]
            for key in ("entity_type", "entity", "view", "notes_version")
            if key in data
        }
        if args.get("view") == "summary" and isinstance(data.get("notes"), dict):
            context["notes"] = data["notes"]
        for key in ("project_summary", "experiment_summary"):
            if args.get("view") == "summary" and path and isinstance(data.get(key), dict):
                # Which version, who edited it, `markdown: null` + `unreadable` on a withheld
                # page: everything but the text being paged (`path[-1]`). Paged as whole JSON
                # (no `path`), the summary is in the content itself.
                context[key] = {k: v for k, v in data[key].items() if k != path[-1]}
        if args.get("view") == "readme" and isinstance(data.get("readme"), dict):
            # Which repo and commit the text is from: everything but the text.
            context["readme"] = {k: v for k, v in data["readme"].items() if k != "markdown"}
    elif offset == 0 and tool == "entity" and args.get("view") == "metrics":
        # Sorted JSON puts a wide `all_keys` before the pins and the trainer's reward; lead with them (PR #6269).
        data = stable.get("data", {})
        # `key_metrics: []` is "nothing pinned", not unknown, so an empty list is kept.
        context = {key: data[key] for key in ("key_metrics", "reward_curves") if data.get(key) is not None} or None
    elif offset == 0 and path == ["data", "entity", "body"]:
        # A sub-note's TITLE says what the caveat is about; a body fragment
        # without it is text with no subject. (The team note has no title.)
        data = stable.get("data", {})
        entity = data.get("entity")
        if data.get("entity_type") == EntityType.SUB_NOTE and isinstance(entity, dict):
            context = {
                "entity_type": data["entity_type"],
                "entity": {k: v for k, v in entity.items() if k != "body"},
            }

    def candidate(end: int) -> dict:
        more = end < len(content)
        fragment_state = {
            **state,
            "offset": end,
            "length": length,
            "hash": fingerprint,
            "after": next_native,
        }
        cursor = encode(fragment_state, request) if more else next_cursor
        result = {
            "data": {
                "format": "text_fragment" if path else "json_fragment",
                "offset": offset,
                "text": content[offset:end],
                "total_chars": len(content),
                "sha256": sha256,
                "complete": not more,
            },
            "completeness": (
                {
                    **_source_state(payload),
                    "state": "partial",
                    "missing": list(
                        dict.fromkeys(
                            [
                                *_source_state(payload).get("missing", []),
                                "truncated_by_token_budget",
                            ]
                        )
                    ),
                }
                if more
                else _source_state(payload)
            ),
            "next_cursor": cursor,
        }
        if path:
            result["data"]["path"] = path
        if context is not None:
            result["data"]["context"] = context
        return wrap(_get_compact_unless_verbose(result, args))

    # A page pin is best-effort: one that leaves no room for a fragment (a small budget, a long snapshot, a native
    # cursor already holding it) is dropped, and the walk is as without it (changed bytes end it as `source_changed`).
    if "source_pin" in state and not _fits(budget, candidate, offset + 1):
        state.pop("source_pin")

    if context is not None and "notes" in context:
        shortest = {"data": {"notes": context["notes"]}}

        def fits_with(noted: dict, text_chars: int = 1) -> bool:
            context["notes"] = get_notes(noted)
            return budget.fits(candidate(min(len(content), offset + text_chars)))

        if fits_with(shortest):
            # What is left beside the shortest excerpt is shared equally by the note and the summary asked for.
            room = Size(*(part // 2 for part in get_room(budget, candidate(offset + 1))))
            if not fits_with(make_longer_notes([shortest], [longest_notes], room)[0]):
                fits_with(shortest)
        else:  # a note's end can cost more than its start: shorter still, before it is given up
            fits_with(fit_notes(shortest, lambda noted: fits_with(noted, LEAST_NOTE_CHARS), at_least=LEAST_NOTE_CHARS))

    # Optional first-page orientation must not strand the requested document.
    # Reserve its exact wrapped cost once before sizing the text. A giant
    # identity/caveat gets an explicit card door, never a silently partial copy.
    if context is not None and not budget.fits(candidate(offset + 1)):
        # The version stays (a few tokens): no card carries it, and a writer pins to it.
        version = {"notes_version": context["notes_version"]} if "notes_version" in context else {}
        for key in ("project_summary", "experiment_summary"):
            if isinstance(context.get(key), dict):
                # Which version, and a withheld page's warning: never dropped with the rest.
                version[key] = {
                    k: v for k, v in context[key].items() if k in ("version", "markdown", "unreadable")
                }
        context = {"omitted": True, "read_more": 'view="card"', **version}

    # Token count is not monotonic in characters. Binary sizing only selects a
    # candidate; a final exact check is mandatory, and one character is a finite
    # progress fallback. There is no repeated growing-prefix quadratic scan.
    low, high = offset + 1, min(len(content), offset + budget.byte_limit)
    best = None
    while low <= high:
        end = (low + high) // 2
        result = candidate(end)
        if budget.fits(result):
            best, low = result, end + 1
        else:
            high = end - 1
    if best is None:
        best = candidate(offset + 1)
        if not budget.fits(best):
            raise ContinuationError(
                "Request metadata exceeds this budget; use a larger token_budget."
            )
    return best


def _get_rows_key(stable: dict) -> str | None:
    """The page's rows: `data`'s largest list of objects (by its JSON), else None."""
    data = stable.get("data")
    if not isinstance(data, dict):
        return None
    lists = [(len(serialize(value)), key) for key, value in data.items()
             if isinstance(value, list) and value and all(isinstance(item, dict) for item in value)]
    return max(lists)[1] if lists else None


def _send_rows(
    payload: dict,
    stable: dict,
    args: dict,
    state: dict,
    request: str | Request,
    budget: Budget,
    wrap: Callable[[dict], dict],
    fingerprint: str,
    next_native: str | None,
    next_cursor: str | None,
) -> dict | None:
    """The largest run of WHOLE rows from `state["row"]` that fits, and a cursor to the rest; None when the page has
    no rows or one row alone cannot fit, so it goes out as exact fragments instead.

    A row cut mid-way lost what sorted after the cut: live run 3ec64418's failed-episodes page sent 6 rows and a 7th
    without its `task_name`, and the agent reported an episode with no task. A slice is the page's own JSON with
    fewer rows: the first carries every other field too, a later one only its rows; `rows_sent` says which
    (`start` to `end` of `total`, from 0) and the cursor re-reads the same page (`hash`), never skipping a row.
    """
    key = _get_rows_key(stable)
    if key is None:
        return None
    rows = stable["data"][key]
    total, start = len(rows), state.get("row", 0)
    if start >= total:
        raise ContinuationError("Invalid continuation position; restart the read.")
    source = _source_state(payload)
    cut = {**source, "state": "partial",
           "missing": list(dict.fromkeys([*source.get("missing", []), "truncated_by_token_budget"]))}

    def make_slice(begin: int, end: int, *, has_note: bool = True) -> dict:
        more = end < total
        data = {**stable["data"], key: rows[begin:end]} if begin == 0 else {key: rows[begin:end]}
        result = {**stable, "data": data} if begin == 0 else {"data": data}
        result["completeness"] = cut if more else source
        result["rows_sent"] = {"field": f"data.{key}", "start": begin, "end": end, "total": total}
        if more and has_note:  # Proof run 12-16: told only `rows_sent`, an agent answered with 4 of 15 rows.
            result["rows_sent"]["rest"] = (f"rows {end}-{total - 1} come with `cursor`: read them before an answer "
                                           "that needs them")
        cursor_state = {**state, "row": end, "hash": fingerprint, "after": next_native}
        result["next_cursor"] = encode(cursor_state, request) if more else next_cursor
        return wrap(_get_compact_unless_verbose(result, args))

    def fit_slice(begin: int, end: int, has_note: bool) -> dict | None:
        """The slice when it fits; one whose cursor passes the size caps does not."""
        try:
            result = make_slice(begin, end, has_note=has_note)
        except ContinuationError:
            return None
        return result if budget.fits(result) else None

    def take(begin: int, has_note: bool = True) -> tuple[int, dict] | None:
        """The slice from `begin`: every remaining row when they fit (the last slice carries no cursor), else the
        most whole rows that fit beside a cursor and the `rest` note, or without the note when no row fits beside
        it; None when not one row does."""
        if (result := fit_slice(begin, total, has_note)) is not None:
            return total, result
        low, high, best = begin + 1, total - 1, None
        while low <= high:
            end = (low + high) // 2
            if (result := fit_slice(begin, end, has_note)) is not None:
                best, low = (end, result), end + 1
            else:
                high = end - 1
        return best if best is not None or not has_note else take(begin, has_note=False)

    if start:
        # None: this budget fits no row of the rest, which then goes out as fragments (`page`).
        return taken[1] if (taken := take(start)) is not None else None
    # Decided on the first slice, for the whole page: walk it at this budget, and fragment it if any slice holds
    # no whole row.
    first, begin = None, 0
    while begin < total:
        if (taken := take(begin)) is None:
            return None
        first = first or taken[1]
        begin = taken[0]
    return first


def _fits(budget: Budget, candidate: Callable[[int], dict], end: int) -> bool:
    """Whether the fragment ending at `end` fits; one whose cursor passes the size caps does not."""
    try:
        return budget.fits(candidate(end))
    except ContinuationError:
        return False


def _sql_page(arguments: dict, call: Callable[[dict], dict]) -> dict:
    """ONE page for `query_sql`, never a cursor.

    Every other tool pages by calling its source again. For SQL that would
    RE-RUN the query, and any query over live data (a running run, `now()`)
    returns a different page two -- which this module then rejects as
    `source_changed`. So a result that does not fit is cut instead:

        fits the budget ──────────────────────────> returned as-is
        has rows ── keep the longest prefix that fits, truncated=True,
                    truncated_reason="byte_limit", row_count = rows kept,
                    rows_fetched = rows the server returned
        discovery ── truncated=True, and first drop `column_names` from the
                     END: every table stays named, and one listed without its
                     names is one to ask for with `tables=[...]`. Only then
                     keep whole tables in order, naming the rest in
                     `omitted_tables`.
    """
    budget = Budget(arguments.get("token_budget", 2000))
    payload = call(dict(arguments))
    if budget.fits(payload):
        return payload
    rows = payload.get("rows")
    if isinstance(rows, list):

        # `rows_fetched` says how much was cut: 40 of 534 reads very unlike 40
        # of 41, and without it a reader could not tell which it was handed.
        def cut(n: int) -> dict:
            return {
                **payload,
                "rows": rows[:n],
                "row_count": n,
                "rows_fetched": len(rows),
                "truncated": True,
                "truncated_reason": "byte_limit",
            }

        lo, hi = 0, len(rows)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if budget.fits(cut(mid)):
                lo = mid
            else:
                hi = mid - 1
        if budget.fits(cut(lo)):
            return cut(lo)
    tables = payload.get("tables")
    if isinstance(tables, list):
        # The no-argument listing tells agents to write only the names it
        # lists, so losing a TABLE would forbid it. Shed the last tables'
        # column names first; the fewest that fits is the answer.
        named = len(tables)

        def unnamed(k: int) -> dict:
            head = tables[: named - k]
            tail = [{f: v for f, v in t.items() if f != "column_names"} for t in tables[named - k :]]
            return {**payload, "tables": [*head, *tail], "truncated": True}

        if any("column_names" in t for t in tables):
            if budget.fits(unnamed(named)):
                lo, hi = 1, named
                while lo < hi:
                    mid = (lo + hi) // 2
                    if budget.fits(unnamed(mid)):
                        hi = mid
                    else:
                        lo = mid + 1
                return unnamed(lo)
            # Not even the bare names fit: cut whole tables from those, so the
            # page names as many tables as it can.
            tables = unnamed(named)["tables"]
        kept: list = []
        for i, table in enumerate(tables):
            trial = {
                **payload,
                "tables": [*kept, table],
                "omitted_tables": [t.get("name") for t in tables[i + 1 :]],
                "truncated": True,
            }
            if not budget.fits(trial):
                break
            kept.append(table)
        omitted = [t.get("name") for t in tables[len(kept) :]]
        result = {**payload, "tables": kept, "omitted_tables": omitted, "truncated": True}
        if kept and budget.fits(result):
            return result
    raise ContinuationError(
        "The SQL result does not fit token_budget even when cut; select fewer columns, "
        "aggregate, or raise token_budget."
    )


def invoke(
    tool: str,
    arguments: dict,
    call: Callable[[dict], dict],
    scope: str,
    *,
    defaults: Mapping[str, Any] | None = None,
    finish: Callable[[dict], dict] | None = None,
) -> dict:
    """Run an authenticated tool read and budget the complete emitted result.

    With `defaults` (the tool's declared argument defaults) every cursor this
    read emits also carries the request's optional non-default arguments
    (`bind`), for `resume` to fill back in; the MCP tool layer passes them and
    resumes first. Without, cursors are hash-only. `finish` adds to each page
    before it is measured (`probe paper find`'s `next_command`), so the budget
    counts it.
    """
    if tool == "browse":
        from .browse import invoke as browse_invoke

        return browse_invoke(arguments, call, scope)
    if tool == "query_sql":
        return _sql_page(arguments, call)
    budget = Budget(arguments.get("token_budget", 2000))
    request: str | Request = (
        binding(tool, arguments, scope)
        if defaults is None
        else bind(tool, arguments, scope, defaults)
    )
    state = decode(arguments.get("cursor"), request)
    native_args = dict(arguments)
    native_args["cursor"] = state.get("native")
    # A fragment resumes the same source page even if the caller changes the
    # delivery budget. Otherwise the service's row window changes under it.
    native_args["token_budget"] = state.get("source_budget", budget.token_limit)
    state["source_budget"] = native_args["token_budget"]
    if tool == "entity" and len(arguments.get("refs", [])) > 1:
        return _batch(arguments, native_args, call, state, request, budget)
    payload = _read(call, native_args, state, request)
    return page(payload, tool, arguments, state, request, budget, finish=finish)


def _batch(
    args: dict,
    native_args: dict,
    call: Callable[[dict], dict],
    state: dict,
    request: str | Request,
    budget: Budget,
) -> dict:
    refs = args["refs"]
    index = state.get("index", 0)
    if index >= len(refs):
        raise ContinuationError("Invalid batch position; restart the read.")
    rows: list[dict] = []
    missing: list[dict] = []
    fitted: dict | None = None
    longest_notes: list[Any] = []

    def make_fuller_page(page_: dict) -> dict:
        """The page with what its rows left of the budget shared among the notes cut to make them fit."""
        longer = {**page_, "rows": make_longer_notes(page_["rows"], longest_notes, get_room(budget, page_))}
        return longer if budget.fits(longer) else page_

    while index < len(refs):
        one = refs[index]
        one_args = {**native_args, "refs": [one]}
        # What this item's row adds around its own page: the ref echo, the row
        # list and `missing`, and the batch cursor to the next ref, built the
        # way `wrap` builds it (its width varies with the encoded request).
        next_ref = encode({"index": index + 1, "native": None}, request) if index + 1 < len(refs) else None
        reserve = count_tokens(
            serialize({"rows": [{"ref": one}], "missing": [], "next_cursor": next_ref})
        )
        result = _read(call, one_args, state, request, reserve=reserve, is_batch=True)
        # The shortest note first, so a long one does not push later refs to another page (`make_fuller_page`).
        source_page, result = result, fit_notes(result, lambda _candidate: False)
        is_missing = isinstance(result.get("missing"), list) and not result.get("rows")
        item_state = {**state, "index": index}

        def wrap(item: dict) -> dict:
            item_cursor = item.get("next_cursor")
            if item_cursor:
                cursor = item_cursor
            elif index + 1 < len(refs):
                cursor = encode({"index": index + 1, "native": None}, request)
            else:
                cursor = None
            if is_missing and not isinstance(item.get("data"), dict):
                return _get_compact_unless_verbose(
                    {
                        "rows": rows,
                        "missing": missing + item.get("missing", []),
                        "next_cursor": cursor,
                    },
                    args,
                )
            return _get_compact_unless_verbose(
                {
                    "rows": rows + [_batch_row_on_the_wire(one, item)],
                    "missing": missing,
                    "next_cursor": cursor,
                },
                args,
            )

        # Do not hide a source page's own continuation inside a completed batch.
        whole = dict(result)
        if "completeness" in whole:
            whole["completeness"] = _source_state(result)
        if _next(result):
            whole["next_cursor"] = encode(_advance_state(item_state, _next(result)), request)
        combined = wrap(_get_compact_unless_verbose(whole, args))
        if budget.fits(combined) and "offset" not in item_state and "row" not in item_state:
            longest_notes += [get_notes(source_page)] * (len(combined["rows"]) - len(rows))
            rows, missing = combined["rows"], combined.get("missing", [])
            fitted = combined
            if _next(result):
                return make_fuller_page(combined)
            index += 1
            state = {"native": None, "source_budget": budget.token_limit}
            native_args = {**native_args, "cursor": None, "token_budget": budget.token_limit}
            if index == len(refs):
                return make_fuller_page(combined)
            continue
        if fitted is not None:
            # This ref does not fit beside the rows already taken. Send the page
            # the previous pass MEASURED: its cursor already starts this ref
            # afresh. Re-encoding `item_state` here carried this ref's source
            # snapshot and budget pin (~160 tokens vs ~40) into a page nobody had
            # measured, so a short note then a long one at 512 went out over
            # budget, was refused at the boundary, and retried into the same
            # page. Nothing of this ref was sent, so it owes no pinned snapshot.
            return make_fuller_page(fitted)
        return page(source_page, "entity", one_args, item_state, request, budget, finish=wrap)
    raise AssertionError("batch must return or advance")
