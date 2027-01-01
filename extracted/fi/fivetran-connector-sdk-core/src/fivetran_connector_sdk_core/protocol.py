"""The two interfaces between a front end and the core.

The front end gives the core a `Source` (the code that declares tables and emits operations) and the core gives that source a
`Sink` to emit them into. A source may call the sink from several threads; it must not call it from two at once, and a file's
chunks and the record that describes it must reach the sink together, with nothing in between. The front end holds the locks
that guarantee this, because the callers are on its side.
"""
from typing import Optional, Protocol

from fivetran_connector_sdk_core.model import Checkpoint, FileChunk, Record, SchemaResult, Task, Truncate, Warning


class Sink(Protocol):
    """What an operation raises fails the sync, even if the source catches it or the thread it was made in dies with it."""

    def record(self, record: Record) -> None: ...

    def truncate(self, truncate: Truncate) -> None: ...

    def file_chunk(self, chunk: FileChunk) -> None: ...

    def checkpoint(self, checkpoint: Checkpoint) -> None:
        """Returns once the checkpoint is committed; raising fails the source's sync."""

    def warning(self, warning: Warning) -> None: ...

    def task(self, task: Task) -> None: ...


class Source(Protocol):
    def schema(self, configuration: Optional[dict]) -> SchemaResult:
        """The tables the source declares, or a result with `not_supported` set."""

    def update(self, configuration: Optional[dict], state: Optional[dict], sink: Sink) -> None:
        """Runs the sync, emitting every operation into `sink`, and returns when it is over. Raises if it fails."""
