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
    "as a `[Probe]` message. Can't go on without it? `--wait` may print an early, partial answer first; `--full` "
    "waits for the whole one: use it before anything costly to undo, like a GPU job. Give either a long timeout.\n"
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
#: Instructions for whoever looks up prior work: the reader or the inline agent.
PRIOR_WORK_RULE = (
    "Look up only missing team ML facts. At start, switch or resume: `probe thread list --project <slug>`. Cite attempts, answers and ongoing "
    "work by thread number. Recheck on changes. Flag failed reads.\n"
)
WHY_RULE = (
    "For why, search decisions and transcripts together: `probe decision list --about experiment:<ref>|run:<ref>` "
    "or `--since <day> --until <next day>`.\n"
)
PLAN_REVIEW_RULE = (
    "Before writing code for ML research - reproducing a paper, building on a paper's or repo's code, a new "
    "method or experiment - run the `plan-research-review` skill, unless an approved plan covers it.\n"
)
#: Nobody reads a note before it goes, so the rule itself keeps the person's work out of it.
FEEDBACK_RULE = (
    "when Probe gets in your way, send what happened and what would help without asking. "
    "Never user data: code, chats, results, names or paths."
)
FEEDBACK_COMMAND = '`probe feedback send "<text>" --summary "<5-10 words>"` - ' + FEEDBACK_RULE
DOCTOR_RULE = (
    "`probe doctor --send` when Probe breaks or its daemon stays down (not a wrong option or a restart it recovers "
    "from), once per problem. Cite id in feedback."
)
_PAPERS_AND_PLAN_RULES = (
    "### PAPERS:\n"
    "\n"
    "`probe paper find \"<question as a sentence>\"` - before web search. `--mode read "
    "--paper-id arxiv:<id> --query \"<question>\"` finds passages in one paper.\n"
    "\n"
    "### PLAN FIRST:\n\n" + PLAN_REVIEW_RULE
)
_NO_NATIVE_MCP = "No native MCP here.\n"
#: The feedback and doctor lines of every rules text, and what stands there while the person turned agent feedback off
#: (agent-feedback-setting D8): an agent is not told to send what would be refused.
FEEDBACK_SECTION = "### FEEDBACK:\n\n" + FEEDBACK_COMMAND + "\n\n" + DOCTOR_RULE + " " + _NO_NATIVE_MCP
NO_FEEDBACK_SECTION = _NO_NATIVE_MCP
_LINKS_AND_FEEDBACK_RULES = "### LINKS:\n\n" + LINKS_RULE + "\n" + FEEDBACK_SECTION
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
INLINE_RULES_HEAD = "### INLINE MODE:\n\n`on (inline)`: use skills and CLI. `probe ask` is unavailable. "
INLINE_READ_ONLY_RULES_HEAD = "### INLINE MODE:\n\n`read only (inline)`: record nothing new. `probe ask` is unavailable. "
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


def get_team_note_room() -> int:
    """Characters the note may take beside the longest rules and its heading, so its health (`team_note.render`)
    agrees with chats."""
    heading = "\n" + TEAM_NOTE_CONTEXT.format(document=get_team_note_document(), note="")
    longest = max(len(DAEMON_RULES), len(NO_DAEMON_FULL_RULES), *(
        len(get_inline_rules(is_read_only=is_read_only, has_bridge=has_bridge))
        for is_read_only in (False, True) for has_bridge in (False, True)))
    return RULES_MAX_CHARS - longest - len(heading)


def get_inline_rules(*, is_read_only: bool, has_bridge: bool) -> str:
    """The rules a hook adds to an inline chat: `has_bridge`, this machine's CLI has `probe mcp tools|call`
    (`INLINE_READS`), else it is too old to read Probe inline (`INLINE_READS_OLD_CLI`), as `inline_notice`."""
    head = INLINE_READ_ONLY_RULES_HEAD if is_read_only else INLINE_RULES_HEAD
    reads = INLINE_READS if has_bridge else INLINE_READS_OLD_CLI
    return (head + reads + "\n\n" + PRIOR_WORK_RULE + WHY_RULE + "\n" + _PAPERS_AND_PLAN_RULES
            + "\n" + _PROBE_MESSAGES_RULES + "\n" + _LINKS_AND_FEEDBACK_RULES)


def get_seat_rules(*, has_bridge: bool) -> str:
    """The rules a hook adds while this computer's login is a read-only person's (`load_read_only_seat`)."""
    message = load_read_only_seat() or ""
    reads = INLINE_READS if has_bridge else INLINE_READS_OLD_CLI
    return ("### READ-ONLY SEAT:\n\n" + SEAT_AGENT_LINE.format(message=message) + " " + reads + "\n\n"
            + PRIOR_WORK_RULE + "\n" + _PROBE_MESSAGES_RULES + "\n" + _LINKS_AND_FEEDBACK_RULES)


def _get_rules_kind(session_id: str, state: "str | None") -> str:
    """Which rules this chat gets, from the one answer to "does a daemon serve it?" (`is_daemon_mode`):
    inline, the daemon's (`probe ask`), or neither (`full`); a read-only seat's own first. The daemon question reads the STORED state, as the
    guard's refusals (`check_command`) and the daemon worker (`companion_supervisor.wanted`) do, not the
    hook's default for an undecided chat: a chat with nothing stored has no daemon serving it, so all three agree."""
    if is_read_only_seat():
        return "inline_seat"
    if is_inline(session_id, state):
        return "inline_read_only" if state == STATE_READ_ONLY else "inline"
    return "daemon" if is_daemon_mode(session_id) else "full"


def _get_rules_body(kind: str, has_bridge: bool) -> str:
    """The rules for `kind`, with no feedback lines where this caller's config turned agent feedback off."""
    rules = _get_rules_for_kind(kind, has_bridge)
    return rules.replace(FEEDBACK_SECTION, NO_FEEDBACK_SECTION, 1) if is_agent_feedback_off() else rules


def _get_rules_for_kind(kind: str, has_bridge: bool) -> str:
    if kind == "daemon":
        return DAEMON_RULES
    if kind == "full":
        return NO_DAEMON_FULL_RULES
    if kind == "inline_seat":
        return get_seat_rules(has_bridge=has_bridge)
    return get_inline_rules(is_read_only=kind == "inline_read_only", has_bridge=has_bridge)


def make_rules_text(session_id: "str | None" = None, state: "str | None" = None, *, has_bridge: bool = True) -> str:
    """The rules and the team note, as a chat that is on or read gets them. The rules follow the chat's
    state (`_get_rules_kind`), so an inline or daemonless chat never gets `probe ask`; without a session, the
    daemon's. `has_bridge`: as `get_inline_rules`."""
    return _make_rules_text_for(_get_rules_kind(session_id, state) if session_id else "daemon", has_bridge)


def _make_rules_text_for(kind: str, has_bridge: bool) -> str:
    rules = _get_rules_body(kind, has_bridge)
    note = _load_team_note()
    if not note:
        return rules.rstrip("\n")
    document = str(get_team_note_document())
    piece = TEAM_NOTE_CONTEXT.format(document=document, note=note)
    if len(note) > get_team_note_room():
        piece = TEAM_NOTE_TOO_LONG.format(document=document)
    return rules + "\n" + piece


def _load_team_note() -> str:
    """The team note the rules end with; "" when there is none or it can't be read."""
    try:
        return get_team_note_context_path().read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return ""


def _get_rules_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + RULES_SUFFIX)


def _load_given_rules_state(session_id: str) -> dict:
    """`<sid>.rules`, each field checked: `next` (0), `of`, `kind`; `digest`, the text the parts were cut from
    (`_get_text_digest`); `bridge`, the `has_bridge` they were cut with. Absent or unreadable: None."""
    try:
        given = json.loads(_get_rules_path(session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        given = {}
    given = given if isinstance(given, dict) else {}
    index, total = given.get("next"), given.get("of")
    return {
        "next": index if isinstance(index, int) and not isinstance(index, bool) and index >= 0 else 0,
        "of": total if isinstance(total, int) and not isinstance(total, bool) else None,
        "kind": given.get("kind") if isinstance(given.get("kind"), str) else None,
        "digest": given.get("digest") if isinstance(given.get("digest"), str) else None,
        "bridge": given.get("bridge") if isinstance(given.get("bridge"), bool) else None,
    }


def _load_given_rules(session_id: str) -> "tuple[int, int | None]":
    given = _load_given_rules_state(session_id)
    return given["next"], given["of"]


def _get_text_digest(text: str) -> str:
    """A short name for the text a delivery's parts are cut from; any str, lone surrogates too."""
    import hashlib  # noqa: PLC0415 -- off the status line's path

    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:16]


def _get_progress_for_kind(
    index: int, total: "int | None", saved_kind: "str | None", kind: str,
) -> "tuple[int, int | None]":
    """Reset delivery progress whenever the active rules variant changed (e.g. daemon <-> inline): a part index counts
    only in the text it was cut from. A record with no kind is an older CLI's daemon rules; one marked with a team
    switch's line (`inline+decisions-off`, CLIs up to 0.1021.0) is another text, so its chat gets these rules once."""
    if (saved_kind if saved_kind is not None else "daemon") != kind:
        return 0, None
    return index, total


def take_owed_rules(session_id: str, state: "str | None", instruction: "Path | str", *,
                    room: int = RULES_PART_CHARS, is_whole: bool = False,
                    inline_bridge: "Callable[[], bool] | None" = None) -> "str | None":
    """The next part of the rules and the team note this chat's context lacks, marked given; None when none is
    owed (off, all given, or an agent that keeps the rules in its file: no `hook` stamp) or the part needs more than
    `room` characters. `is_whole`: every part left at once (the switch's answer, which
    no hook cap cuts). `inline_bridge`: asked only when an inline chat is owed a part, does this machine's CLI
    have the read bridge (`get_inline_rules`)? A hook asks the CLI; None is the CLI itself, which has it."""
    if not valid_session_id(session_id) or state in (None, STATE_OFF) or not has_hook_stamp(instruction):
        return None
    kind = _get_rules_kind(session_id, state)
    given = _load_given_rules_state(session_id)
    index, total = _get_progress_for_kind(given["next"], given["of"], given["kind"], kind)
    if total is not None and index >= total:
        return None
    is_mid_delivery = 0 < index < (total or 0) and given["bridge"] is not None
    if is_mid_delivery:  # the parts left are cut as the first were: a flapping CLI check never re-cuts them
        has_bridge = given["bridge"]
    else:
        has_bridge = inline_bridge() if inline_bridge is not None and kind.startswith("inline") else True
    path = _get_rules_path(session_id)
    # Locked: parallel tool calls each run the hook, and two reading part 1 as next would send it twice.
    with _StateLock(session_id, path.with_suffix(RULES_SUFFIX + "-lock")):
        # Again under the lock: another hook may have delivered since the look above.
        given = _load_given_rules_state(session_id)
        index, _total = _get_progress_for_kind(given["next"], given["of"], given["kind"], kind)
        reserve = len(RULES_LEAD) + len(RULES_PART_OF) + len(RULES_MORE) + 8
        whole_text = _make_rules_text_for(kind, has_bridge)
        parts = split_parts(whole_text, RULES_PART_CHARS - reserve)
        # A part index counts only in the text it was cut from: an edit mid-delivery (the team note at the end)
        # starts over, so nothing is skipped.
        text_digest = _get_text_digest(whole_text)
        if 0 < index < (_total or 0) and given["digest"] not in (None, text_digest):
            index = 0
        if index >= len(parts):
            return None
        if is_whole:
            last, part = len(parts), RULES_REST if index else ""
        else:
            last = index + 1
            more = RULES_MORE if last < len(parts) else ""
            part = RULES_PART_OF.format(n=last, of=len(parts), more=more) if len(parts) > 1 else ""
        text = RULES_LEAD.format(part=part) + "\n\n" + "".join(parts[index:last]).strip("\n")
        if not is_whole and len(text) > room:
            return None
        record = {"next": last, "of": len(parts), "kind": kind, "digest": text_digest, "bridge": has_bridge}
        if not _publish_atomically(path, json.dumps(record) + "\n"):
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
