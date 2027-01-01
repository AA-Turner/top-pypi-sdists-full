"""Native CLI event parsing."""

import json
from collections.abc import Iterator
from typing import BinaryIO

from agent_server.types.errors import HarnessTransportError


def reply_events(
    output: BinaryIO, source: str, *, error_type: type[Exception] = HarnessTransportError,
) -> Iterator[dict]:
    """Ignore non-event startup diagnostics, but fail on damaged JSON objects."""
    for line in output:
        try:
            event = json.loads(line)
        except ValueError as exc:
            if line.lstrip().startswith(b"{"):
                raise error_type(f"{source} returned malformed JSON output") from exc
            continue
        if isinstance(event, dict):
            yield event
