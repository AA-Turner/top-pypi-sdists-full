# ---------------------------------------------------------------------------
# Rendering: `  ● <state words> | <title> | <note>` (Richard 2026-11-07; no `Probe |` prefix, 11-08). Off is
# `  ● off` alone with a red dot (11-08); a failure line is `  ● <failure>` with a red dot (the failure names Probe).
# One line, bounded by MAX_SEGMENT_CHARS terminal columns.
# ---------------------------------------------------------------------------


class Reader(enum.Enum):
    """Who reads and records for a chat right now: the daemon, or the agent itself (inline)."""

    DAEMON = "daemon"
    INLINE = "inline"


def _paint(text: str, code: str, should_paint: bool) -> str:
    """`text` in `code`, closed at once. The ONLY place the renderer emits an SGR."""
    return code + text + _RESET if should_paint else text


#: Characters that never start a cluster of their own: combining marks, ZWJ, the emoji variation selector and the
#: skin-tone modifiers attach to the character before them. ZWJ and VS16 are `_TITLE_ALLOWED_CF` (marker.py).
_JOINERS = _TITLE_ALLOWED_CF
_ZWJ = "\u200d"
_VS16 = "\ufe0f"


def _is_joined_to_previous(ch: str, previous: str) -> bool:
    if ch in _JOINERS or previous == _ZWJ or unicodedata.category(ch) in ("Mn", "Me"):
        return True
    return 0x1F3FB <= ord(ch) <= 0x1F3FF  # skin-tone modifier


def _is_regional(ch: str) -> bool:
    return 0x1F1E6 <= ord(ch) <= 0x1F1FF


def _split_clusters(text: str) -> "list[str]":
    """`text` cut into visible characters: a base and what joins it, or a flag's two regional indicators."""
    out: "list[str]" = []
    for ch in text:
        if out and (_is_joined_to_previous(ch, out[-1][-1])
                    or (_is_regional(ch) and len(out[-1]) == 1 and _is_regional(out[-1]))):
            out[-1] += ch
        else:
            out.append(ch)
    return out


def _get_cluster_width(cluster: str) -> int:
    """Terminal columns for one visible character. When unsure it counts more, never fewer: a ZWJ sequence counts
    each emoji in it (terminals that do not join them draw them all)."""
    width = 0
    for ch in cluster:
        if ch in _JOINERS or unicodedata.category(ch) in ("Mn", "Me", "Cf") or 0x1F3FB <= ord(ch) <= 0x1F3FF:
            continue
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return max(width, 2) if _VS16 in cluster else width


def get_text_width(text: str) -> int:
    """Terminal columns `text` takes (status-line text: no control characters)."""
    return sum(_get_cluster_width(c) for c in _split_clusters(text))


def _elide(text: str, limit: int = MAX_TITLE_CHARS) -> str:
    """`text` cut to `limit` columns with an ellipsis, only between visible characters."""
    if get_text_width(text) <= limit:
        return text
    kept, width = "", 0
    for cluster in _split_clusters(text):
        step = _get_cluster_width(cluster)
        if width + step + 1 > limit:
            break
        kept, width = kept + cluster, width + step
    return kept + _ELLIPSIS


def get_state_words(session_state: "str | None", reader: Reader, *, is_manual: bool = False) -> str:
    """The state as the status line says it: `on`, `on (inline)`, `read (daemon)`, `read (inline)`, or `off`.
    The daemon recording is the plain `on`, with no `(daemon)` (Richard, 2026-11-23). `is_manual` (the person sets
    this chat's switch, not the agent) puts the manual tag in parentheses (`on (manual)`, `on (inline, manual)`,
    `off (manual)`); an auto chat has no tag (Richard, 2026-11-08). A word this copy does not know raises, so a
    newer CLI's state renders as `status unavailable`, never as a guess."""
    if session_state == STATE_OFF:
        return "off (manual)" if is_manual else "off"
    if session_state in (STATE_DAEMON, STATE_FULL):
        who = "" if session_state == STATE_DAEMON and reader is Reader.DAEMON else "inline"
        level = "on"
    elif session_state == STATE_READ_ONLY:
        who, level = reader.value, "read"
    else:
        raise ValueError(f"unknown session_state {session_state!r}")
    tags = ", ".join(tag for tag in (who, "manual" if is_manual else "") if tag)
    return f"{level} ({tags})" if tags else level


def _get_reader(session_state: str, is_daemon: bool, is_inline: bool) -> Reader:
    if is_inline:
        return Reader.INLINE
    if session_state == STATE_DAEMON or (session_state == STATE_READ_ONLY and is_daemon):
        return Reader.DAEMON
    return Reader.INLINE


def _get_line_title(state: "dict | None") -> str:
    """The line's title: the project's title, else its slug, else nothing. A `|` is drawn as `/`."""
    if not isinstance(state, dict):
        return ""
    for key in ("project_title", "project"):
        value = state.get(key)
        if is_printable_title(value):
            return value.replace("|", "/")
    return ""


def _pick_note(*, recording: bool, reader: Reader, session_state: str, reason: str, daemon_live: bool,
               lowered: str) -> "tuple[str, str]":
    """`(note, its reason)`: the one note the line carries, most serious first. Read chats show only a lowering. Chats
    stopped by that lowering (Runs only, a sign-out) name it: nothing failed."""
    words = lowered[len(STATUS_PREFIX):] if lowered.startswith(STATUS_PREFIX) else lowered
    words = _elide(words.replace("\n", " "), _MAX_LOWERED_CHARS) if words else ""
    if not recording:
        return (words, "") if words else ("", "")
    if reason == _STOPPED_REASON and words:
        return words, ""
    if reason:
        return NOTE_TRANSCRIPT_NOT_RECORDED, reason
    if session_state == STATE_DAEMON and reader is Reader.DAEMON and not daemon_live:
        return NOTE_DAEMON_NOT_RECORDING, ""
    return words, ""


def _fit_fields(words: str, hue: str, title: str, note: str, reason: str, should_paint: bool, ceiling: int) -> str:
    """Lay the fields out under `ceiling` columns: the title yields first (cut, then dropped below
    `_MIN_TITLE_CHARS`), the note last. The capture reason rides on the note only when no title shows."""
    head = _INDENT + _paint(_DOT, hue, should_paint) + " " + words
    head_width = len(_INDENT) + _GLYPH_WIDTH + len(words)
    note_room = ceiling - head_width - len(STATUS_DIVIDER)
    if note:
        note = _elide(note, note_room)
    note_width = len(STATUS_DIVIDER) + get_text_width(note) if note else 0
    if title:
        room = min(ceiling - head_width - note_width - len(STATUS_DIVIDER), MAX_TITLE_CHARS)
        title = _elide(title, room) if room >= _MIN_TITLE_CHARS else ""
    if note and reason and not title:
        note = _elide(note + ": " + reason.replace("\n", " "), note_room)
    line = head + (STATUS_DIVIDER + title if title else "")
    return line + (STATUS_DIVIDER + _paint(note, _YELLOW, should_paint) if note else "")


def render(
    state: dict | None,
    *,
    configured: bool,
    tracking: bool,
    live: bool = False,
    color: bool = True,
    session_state: "str | None" = None,
    daemon_live: bool = False,
    daemon: bool = False,
    inline: bool = False,
    lowered: str = "",
    is_manual: bool = False,
) -> str:
    """The status-line segment, or `""` when Probe is not set up. An off chat draws `● off` alone with a red dot: no
    title and no note, not even the agent's lowering (Richard, 2026-11-08).

    `daemon_live`: the daemon holds a live lease or is still starting (the caller decides; `is_worker_starting`).
    `daemon`: the daemon reads for this chat now (`is_daemon_mode`); `inline` (`is_inline`) wins over it.
    `lowered`: a machine-wide lowering the agent made (`get_lowered_status_word`), shown as the note.
    `is_manual`: the person sets this chat's switch (not `is_auto_chat`), so the words say `manual`.
    `live` is accepted for older callers and ignored: a running run is not a problem, so it has no note.
    """
    if not configured:
        return ""
    if session_state is None:  # a caller from before the five states
        session_state = STATE_FULL if tracking else STATE_READ_ONLY
    if session_state == STATE_OFF:
        words = get_state_words(STATE_OFF, Reader.INLINE, is_manual=is_manual)
        return _fit_fields(words, _RED, "", "", "", color, MAX_SEGMENT_CHARS)
    recording = tracking and session_state != STATE_READ_ONLY
    shown = session_state if recording else STATE_READ_ONLY
    reader = _get_reader(shown, daemon, inline)
    words = get_state_words(shown, reader, is_manual=is_manual)
    note, reason = _pick_note(recording=recording, reader=reader, session_state=shown,
                              reason=_capture_reason(state), daemon_live=daemon_live, lowered=lowered)
    ceiling = MAX_SEGMENT_CHARS + (len(", manual") if is_manual else 0)
    return _fit_fields(words, _GREEN if recording else _YELLOW, _get_line_title(state), note, reason, color, ceiling)


def render_failure(note: str, *, should_paint: bool = True) -> str:
    """A line for Probe itself being broken: `  ● <note>` with a red dot, the status alone (the note names Probe)."""
    return (_INDENT + _paint(_DOT, _RED, should_paint) + " "
            + note.replace("\n", " "))


def render_signed_out(*, should_paint: bool = True) -> str:
    """The line where nothing is signed in because the agent signed the person out (PR B)."""
    return render_failure(NOTE_SIGNED_OUT, should_paint=should_paint)


def render_sign_in_here(*, should_paint: bool = True) -> str:
    """The line where this computer has no key of its own, only another computer's (F1 D24)."""
    return render_failure(NOTE_SIGN_IN_HERE, should_paint=should_paint)


def get_lowered_status_word(config: "dict | None" = None) -> str:
    """The newest machine-wide lowering's status words (`load_lowered_now`), else ""."""
    for entry in load_lowered_now(config):
        if entry["scope"] != SCOPE_SIGN_IN and entry.get("status"):
            return entry["status"]
    return ""


# ---------------------------------------------------------------------------
# WHOSE LINE IT IS, AND AN OFF CHAT'S LINE. Shared by the service's renderer (`service/jobs/statusline_render.py`) and
# the status-line command, which draws an off chat itself when no service answers (`hooks/statusline.py` OffChat).
# `agents`: the captured agents as `(id, session variable)`, in the registry's order (this file reads no registry).
# ---------------------------------------------------------------------------

#: What a status-line command hands over (`hooks/statusline.py` RENDER_ENV holds the same): Kimi's footer switch and
#: prefix, the agent a Probe-written chain names (`foundation.status_line_env.AGENT_ENV`), and the config file it reads.
LINE_KIMI_ENV = "KIMI_CODE_STATUS_LINE"
LINE_PREFIX_ENV = "PROBE_SL_PREFIX"
LINE_AGENT_ENV = "PROBE_STATUS_LINE"
LINE_CONFIG_ENV = "PROBE_CONFIG_PATH"
#: The agents whose status lines run the command unnamed: Claude Code's `statusLine`, Kimi's footer.
LINE_CLAUDE_AGENT = "claude_code"  # harness-literal-ok: the status line is a Claude Code feature
LINE_KIMI_AGENT = "kimi_code"  # harness-literal-ok: Kimi Code's footer runs the same command
#: A config file a caller names past this size is not read.
MAX_LINE_CONFIG_BYTES = 1 << 20


def is_kimi_line(env) -> bool:
    """Kimi Code sets this on its status-line command's environment."""
    return env.get(LINE_KIMI_ENV) == "1"


def get_line_agent(env, agents) -> str:
    """Whose status line this is: the captured agent a Probe-written command names (LINE_AGENT_ENV),
    else Kimi's footer or Claude Code's `statusLine`."""
    named = env.get(LINE_AGENT_ENV) or ""
    if named and any(named == agent for agent, _session_env in agents):
        return named
    return LINE_KIMI_AGENT if is_kimi_line(env) else LINE_CLAUDE_AGENT


def _get_uuid_tail(value: str) -> str:
    """The UUID a harness id ends with (Kimi's `session_<uuid>`): Probe keys every session by it."""
    tail = value[-36:]
    if len(tail) == 36 and tail.count("-") == 4 and all(c in "0123456789abcdefABCDEF-" for c in tail):
        return tail.lower()
    return value


def get_line_session_id(payload, env, agent: str, agents) -> str:
    """The session this status line belongs to: the payload's `session_id`, Kimi's `sessionId` (empty before its first
    message), the transcript's file name, then, for a stdin a chain drained, the agent's own variable. Never another
    agent's: it names another chat (the one this agent was started from)."""
    session_id = payload.get("session_id")
    if isinstance(session_id, str) and session_id:
        return session_id
    if "sessionId" in payload:
        kimi_session = payload.get("sessionId")
        return _get_uuid_tail(kimi_session) if isinstance(kimi_session, str) and kimi_session else ""
    transcript = payload.get("transcript_path")
    if isinstance(transcript, str) and transcript:
        stem = os.path.splitext(os.path.basename(transcript))[0]
        if stem:
            return stem
    own = dict(agents).get(agent)
    return env.get(own) or "" if own else ""


def load_line_config(env) -> "tuple[dict, str | None]":
    """`(config, problem)`: the caller's Probe config (its LINE_CONFIG_ENV when it names an absolute file, a regular
    one, at most MAX_LINE_CONFIG_BYTES), else this process's default one. A missing file is `({}, None)`: not set up.
    The default file that exists but cannot be read or parsed is `({}, "<path>: <ExceptionType>")`: broken, which the
    line must never show as "not set up". A caller-named file reads `({}, None)` either way: a fenced caller may name
    any path, and the answer must not tell it which paths outside its fence exist."""
    named = env.get(LINE_CONFIG_ENV) or ""
    is_named = os.path.isabs(named)
    path = Path(named) if is_named else config_path()
    try:
        data = json.loads(_read_config_text(path, require_regular=is_named, max_bytes=MAX_LINE_CONFIG_BYTES))
    except FileNotFoundError:
        return {}, None
    except (OSError, ValueError) as exc:
        return {}, None if is_named else f"{path}: {type(exc).__name__}"
    if not isinstance(data, dict):
        return {}, None if is_named else f"{path}: not an object"
    return data, None


def is_stored_state_unknown(session_id: str) -> bool:
    """The chat's decision is there and cannot be told: a `.state` word this copy does not know (a newer CLI's), or a
    file that is there and does not read. It must read as unknown, not as the default `session_state` falls back to
    (off on an auto computer, of a chat that may be recorded)."""
    if not valid_session_id(session_id):  # the id comes from the caller: never a path outside sessions/
        return False
    for path in (state_path(session_id), tracking_signal_path(session_id)):  # the older file, only with no newer one
        try:
            raw = path.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            return True
        if raw:
            return path == state_path(session_id) and normalize_state(raw) is None
    return False


def render_sign_in(config: dict, env, *, should_paint: bool = True) -> "str | None":
    """The line of a computer with no key for the caller, said before any chat's state: only another computer's key is
    saved here (a shared or copied home, F1 D24), the agent signed the person out (fixes-1107b PR B), or "": Probe is
    not set up. None: the caller is signed in."""
    if not (env.get("PROBE_TOKEN") or env.get("PROBE_MCP_TOKEN")) and is_signed_in_elsewhere(config):
        return render_sign_in_here(should_paint=should_paint)
    if configured(config, environ=env):
        return None
    is_signed_out = any(entry["scope"] == SCOPE_SIGN_IN for entry in load_lowered_now(config))
    return render_signed_out(should_paint=should_paint) if is_signed_out else ""


def render_off_chat(session_id: str, config: dict, env, *, should_paint: bool = True) -> "str | None":
    """The segment of a chat Probe is off for, from this computer's files alone: its switch says off, or nobody has
    decided and new chats start off. None for any other chat, and for a state this copy does not know. `session_id`:
    "" before the chat has one (Kimi's first draws): the default decides. `env`: the chat's own environment, which its
    SessionStart seeds the switch from."""
    if is_stored_state_unknown(session_id):
        return None
    state = session_state(session_id)
    if state is None:
        state, _source = resolve_state_default(None, config, environ=env)
    if state != STATE_OFF:
        return None
    is_auto = is_auto_chat(session_id, config) if session_id else is_auto_machine(config)
    return render(None, configured=True, tracking=False, color=should_paint, session_state=state, is_manual=not is_auto)


def make_kimi_line(payload, env, segment: str) -> str:
    """Kimi's footer line 1, which its command replaces: the researcher's own first line when the
    chain hands one over (LINE_PREFIX_ENV), else Kimi's `model  ~/cwd  branch`, then the segment."""
    prefix = (env.get(LINE_PREFIX_ENV) or "").strip()
    if not prefix:
        parts = []
        model = payload.get("model")
        if isinstance(model, str) and model:
            parts.append(model)
        cwd = payload.get("cwd")
        if isinstance(cwd, str) and cwd:
            home = env.get("HOME") or os.path.expanduser("~")
            parts.append("~" + cwd[len(home):] if home and (cwd == home or cwd.startswith(home + os.sep)) else cwd)
        branch = payload.get("gitBranch")
        if isinstance(branch, str) and branch:
            parts.append(branch)
        prefix = "  ".join(parts)
    return "  ".join(part for part in (prefix, segment) if part)
