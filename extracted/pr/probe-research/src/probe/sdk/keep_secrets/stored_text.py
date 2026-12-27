"""Text the server reads against something else: the text it already holds, or a plan file's own digest."""

from __future__ import annotations

import re

#: The writes that replace a text the server holds (`app/core/security/stored_text.py` lists them on its side).
_PATHS = re.compile(
    r"/v1/(?:runs/[^/]+|experiments/[^/]+|projects/[^/]+(?:/experiments/[^/]+)?)(?:/sub-notes|/summary|/plan)?/?"
    r"|/v1/sub-notes/[^/]+/?"
)
_TEAM_NOTE = re.compile(r"/v1/team-note(?:/sync|/apply/(?:paragraph|span))?/?")
_FIELDS = frozenset({
    "name", "description", "question", "notes", "document", "body", "conclusion", "outcome_reason", "markdown", "html",
    "group", "expected_group",
    "expected_name", "expected_document", "expected_description",
})
_TEAM_FIELDS = frozenset({"body", "text", "old_text", "new_text"})


def get_compared_fields(method: str, path: str) -> frozenset[str]:
    """The top-level fields of this write that the server compares. Something hidden in one before it is sent no longer
    matches: kept text would be lost, an edit could change another line, and a plan be refused."""
    bare = path.split("?", 1)[0]
    # Not `/v1/sql`: Postgres logs a query it rejects, so a token in one is hidden before it is sent.
    if method.upper() in {"PATCH", "PUT"} and _PATHS.fullmatch(bare):
        return _FIELDS
    if method.upper() in {"POST", "PUT"} and _TEAM_NOTE.fullmatch(bare):
        return _TEAM_FIELDS
    return frozenset()
