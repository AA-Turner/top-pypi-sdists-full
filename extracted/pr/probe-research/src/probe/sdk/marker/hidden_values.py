# ---------------------------------------------------------------------------
# WHAT THE SAVED CHAT HIDES (agent feedback D34, D46)
# ---------------------------------------------------------------------------
#
# The chat's uploader writes one line per saved event it hid a value in, never the value
# (`probe.foundation.transcripts.hidden_values`); the prompt hook tells the chat's agent, once each.

HIDDEN_VALUES_SUFFIX = ".hidden"
#: The events the agent was told of, by key, and how long the record was then.
HIDDEN_TOLD_SUFFIX = ".hidden-told"
#: What a person asked to keep: kept with the chat, so a restarted chat keeps it too.
KEEP_REQUESTS_SUFFIX = ".keeps"
#: Its own line in every mode that uploads, never part of an `AUTO_*` line (D43).
HIDDEN_VALUES_NOTICE = (
    "Probe hid {values} in this chat's saved copy ({places}). {question} "
    "`probe session keep-secrets {ids} \"<why>\"`."
)
#: What was asked to be kept and stays hidden, unless the command said so itself (`mark_failures_said`).
FAILED_KEEPS_NOTICE = "Probe could not save part of this chat as typed. {failures}"
#: Why an event asked back stays hidden, by the word the server gave, its status, or the uploader's own.
WHY_STILL_HIDDEN = {
    "gone": "its line is no longer on this machine",
    "differs": "the saved chat says something else there",
    "unproven": "the server could not check that this is the text that was hidden",
    "not_stored": "the server does not keep that text, so there is nothing to show",
    "not-saved": "Probe no longer saves that part of the chat's file",
    "403": "this chat was saved by someone else",
    "410": "the saved chat was deleted",
    "413": "the text is too long",
    "unanswered": "the server gave no answer for it for a day; asking again tries again",
}
#: Events one notice names; the rest are counted (the command with no id lists all).
HIDDEN_NOTICE_MAX_EVENTS = 8


def take_hidden_values_notice(session_id: str) -> "str | None":
    """The notice for what was hidden since the last one, marked told; None when there is nothing new, or when the
    mark cannot be written (it would be said on every prompt)."""
    if not valid_session_id(session_id):
        return None
    told_path = sessions_dir() / (session_id + HIDDEN_TOLD_SUFFIX)
    try:
        size = (sessions_dir() / (session_id + HIDDEN_VALUES_SUFFIX)).stat().st_size
        told = _load_told_values(told_path)
        if told["size"] == size:
            return None
        entries, failures = _load_hidden_entries(session_id)
    except (OSError, ValueError):
        return None
    new = {entry["key"]: entry for entry in _drop_replaced(entries) if entry["key"] not in told["keys"]}
    # Once for each value: a prompt is written twice, and both rows may have failed.
    lost = list(dict.fromkeys(failure for mark, failure in failures.items() if mark not in told["keys"]))
    keys = sorted(told["keys"] | set(new) | set(failures))
    if not _publish_atomically(told_path, json.dumps({"size": size, "keys": keys})):
        return None
    said = [_render_hidden_notice(list(new.values()))] if new else []
    if lost:
        said.append(FAILED_KEEPS_NOTICE.format(failures=say_still_hidden(lost[:HIDDEN_NOTICE_MAX_EVENTS])))
        said += ["And %d more." % (len(lost) - HIDDEN_NOTICE_MAX_EVENTS)] if len(lost) > HIDDEN_NOTICE_MAX_EVENTS else []
    return " ".join(said) or None


def mark_failures_said(session_id: str, failures: "list[tuple[str, int, float]]") -> None:
    """The command said that these, as (stream, line_no, when it was settled), stay hidden: no notice repeats it."""
    if not failures or not valid_session_id(session_id):
        return
    told_path = sessions_dir() / (session_id + HIDDEN_TOLD_SUFFIX)
    told = _load_told_values(told_path)
    keys = sorted(told["keys"] | {_make_failure_mark(*failure) for failure in failures})
    _publish_atomically(told_path, json.dumps({"size": told["size"], "keys": keys}))


def _make_failure_mark(stream: str, line_no: int, at: float) -> str:
    return "failed %s %d %r" % (stream, line_no, at)


def say_still_hidden(failures: "list[tuple[str, str]]") -> str:
    """`Still hidden: k3f9c2 (turn 14, github-token): the saved chat says something else there.`, one for each why, of
    (the event in words, why)."""
    by_why: "dict[str, list[str]]" = {}
    for event, why in failures:
        by_why.setdefault(WHY_STILL_HIDDEN.get(why, "the server did not take the original text"), []).append(event)
    return " ".join("Still hidden: %s: %s." % ("; ".join(events), why) for why, events in by_why.items())


def _drop_replaced(entries: "list[dict]") -> "list[dict]":
    """Without the events that are other ones since the chat was sent again (`HiddenRecord.find_replaced`)."""
    newest = {entry["chat"]: entry["stream"] for entry in entries}
    now = {entry["words"] for entry in entries if entry["stream"] == newest[entry["chat"]]}
    return [entry for entry in entries if entry["stream"] == newest[entry["chat"]] or entry["words"] not in now]


def _load_told_values(path: Path) -> dict:
    try:
        told = json.loads(path.read_text(encoding="utf-8"))
        return {"size": int(told["size"]), "keys": set(map(str, told["keys"]))}
    except (OSError, ValueError, KeyError, TypeError):
        return {"size": -1, "keys": set()}


def _load_hidden_entries(session_id: str) -> "tuple[list[dict], dict[str, tuple[str, str]]]":
    """The record's events that had something hidden, as `{"key", "id", "turn", "rules", "count", "is_helpers"}` and
    what tells a chat sent again (`chat`, `stream`, `words`); and by its mark, each one asked back that stays hidden in
    the chat's newest stream: (the event in words, why)."""
    entries, by_place, outcomes = [], {}, {}
    with open(sessions_dir() / (session_id + HIDDEN_VALUES_SUFFIX), "rb") as handle:
        for line in handle:
            try:
                entry = json.loads(line)
                place = (str(entry.get("stream")), int(entry.get("line_no", -1)))
                if "outcome" in entry:
                    outcomes[place] = (str(entry["outcome"]), str(entry.get("why") or ""), float(entry["at"]))
                    continue
                words = (entry.get("chat"), entry.get("digest") or entry["key"], entry.get("index"))
                by_place[place] = {
                    "chat": entry.get("chat"), "stream": entry.get("stream"), "words": words,
                    "key": str(entry["key"]), "id": str(entry["id"]), "turn": int(entry["turn"]),
                    "rules": [str(rule) for rule in entry["rules"]], "count": int(entry["count"]),
                    "is_helpers": bool(entry.get("is_helpers"))}
                entries.append(by_place[place])
            except (ValueError, KeyError, TypeError):
                continue  # still being written, or cut by a crash; or when an answer was first missing
    newest = {entry["chat"]: entry["stream"] for entry in entries}
    latest = {entry["key"]: entry for entry in entries}
    failures = {}
    for place, (outcome, why, at) in outcomes.items():
        entry = by_place.get(place)
        if entry is not None and outcome != "shown" and entry["stream"] == newest[entry["chat"]]:
            turn = latest[entry["key"]]["turn"]
            event = say_hidden_event(entry["id"], turn, entry["is_helpers"], tuple(entry["rules"]))
            failures[_make_failure_mark(*place, at)] = (event, "gone" if outcome == "gone" else why)
    return entries, failures


def say_hidden_event(event_id: str, turn: int, is_helpers: bool, rules: "tuple[str, ...]") -> str:
    """`k3f9c2 (turn 14, github-token)`."""
    return "%s (%s, %s)" % (event_id, say_hidden_place(turn, is_helpers), ", ".join(rules))


def say_hidden_place(turn: int, is_helpers: bool) -> str:
    """Where a hidden value is, in words: never its name, since turns are counted again when a chat is sent again."""
    return "%s %d" % ("a helper agent's turn" if is_helpers else "turn", turn)


def _render_hidden_notice(entries: "list[dict]") -> str:
    named = entries[:HIDDEN_NOTICE_MAX_EVENTS]
    places = "; ".join("%s: %s, %s" % (
        entry["id"], say_hidden_place(entry["turn"], entry["is_helpers"]), ", ".join(entry["rules"])) for entry in named)
    left = len(entries) - len(named)
    if left:
        places += "; and %d more, listed by `probe session keep-secrets`" % left
    count = max(1, sum(entry["count"] for entry in entries))
    return HIDDEN_VALUES_NOTICE.format(
        values="1 value that looked like a key" if count == 1 else "%d values that looked like keys" % count,
        places=places, question="Not a key?" if count == 1 else "Not keys?",
        ids=named[0]["id"] if len(entries) == 1 else "<id...>",
    )
