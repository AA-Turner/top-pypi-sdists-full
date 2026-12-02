"""Emission of GitHub Actions workflow-command annotations.

A workflow command is recognized only when the line *starts* with ``::``, so an
annotation cannot travel through ``logging``: every CLI here configures a
``"%(levelname)s: %(message)s"`` format, and the ``WARNING: `` prefix demotes the
command to plain log text that never reaches the Checks UI. Annotations are
therefore printed bare, the way the workflow steps themselves ``echo`` them.

Writes go to stderr, which GitHub scans alongside stdout and which keeps
annotations out of any stdout a caller parses.

That same line-start rule turns any interpolated untrusted text into an
injection vector: a Jira summary or story title carrying an embedded newline
starts a second line, so whoever can name an issue in the bound project could
spoof an ``::error::`` into the run. Line breaks are flattened before the write —
one call emits exactly one line, hence exactly one annotation.
"""

from __future__ import annotations

import re
import sys

__all__ = ["emit_annotation", "flatten_lines"]

# Every character a consumer might treat as ending the line. GitHub's escape for
# a newline *within* an annotation is ``%0A``, so a genuinely multi-line message
# encodes it rather than writing a raw break.
_LINE_BREAKS = re.compile(r"[\r\n\v\f\x1c-\x1e\u0085\u2028\u2029]+")


def flatten_lines(text: str) -> str:
    """Collapse every line break in *text* to a space, keeping it one line.

    Apply at the point untrusted text enters a diagnostic, so a second line can
    never be forged — in a log record as much as in an annotation, since the log
    format prefixes only the first line.
    """
    return _LINE_BREAKS.sub(" ", text)


def emit_annotation(message: str) -> None:
    """Write *message* — a full ``::<command>::`` line — as a bare annotation."""
    print(flatten_lines(message), file=sys.stderr, flush=True)
