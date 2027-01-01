USER_CONVERSATION_SESSION_END = "/session_end"
USER_CONVERSATION_SESSION_START = "/session_start"
USER_CONVERSATION_SILENCE_TIMEOUT = "/silence_timeout"
INSPECTOR_SOCKETIO_PATH = "/inspector.io"

# Channel lifecycle markers, not skill commands. The skill id is the marker
# without its leading slash. ``rasa train`` rejects a skill with one of these
# ids, and the ``/<skill_id>`` command does not start a skill from the marker.
RESERVED_SKILL_COMMAND_IDS = frozenset(
    text[1:]
    for text in (
        USER_CONVERSATION_SESSION_START,
        USER_CONVERSATION_SESSION_END,
        USER_CONVERSATION_SILENCE_TIMEOUT,
    )
)
