# ---------------------------------------------------------------------------
# PROBE'S RULES IN A CHAT THAT IS ON OR READ (fixes-1108b T1=A). Where the daemon records and the agent's hooks
# add them (`agent_rules` stamps its block `hook`), the rules file keeps Probe's intro and the auto-mode guide;
# the rules below and the team note reach a chat only while it is not off: from the first hook event that reaches
# the model, or the switch's own answer. In parts of at most RULES_PART_CHARS, as the inline skills go: Claude
# Code and Codex cut a hook's context past ~10,000 characters. `<sid>.rules` holds `{"next", "of"}`; a fresh
# context (a start, `/clear`, a compaction) or a move to off takes them out (`reset_given_rules`).
# ---------------------------------------------------------------------------

#: The daemon body's `probe ask` line (`agent_rules.ask_line` swaps it where answers wait for the next prompt).
DAEMON_ASK_LINE = (
    '`probe ask "<question>"` - before new ML work, check what the team already did. The answer arrives later '
    "as a `[Probe]` message; use `--wait`, with a long timeout, if you can't go on without it.\n"
)
#: How the main agent names a run, experiment or project to the researcher: the LINKS section here and a
#: paragraph of `agent_rules.POINTER_BODY` and `agent_rules.RUNS_POINTER_BODY`, one text.
LINKS_RULE = (
    "To the researcher, write a run, experiment or project as `[name](url)` with the `url` Probe gave, never a "
    "bare id. A list prints it when `--fields` names `url`. Only an id: `probe run|experiment|project get "
    "id:<uuid>` prints its `url`. No `url`: its name.\n"
)
#: The same words wrapped at 77 columns, as `agent_rules.POINTER_BODY`'s prose is: the pointer bodies' copy.
LINKS_RULE_FLOWED = textwrap.fill(LINKS_RULE.rstrip("\n"), 77, break_long_words=False, break_on_hyphens=False) + "\n"
_PAPERS_AND_PLAN_RULES = (
    "### PAPERS:\n"
    "\n"
    "`probe paper find \"<question as a sentence>\"` - search papers yourself, before any web search. `--mode read "
    "--paper-id arxiv:<id> --query \"<question>\"` returns the passages of one paper that answer it.\n"
    "\n"
    "### PLAN FIRST:\n"
    "\n"
    "Before writing code for ML research - reproducing a paper, building on a paper's or a repo's code, a new "
    "method or experiment - run the `plan-research-review` skill, unless an approved plan already covers the work.\n"
)
_LINKS_AND_FEEDBACK_RULES = (
    "### LINKS:\n"
    "\n"
    + LINKS_RULE
    + "\n"
    "### FEEDBACK:\n"
    "\n"
    "`probe feedback send \"<text>\"` - when Probe gets in your way, say what happened and what would have helped. "
    "It is sent without asking the researcher.\n"
    "\n"
    "`probe doctor --send` - when a `probe` command fails with an error or says the daemon stopped, send the Probe "
    "team a diagnostic report, once per problem; quote the id it prints in feedback. You have no Probe MCP tools here; that is not a failure.\n"
)
#: Probe's working rules in the daemon profile: the end of `agent_rules.DAEMON_POINTER_BODY`, byte for byte.
DAEMON_RULES = (
    "### ASK THE DAEMON:\n\n"
    + DAEMON_ASK_LINE
    + "\n"
    "`probe ask --writer \"<request>\"` - ask the daemon's writer to change the record (file runs, make or regroup "
    "an experiment). Its reply says what it did.\n"
    "\n"
    + _PAPERS_AND_PLAN_RULES
    + "\n"
    "### DAEMON MESSAGES:\n"
    "\n"
    + PROBE_MESSAGES_RULE
    + "\n"
    + _LINKS_AND_FEEDBACK_RULES
)
#: How to treat `[Probe]` messages where no daemon serves the chat: the researcher's dashboard messages, run alerts,
#: compute messages and the service's notices still arrive (`reads_hook`), so the rule and its limits stay.
_PROBE_MESSAGES_RULES = "### PROBE MESSAGES:\n\n" + PROBE_MESSAGES_RULE
#: The head of the rules a hook adds to an `on (inline)` chat (`get_inline_rules`): the daemon is off and
#: `probe ask` is refused. Its last sentence, how the agent reads, is `INLINE_READS` / `INLINE_READS_OLD_CLI`.
INLINE_RULES_HEAD = (
    "### INLINE MODE:\n\n"
    "Probe is `on (inline)` for this chat: the Probe daemon is off, so `probe ask` is unavailable. "
    "Read the team's prior work and write Probe records yourself with the `probe` CLI, by the inline recording "
    "skills, and instrument runs with the SDK. "
)
#: ...and to a `read only (inline)` chat.
INLINE_READ_ONLY_RULES_HEAD = (
    "### INLINE MODE:\n\n"
    "Probe is `read only (inline)` for this chat: the Probe daemon is off, so `probe ask` is unavailable. "
    "Read the team's prior work yourself with the `probe` CLI, and record nothing new. "
)
#: Working rules injected by hook when no daemon serves the chat and it is not inline (`is_daemon_mode` is
#: False: a stored `full`, `read-only` in a chat the lean plugin did not start, or nothing stored yet): `probe ask`
#: is refused.
NO_DAEMON_FULL_RULES = (
    "### SESSION STATE:\n\n"
    "The Probe daemon is not recording this chat, so `probe ask` is unavailable. "
    "You instrument your runs with the SDK and can read runs directly (`probe run get <id>`, `probe run list`). "
    "To read and write Probe yourself, switch to inline (`/probe inline`, or `probe session state inline` in auto mode); "
    "to hand this chat to the daemon, switch to on (`/probe on`, or `probe session state on`).\n"
    "\n"
    + _PAPERS_AND_PLAN_RULES
    + "\n"
    + _PROBE_MESSAGES_RULES
    + "\n"
    + _LINKS_AND_FEEDBACK_RULES
)
#: Above each part; `{part}` is RULES_PART_OF when there is more than one.
RULES_LEAD = "Probe's rules for this chat, in force while Probe is on or read here{part}:"
RULES_PART_OF = " (part {n} of {of}{more})"
RULES_MORE = "; the rest comes with your next steps"
RULES_REST = " (the rest)"
#: Above the team's lines (previews, decisions off) when they come alone (a rules file holds the rest): one line...
ONE_MORE_RULE_LEAD = "One more Probe rule for this chat:"
#: ...or both.
MORE_RULES_LEAD = "More Probe rules for this chat:"
#: The team note in a chat (pi's prompt says the same, `team_note_prompt.render_for_prompt`).
TEAM_NOTE_CONTEXT = (
    "## Probe team note\n\n"
    "The lab's shared memory -- what this team is working on, has decided, and what not to repeat. "
    "Edit `{document}` directly to change it for the team; edits sync automatically.\n\n{note}"
)
#: ...and when the rules and the note together pass RULES_MAX_CHARS.
TEAM_NOTE_TOO_LONG = (
    "## Probe team note\n\n"
    "The team note is too long to add here. Read `{document}` before ML work: it is the team's shared memory "
    "(what it works on, has decided, and what not to repeat), and edits to it sync."
)
#: What a move to off adds once the rules were given in this chat.
RULES_SET_ASIDE = "Set aside Probe's rules and the team note given earlier in this chat until Probe is on or read again."
RULES_PART_CHARS = 7_000
RULES_MAX_CHARS = 14_000
#: All of Probe's context in one hook answer stays under this: Claude Code saves more than 10,000 characters
#: to a file and shows 2,000 of it, and Codex cut 12,000 in the middle but not 9,000 (codex 0.167, 2026-11-08).
HOOK_CONTEXT_CHARS = 9_000
RULES_SUFFIX = ".rules"
#: The rules block's stamp word when its rules come by hook (`agent_rules.HOOK_STAMP`).
HOOK_STAMP = "hook"
#: The team note as a chat gets it, written by the CLI's sync (`team_note.render`): collapsed, and absent while
#: a workspace limit hides team items. Beside the document, `probe-team-note.md`.
TEAM_NOTE_DIRNAME = "team-note"
TEAM_NOTE_DOCUMENT = "probe-team-note.md"
TEAM_NOTE_CONTEXT_FILE = "context.md"
#: The rules block's begin, under either install names' markers (old, then new): stdlib-only here, so
#: spelt out; `install_names.get_rules_begin_prefixes()` holds the same (tests/test_install_names.py).
_RULES_BEGINS = ("<!-- probe-research:begin", "<!-- probe:begin")


def get_team_note_document() -> Path:
    """The team note's document (`team_note.paths().document`)."""
    return state_dir() / TEAM_NOTE_DIRNAME / TEAM_NOTE_DOCUMENT


def get_team_note_context_path() -> Path:
    return state_dir() / TEAM_NOTE_DIRNAME / TEAM_NOTE_CONTEXT_FILE


def has_hook_stamp(instruction: "Path | str") -> bool:
    """Does the agent's rules file `instruction` leave Probe's rules to its hooks (the block's stamp says `hook`)?"""
    try:
        with open(instruction, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return False
    found = [at for at in (text.find(begin) for begin in _RULES_BEGINS) if at >= 0]
    if not found:
        return False
    start = min(found)
    stamp = text[start:].split("\n", 2)[1:2]
    words = stamp[0].strip()[4:-3].split() if stamp and stamp[0].strip().startswith("<!-- v") else []
    return HOOK_STAMP in words[1:]


#: The team-features cache (project-preview fixes F7): one entry per server + credential digest, written by the
#: daemon's 300 s read and the CLI's reads of `GET /v1/teams/features`, and its decisions switch by every
#: `probe decision` call's answer (`save_team_feature`); the rules read it, never the network.
TEAM_FEATURES_FILENAME = "team-features.json"
#: An entry this old is dropped on the next write (a sign-in long gone).
TEAM_FEATURES_KEEP_S = 30 * 24 * 3600.0
#: Entries kept, newest first: run-scoped SDK tokens each add one, and every prompt hook parses the file.
TEAM_FEATURES_MAX_ENTRIES = 16
#: The team switch (`PROJECT_PREVIEWS_FEATURE` in sdk/client/resources/projects/panes.py).
PROJECT_PREVIEWS_FEATURE = "project_previews"
PREVIEWS_RULES_LINE = "Previews: after `probe project create`, write its preview (`write-preview`)."
#: The team switch for decisions (the daemon's `bite.DECISIONS_FEATURE`, the server's `team_features.DECISIONS`).
DECISIONS_FEATURE = "decisions"
#: Added while the cache says the team has decisions off (D1), to the rules of a chat whose agent records Probe
#: itself (DECISIONS_LINE_KINDS). Short: every team's note room pays for it (`get_team_note_room`).
DECISIONS_OFF_RULES_LINE = (
    "Decisions are off for this team: put choices and approvals in the experiment's note (`probe notes append`)."
)
#: How old the newest cached answer may be and still say decisions are off: older says nothing, so a team that
#: turns decisions on is never told "off" for the cache's whole keep (TEAM_FEATURES_KEEP_S). What refreshes it: the
#: daemon's read every 300 s while it records, the SDK's read of the switches (a pane push, a multipart upload),
#: and every `probe decision add|list|remove` (its answer, or its 403 `decisions_off`, says whether they are on).
DECISIONS_OFF_MAX_AGE_S = 24 * 3600.0
#: An entry stamped later than this past now (another clock, a bad one) never counts as the newest.
TEAM_FEATURES_CLOCK_SKEW_S = 300.0
#: The rules kinds (`_get_rules_kind`) that get it: never `daemon` (the daemon's writer records, and the write gate
#: refuses the agent's `probe notes append`) nor `inline_read_only` (it records nothing); nor any chat whose state
#: is read only or off, which a `full` chat can be (`_has_decisions_line`).
DECISIONS_LINE_KINDS = frozenset({"inline", "full"})


def get_team_features_path() -> Path:
    return state_dir() / TEAM_FEATURES_FILENAME


def get_team_features_key(base_url: str, token: str) -> str:
    """An entry's key: the daemon's (`probe_api.fetch_team_features`), never the token itself."""
    import hashlib  # noqa: PLC0415 -- off the status line's path

    return hashlib.sha256(f"{get_key_server(base_url)}\0{token}".encode()).hexdigest()


def _load_team_features_file() -> dict:
    try:
        data = json.loads(get_team_features_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_team_features(base_url: str, token: str, features: "frozenset[str] | list[str]",
                       now: "float | None" = None) -> bool:
    """Record what the server turns on for this credential's team. Best effort: True when written, never raises."""
    if not token:
        return False
    at = time.time() if now is None else now
    try:
        entries = {key: entry for key, entry in _load_team_features_file().items()
                   if isinstance(entry, dict) and at - (_finite(entry.get("at")) or 0.0) < TEAM_FEATURES_KEEP_S}
        entries[get_team_features_key(base_url, token)] = {"features": sorted(set(features)), "at": at}
        # Lock-free: two writers racing may drop an entry, and the next read of the switch refills it.
        newest = sorted(entries, key=lambda key: _finite(entries[key].get("at")) or 0.0, reverse=True)
        entries = {key: entries[key] for key in newest[:TEAM_FEATURES_MAX_ENTRIES]}
        return _publish_atomically(get_team_features_path(), json.dumps(entries, sort_keys=True) + "\n")
    except Exception:  # noqa: BLE001 -- a cache miss only costs the next chat its previews line
        return False


def _get_active_credentials() -> "list[tuple[str, str]]":
    """The chat's server and credentials: the active context's key and daemon key, and PROBE_TOKEN when set."""
    data = _read_config()
    contexts = data.get("contexts")
    row = contexts.get(data.get("current_context") or "default") if isinstance(contexts, dict) else data
    row = row if isinstance(row, dict) else {}
    url = row.get("base_url")
    base = url if isinstance(url, str) and url.strip() else DEFAULT_SERVER
    pairs = [(base, row.get(name)) for name in ("token", "companion_token")]
    if os.environ.get("PROBE_TOKEN"):
        pairs.append((os.environ.get("PROBE_BASE_URL") or base, os.environ["PROBE_TOKEN"]))
    return [(server, token) for server, token in pairs if isinstance(token, str) and token]


def has_project_previews() -> bool:
    """Does the cache say the active context's team has previews on? A missing entry says no."""
    try:
        entries = _load_team_features_file()
        keys = [get_team_features_key(base, token) for base, token in _get_active_credentials()]
    except Exception:  # noqa: BLE001 -- the rules still go out, without the line
        return False
    for key in keys:
        entry = entries.get(key)
        features = entry.get("features") if isinstance(entry, dict) else None
        if isinstance(features, list) and PROJECT_PREVIEWS_FEATURE in features:
            return True
    return False


def has_decisions_off(now: "float | None" = None) -> bool:
    """Does the cache say the active context's team has decisions off? The newest entry that lists the team's
    switches answers, whichever of the chat's keys wrote it, and only while it is under DECISIONS_OFF_MAX_AGE_S;
    a missing, old or unreadable entry says nothing."""
    try:
        entries = _load_team_features_file()
        keys = [get_team_features_key(base, token) for base, token in _get_active_credentials()]
    except Exception:  # noqa: BLE001 -- the rules still go out, without the line
        return False
    at_now = time.time() if now is None else now
    listed = [entry for entry in (entries.get(key) for key in keys)
              if isinstance(entry, dict) and isinstance(entry.get("features"), list)
              and (_finite(entry.get("at")) or 0.0) <= at_now + TEAM_FEATURES_CLOCK_SKEW_S]
    if not listed:
        return False
    newest = max(listed, key=lambda entry: _finite(entry.get("at")) or 0.0)
    age = max(0.0, at_now - (_finite(newest.get("at")) or 0.0))  # within the skew: just written
    return age < DECISIONS_OFF_MAX_AGE_S and DECISIONS_FEATURE not in newest["features"]


def save_team_feature(base_url: str, token: str, name: str, is_on: bool, now: "float | None" = None) -> bool:
    """Record one switch a call's own answer gave (a `probe decision` call: done, or 403 `decisions_off`), keeping
    the rest of this credential's entry. Best effort through `save_team_features`: True when written, never raises."""
    try:
        entry = _load_team_features_file().get(get_team_features_key(base_url, token)) if token else None
        known = entry.get("features") if isinstance(entry, dict) else None
        features = {str(item) for item in known} if isinstance(known, list) else set()
    except Exception:  # noqa: BLE001 -- a cache miss only costs the next chat its line
        return False
    features = features | {name} if is_on else features - {name}
    return save_team_features(base_url, token, sorted(features), now=now)


def _has_decisions_line(kind: str, state: "str | None") -> bool:
    """Does this chat get the decisions-off line? A kind that records itself, in a state that may write."""
    return kind in DECISIONS_LINE_KINDS and state not in (STATE_READ_ONLY, STATE_OFF) and has_decisions_off()


def _get_team_lines(kind: str, state: "str | None") -> str:
    """The rules lines the team's switches add (the cache) to a `kind` of rules in `state`: previews on,
    decisions off (`_has_decisions_line`)."""
    lines = [PREVIEWS_RULES_LINE] if has_project_previews() else []
    if _has_decisions_line(kind, state):
        lines.append(DECISIONS_OFF_RULES_LINE)
    return "".join("\n" + line + "\n" for line in lines)


def get_team_note_room() -> int:
    """Characters the note may take beside the rules and its heading, the team's lines (previews, decisions off)
    always counted: whether it fits never hangs on the team's switches, so its health (`team_note.render`)
    agrees with chats."""
    heading = "\n" + TEAM_NOTE_CONTEXT.format(document=get_team_note_document(), note="")
    longest = max(len(DAEMON_RULES), len(NO_DAEMON_FULL_RULES), *(
        len(get_inline_rules(is_read_only=is_read_only, has_bridge=has_bridge))
        for is_read_only in (False, True) for has_bridge in (False, True)))
    team_lines = len("\n" + PREVIEWS_RULES_LINE + "\n") + len("\n" + DECISIONS_OFF_RULES_LINE + "\n")
    return RULES_MAX_CHARS - longest - team_lines - len(heading)


def get_inline_rules(*, is_read_only: bool, has_bridge: bool) -> str:
    """The rules a hook adds to an inline chat: `has_bridge`, this machine's CLI has `probe mcp tools|call`
    (`INLINE_READS`), else it is too old to read Probe inline (`INLINE_READS_OLD_CLI`), as `inline_notice`."""
    head = INLINE_READ_ONLY_RULES_HEAD if is_read_only else INLINE_RULES_HEAD
    reads = INLINE_READS if has_bridge else INLINE_READS_OLD_CLI
    return head + reads + "\n\n" + _PAPERS_AND_PLAN_RULES + "\n" + _PROBE_MESSAGES_RULES + "\n" + _LINKS_AND_FEEDBACK_RULES


def _get_rules_kind(session_id: str, state: "str | None") -> str:
    """Which rules this chat gets, from the one answer to "does a daemon serve it?" (`is_daemon_mode`):
    inline, the daemon's (`probe ask`), or neither (`full`). The daemon question reads the STORED state, as the
    guard's refusals (`_is_daemon_absent`) and the daemon worker (`companion_supervisor.wanted`) do, not the
    hook's default for an undecided chat: a chat with nothing stored has no daemon serving it, so all three agree."""
    if is_inline(session_id, state):
        return "inline_read_only" if state == STATE_READ_ONLY else "inline"
    return "daemon" if is_daemon_mode(session_id) else "full"


def _get_rules_body(kind: str, has_bridge: bool) -> str:
    if kind == "daemon":
        return DAEMON_RULES
    if kind == "full":
        return NO_DAEMON_FULL_RULES
    return get_inline_rules(is_read_only=kind == "inline_read_only", has_bridge=has_bridge)


def make_rules_text(session_id: "str | None" = None, state: "str | None" = None, *, has_bridge: bool = True) -> str:
    """The rules and the team note, as a chat that is on or read gets them; the previews line only for a team
    with previews on (`has_project_previews`), the decisions line only for one with decisions off
    (`has_decisions_off`), in a chat whose agent records (DECISIONS_LINE_KINDS). The rules follow the chat's
    state (`_get_rules_kind`), so an inline or daemonless chat never gets `probe ask`; without a session, the
    daemon's. `has_bridge`: as `get_inline_rules`."""
    return _make_rules_text_for(_get_rules_kind(session_id, state) if session_id else "daemon", has_bridge, state)


def _make_rules_text_for(kind: str, has_bridge: bool, state: "str | None" = None) -> str:
    rules = _get_rules_body(kind, has_bridge) + _get_team_lines(kind, state)
    try:
        note = get_team_note_context_path().read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        note = ""
    if not note:
        return rules.rstrip("\n")
    document = str(get_team_note_document())
    piece = TEAM_NOTE_CONTEXT.format(document=document, note=note)
    if len(note) > get_team_note_room():
        piece = TEAM_NOTE_TOO_LONG.format(document=document)
    return rules + "\n" + piece


def _get_rules_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + RULES_SUFFIX)


def _load_given_rules_state(session_id: str) -> "tuple[int, int | None, str | None]":
    try:
        given = json.loads(_get_rules_path(session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0, None, None
    index = given.get("next") if isinstance(given, dict) else None
    total = given.get("of") if isinstance(given, dict) else None
    kind = given.get("kind") if isinstance(given, dict) else None
    index = index if isinstance(index, int) and not isinstance(index, bool) and index >= 0 else 0
    total = total if isinstance(total, int) and not isinstance(total, bool) else None
    return index, total, kind if isinstance(kind, str) else None


def _load_given_rules(session_id: str) -> "tuple[int, int | None]":
    index, total, _kind = _load_given_rules_state(session_id)
    return index, total


def _get_progress_for_kind(
    index: int, total: "int | None", saved_kind: "str | None", kind: str, *, is_by_hook: bool,
) -> "tuple[int, int | None]":
    """Reset delivery progress whenever the active rules variant changed (e.g. daemon <-> inline)."""
    effective = saved_kind if saved_kind is not None else ("daemon" if is_by_hook else "previews")
    if effective != kind:
        return 0, None
    return index, total


def take_owed_rules(session_id: str, state: "str | None", instruction: "Path | str", *,
                    room: int = RULES_PART_CHARS, is_whole: bool = False,
                    inline_bridge: "Callable[[], bool] | None" = None) -> "str | None":
    """The next part of the rules and the team note this chat's context lacks, marked given; None when none is
    owed (off, or all given) or the part needs more than `room` characters. An agent that keeps the rules in
    its file (no `hook` stamp) is owed only the team's lines (`_get_team_lines`: previews on, decisions off;
    F7: a file cannot say which account a chat runs as). `is_whole`: every part left at once (the switch's answer, which
    no hook cap cuts). `inline_bridge`: asked only when an inline chat is owed a part, does this machine's CLI
    have the read bridge (`get_inline_rules`)? A hook asks the CLI; None is the CLI itself, which has it."""
    if not valid_session_id(session_id) or state in (None, STATE_OFF):
        return None
    is_by_hook = has_hook_stamp(instruction)
    team_lines = "" if is_by_hook else _get_team_lines(_get_rules_kind(session_id, state), state).strip("\n")
    if not is_by_hook and not team_lines:
        return None
    # "previews": the stored kind of the team's lines alone, named before the decisions line joined them.
    kind = _get_rules_kind(session_id, state) if is_by_hook else "previews"
    index, total, saved_kind = _load_given_rules_state(session_id)
    index, total = _get_progress_for_kind(index, total, saved_kind, kind, is_by_hook=is_by_hook)
    if total is not None and index >= total:
        return None
    has_bridge = inline_bridge() if inline_bridge is not None and kind.startswith("inline") else True
    path = _get_rules_path(session_id)
    # Locked: parallel tool calls each run the hook, and two reading part 1 as next would send it twice.
    with _StateLock(session_id, path.with_suffix(RULES_SUFFIX + "-lock")):
        index, _total, saved_kind = _load_given_rules_state(session_id)
        index, _total = _get_progress_for_kind(index, _total, saved_kind, kind, is_by_hook=is_by_hook)
        reserve = len(RULES_LEAD) + len(RULES_PART_OF) + len(RULES_MORE) + 8
        parts = split_parts(
            _make_rules_text_for(kind, has_bridge, state) if is_by_hook else team_lines,
            RULES_PART_CHARS - reserve,
        )
        if index >= len(parts):
            return None
        if is_whole:
            last, part = len(parts), RULES_REST if index else ""
        else:
            last = index + 1
            more = RULES_MORE if last < len(parts) else ""
            part = RULES_PART_OF.format(n=last, of=len(parts), more=more) if len(parts) > 1 else ""
        lead = (RULES_LEAD.format(part=part) if is_by_hook
                else MORE_RULES_LEAD if "\n" in team_lines else ONE_MORE_RULE_LEAD)
        text = lead + "\n\n" + "".join(parts[index:last]).strip("\n")
        if not is_whole and len(text) > room:
            return None
        if not _publish_atomically(path, json.dumps({"next": last, "of": len(parts), "kind": kind}) + "\n"):
            return None
    return text


def reset_given_rules(session_id: str) -> bool:
    """A fresh context, or a move to off: the rules leave this chat's record of what it holds, so the next on
    or read gives them again. True when any part had been given (the off answer then sets them aside)."""
    if not valid_session_id(session_id):
        return False
    index, _total = _load_given_rules(session_id)
    try:
        _get_rules_path(session_id).unlink()
    except OSError:
        pass
    return index > 0
