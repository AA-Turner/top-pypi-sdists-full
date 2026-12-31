# ---------------------------------------------------------------------------
# WHAT NO PERSON TYPED: how a user-role line another sender wrote begins, one list for the chat-log readers
# (`shared/harness/harnesses/*/session_log.py`) and the prompt hook, which every coding agent also runs for a wake-up
# ---------------------------------------------------------------------------

#: How every daemon-reads message the agent receives begins (`mailbox.TEXT_*`), and the line the
#: Probe service queues to wake an idle agent (`service.mail.waker.NUDGE`): never a typed prompt.
PROBE_MESSAGE_PREFIX = "[Probe] "
#: A slash command a person typed, as Claude Code writes it out: no prompt of its own in the log, but typed.
TYPED_COMMAND_PREFIXES = ("<command-name>", "<command-message>")
#: Claude Code's own lines.
CLAUDE_CODE_PREFIXES = (
    "<task-notification>",
    "<local-command",
    "<system-reminder>",
    "Caveat: The messages below were generated",
    "[Request interrupted",
)
#: Codex's own lines.
CODEX_PREFIXES = ("<environment_context>", "<user_instructions>", "# AGENTS.md", "<permissions", "<turn_aborted>")
#: Another agent's message: the line above Claude Code's copy of one, and the tag around it.
PEER_LEAD = "Another Claude session sent a message"
PEER_TAGS = ("cross-session-message", "agent-message")
#: How a message another sender wrote begins (another session's SendMessage, a channel, the daemon itself): never the
#: researcher's, whatever its `origin` says.
SENT_PREFIXES = ("<agent-message", "<channel", PROBE_MESSAGE_PREFIX)
_NOT_TYPED_PREFIXES = (*CLAUDE_CODE_PREFIXES, *CODEX_PREFIXES, *SENT_PREFIXES, PEER_LEAD,
                       *(f"<{tag}" for tag in PEER_TAGS))


def is_typed_prompt(prompt: object) -> bool:
    """Did a person type this prompt, as far as its text says? A typed slash command counts; an empty one does not."""
    return isinstance(prompt, str) and bool(prompt.strip()) and not prompt.lstrip().startswith(_NOT_TYPED_PREFIXES)


