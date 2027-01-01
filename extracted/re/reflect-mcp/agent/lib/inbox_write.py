# <!-- @scry.entry
# id: code.inbox-write~10af183a
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:runtime", "runtime", "topic:inbox", "inbox", "atomic-write",
#        "part-written-message"]
# summary: >
#   The one way an inbox message file is written: to a temporary file in the
#   same folder, then renamed to its final name. A write cut part way (full
#   disk, killed process) leaves no message. Used by send_to_track,
#   interrupt_track and the customer chat adapter. Also: write_message_file,
#   atomic inbox write, temp file rename, half-written message.
# rationale: >
#   A plain write that is cut can leave a whole frontmatter block and part of
#   the body; inbox_ready counts that as finished and a wake acts on a
#   directive with its end missing, while the sender saw an exception.
# applies: >
#   writing a message file into an inbox folder, adding a new sender
# seeded_questions:
#   - "How do I write an inbox message from code?"
#   - "atomic write of an inbox message"
# depends_on: ["lesson.inbox-message-one-atomic-write-never-create-then-fill~99ca7306"]
# @scry.entry.end -->
"""Write an inbox message so that it is there whole or not at all."""
from __future__ import annotations

import contextlib
import os
import secrets
from pathlib import Path


def write_message_file(
    path: Path, text: str, *, encoding: str | None = None
) -> None:
    """Write `text` to `path` through a temporary file and a rename.

    The temporary name starts with a dot and ends in `.tmp`, so no reader
    of an inbox takes it for a message. It is unique per call: two writers
    of one name never share it. A failure removes it, where that is
    possible, and is raised to the caller.
    """
    tmp = path.with_name(
        f".{path.name}.{os.getpid()}-{secrets.token_hex(4)}.tmp"
    )
    try:
        tmp.write_text(text, encoding=encoding)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            tmp.unlink()
        raise
