"""Rendering helpers shared by the remote objects and the ``flyte`` CLI commands.

Nothing here imports ``flyteplugins.union.remote``: the CLI modules import these
at module top, and every plugin command is loaded on any ``flyte`` invocation.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flyteidl2.core import tasks_pb2

if TYPE_CHECKING:
    from google.protobuf.timestamp_pb2 import Timestamp


def format_timestamp(ts: Timestamp) -> str:
    """UTC ``YYYY-MM-DD HH:MM:SS``, or "" when the field is unset."""
    if not ts.seconds and not ts.nanos:
        return ""
    return ts.ToDatetime().strftime("%Y-%m-%d %H:%M:%S")


def format_resource_entries(entries) -> str:
    """``[ResourceEntry(CPU, "2"), ResourceEntry(MEMORY, "4Gi")]`` -> ``cpu=2, memory=4Gi``."""
    return ", ".join(
        f"{tasks_pb2.Resources.ResourceName.Name(e.name).lower()}={e.value}"
        for e in entries
        if e.name != tasks_pb2.Resources.ResourceName.UNKNOWN
    )


def rows_for_format(items: list, output_format: str) -> list:
    """What to hand ``flyte.cli._common.format`` so identity columns appear when the page has them.

    ``items`` are remote objects with authorship (``created_by`` / ``updated_by`` /
    ``has_authorship``, see ``remote._authorship.AuthorshipMixin``).

    JSON formats get the objects themselves: ``to_dict`` already carries
    authorship. Table formats get each object's ``__rich_repr__`` rows, plus a
    ``created by`` and ``updated by`` column when any object on the page has a
    readable identity ("—" where the server said nothing usable). ``common.format`` takes the
    table's headers from the first row alone, so a column one object yields and
    another does not would come out headerless — hence one decision per page,
    here, rather than per object in ``__rich_repr__``.
    """
    if output_format in ("json", "json-raw"):
        return items
    rows = [list(item.__rich_repr__()) for item in items]
    if any(item.has_authorship for item in items):
        for row, item in zip(rows, items):
            row.append(("created by", item.created_by or "—"))
            row.append(("updated by", item.updated_by or "—"))
    return rows
