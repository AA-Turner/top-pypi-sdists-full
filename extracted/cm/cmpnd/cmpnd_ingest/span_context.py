"""Producer-owned context and one shared program decision for a trace's records."""

from __future__ import annotations

from dataclasses import dataclass

from .json_value import JsonObject
from .program_names import ProgramName


@dataclass(eq=False)
class ExportContext:
    """Retain a trace's first resolution, including explicit absence.

    Producers and queued records hold this object directly. The export thread alone
    settles it, so lifecycle queue priority cannot discard a detail record's decision.
    Dropping the last record releases the decision without a global trace registry.
    """

    program_name: ProgramName | None = None
    program_id: str | None = None
    resolved: bool = False

    def stamp(self, body: JsonObject, *, creation: bool = True) -> None:
        """Write the program id into a record that names none.

        A trace's body carries its program only in its started fact. A span carries
        its own ``program_id``.
        """
        if not creation or self.program_id is None:
            return
        started = body.get("started_fact")
        if isinstance(started, dict):
            if started.get("program_id") is None:
                started["program_id"] = self.program_id
        elif body.get("program_id") is None:
            body["program_id"] = self.program_id


@dataclass(frozen=True)
class SpanContext:
    """The context known when one span begins, independent of later metadata."""

    program_id: str | None = None
    deployment_id: str | None = None
    deployment_run_id: str | None = None
    optimization_run_id: str | None = None
    eval_run_id: str | None = None
    compiled_from_run_id: str | None = None
