"""A research thread's words and limits. A thread is one open question, problem or idea of a project."""

from __future__ import annotations

from ..compat import StrEnum

MAX_TITLE_CHARS = 160
MAX_DESCRIPTION_CHARS = 1_600
#: What was tried.
MAX_CONTEXT_CHARS = 1_600
MAX_RESULT_CHARS = 500
MAX_COMMENT_CHARS = 1_000
#: As long as `context`: the newest attempt is copied there when a thread is resolved without one.
MAX_ATTEMPT_CHARS = MAX_CONTEXT_CHARS
MAX_KEY_CHARS = 200
#: One link as text: its text form or a pasted Probe address (a comparison of 50 runs is ~2,400).
MAX_LINK_CHARS = 4_000
MAX_LINKS_PER_REQUEST = 20
#: Per thread.
MAX_LINKS = 100
MAX_ASSIGNEES = 20
#: Cards per column in one answer.
PAGE_SIZE = 30
MAX_PAGE_SIZE = 100


class ThreadKind(StrEnum):
    QUESTION = "question"
    PROBLEM = "problem"
    IDEA = "idea"


class ThreadStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


#: The columns, in the order a list answers them and `neighbors` walks them.
STATUS_ORDER = (ThreadStatus.OPEN, ThreadStatus.IN_PROGRESS, ThreadStatus.RESOLVED)


class ThreadOwner(StrEnum):
    """The `assignee` filter's own words; anything else in it names a person."""

    ALL = "all"
    MINE = "mine"
    UNASSIGNED = "unassigned"


class ThreadOrder(StrEnum):
    RANK = "rank"  # as people arranged the column
    RECENT = "recent"  # last activity first


class ThreadSurface(StrEnum):
    """Where a write came from, as the client reported it."""

    DASHBOARD = "dashboard"
    CLI = "cli"
    SDK = "sdk"
    MCP = "mcp"
    ASSISTANT = "assistant"
    API = "api"
    UNKNOWN = "unknown"


class ThreadEventType(StrEnum):
    """One row of a thread's history, as served."""

    CREATED = "created"
    CHANGED = "changed"
    RESOLVED = "resolved"
    REOPENED = "reopened"
    ATTEMPT = "attempt"
    COMMENT = "comment"


class ThreadErrorCode(StrEnum):
    """`detail.code` of a refusal. What to do about each: CONTRACT.md "Research threads"."""

    THREADS_OFF = "threads_off"
    PERSON_REQUIRED = "thread_person_required"
    NOT_FOUND = "thread_not_found"
    DELETED = "thread_deleted"
    VERSION_CONFLICT = "thread_version_conflict"
    KEY_REUSED = "thread_key_reused"
    INCOMPLETE = "thread_incomplete"
    ORDER = "thread_order"
    ASSIGNEE = "thread_assignee"
    LINK = "thread_link"
    LIMIT = "thread_limit"
