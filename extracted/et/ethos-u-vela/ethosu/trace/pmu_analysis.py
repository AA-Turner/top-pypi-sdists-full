# SPDX-FileCopyrightText: Copyright 2025-2026 Arm Limited and/or its affiliates <open-source-office@arm.com>
#
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the License); you may
# not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an AS IS BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
from collections.abc import Callable
from collections.abc import Iterable
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from . import debugdb
from . import trace
from .debugdb import Command as _Command


TimingStatus = Literal["attributed", "grouped", "partial", "unavailable"]


@dataclass(frozen=True)
class OperatorTiming:
    """Source operator IDs and attributed cycles. ``None`` means unavailable.

    External keys identify the operator and subgraph in the original model, when known.
    A grouped operator shares another operator's command window. A partial
    result has some timing information but no complete operator cycle count.
    """

    source_id: int
    ext_key: int | None
    ext_subgraph_key: int | None
    operator: str
    scheduled_ids: tuple[int, ...]
    cycles: int | None
    status: TimingStatus


@dataclass(frozen=True)
class AnalysisResult:
    """Source timings, diagnostics and the input format recorded in the database."""

    operators: tuple[OperatorTiming, ...]
    diagnostics: tuple[str, ...]
    input_format: str | None = None


def _command_cycles(
    commands: list[_Command], parents: dict[int, int], samples: Iterable[tuple[int, int]]
) -> list[int | None]:
    """Return one duration per command in a validated queue stream. Commands
    hold byte offsets and scheduled IDs. The parents map links child scheduled
    IDs to parent scheduled IDs. Samples are streamed QREAD (byte_offset, timestamp) pairs.

    The first sample sets the time origin if its offset is zero. Each group ends at
    timestamp - 1 when QREAD reaches the next group's offset or passes the
    final command. That end time also starts the next window. Only the first
    command in each group receives a duration. Children and incomplete windows
    remain None, as does the first window if its time origin is missing.
    Reject traces that start after the first command.
    """
    durations: list[int | None] = [None] * len(commands)
    samples = iter(samples)
    first = next(samples, None)
    if first is None:
        return durations
    offset, timestamp = first
    if offset > commands[0].offset:
        raise ValueError("Trace begins after the first queue command; its start time is unavailable")
    start_ts = timestamp if offset == 0 else None

    starts = [index for index, command in enumerate(commands) if command.scheduled_id not in parents]
    for start, end in zip(starts, starts[1:] + [len(commands)]):
        for offset, timestamp in samples:
            if end < len(commands):
                boundary = commands[end].offset
                if offset < boundary:
                    continue
                if offset > boundary:
                    raise ValueError(
                        f"Trace skips command boundary at byte offset {boundary}; interpolation is not supported"
                    )
            elif offset <= commands[-1].offset:
                # The final group ends only after QREAD passes its last child.
                continue
            end_ts = timestamp - 1
            if end_ts < 0 or (start_ts is not None and end_ts < start_ts):
                raise ValueError("Command boundary produces a negative duration with the ts - 1 convention")
            if start_ts is not None:
                durations[start] = end_ts - start_ts
            start_ts = end_ts
            break
        else:
            break

    # Exhaust the input to detect later resets, malformed JSON and truncated gzip trailers.
    for _ in samples:
        pass
    return durations


def analyse(
    trace_file: str | Path, debug_db_file: str | Path, *, progress: Callable[[int], None] | None = None
) -> AnalysisResult:
    """Attribute saved FVP trace timings to source operators in a Regor debug database.

    JSON and gzip-compressed JSON traces are streamed. Each event or other
    top-level JSON value is limited to 1,048,576 characters. The event count
    is not limited. The database must use Regor's queue/group/perf/source
    schema. Invalid or unsupported inputs raise ValueError. Database file I/O
    errors raise OSError. Missing timings remain None, including partial sums.
    The initial QREAD sample at byte offset zero establishes the attribution
    time origin. Without it, the first command window has no attributed timing.
    The optional progress callback receives trace-reading percentages; see
    read_trace for the byte-based measure and completion semantics.
    """
    database = debugdb.read_debug_db(Path(debug_db_file))
    sources = database.sources
    commands = database.commands
    parents = database.parents
    source_by_scheduled = database.source_by_scheduled
    with closing(trace.read_trace(Path(trace_file), progress=progress)) as samples:
        durations = _command_cycles(commands, parents, samples)
    by_scheduled: dict[int, list[int | None]] = {}
    for command, duration in zip(commands, durations):
        by_scheduled.setdefault(command.scheduled_id, []).append(duration)

    diagnostics = []
    for scheduled in sorted(by_scheduled):
        if source_by_scheduled.get(scheduled) not in sources:
            diagnostics.append(f"DB scheduled ID {scheduled} has no source mapping; its timing is omitted.")

    operators = []
    for source_id, source in sources.items():
        source_label = f"DB source ID {source_id}"
        if source.operator:
            source_label += f" ({source.operator})"
        scheduled_ids = tuple(sorted(database.scheduled_by_source.get(source_id, [])))
        values: list[int | None] = []
        shared = []
        for scheduled in scheduled_ids:
            if scheduled in parents:
                parent = parents[scheduled]
                if source_by_scheduled.get(parent) != source_id:
                    shared.append(parent)
                # A child mapped to the same source is included in its parent.
            else:
                values.extend(by_scheduled.get(scheduled, [None]))
        cycles = None
        status: TimingStatus = "unavailable"
        if values and all(value is not None for value in values) and not shared:
            cycles = sum(value for value in values if value is not None)
            status = "attributed"
        elif any(value is not None for value in values):
            status = "partial"
        elif shared:
            status = "grouped"
        if shared:
            diagnostics.append(
                f"{source_label} shares command timing with DB scheduled IDs "
                f"{', '.join(map(str, sorted(set(shared))))}; no separate cycle count is available."
            )
        if status == "partial":
            diagnostics.append(f"{source_label} has incomplete timing; no total is reported.")
        operators.append(
            OperatorTiming(
                source_id, source.ext_key, source.ext_subgraph_key, source.operator, scheduled_ids, cycles, status
            )
        )
    unavailable = sum(operator.status == "unavailable" for operator in operators)
    if unavailable:
        diagnostics.append(
            f"{unavailable} source operators have no attributed timing. "
            "The mapping does not establish whether they were optimized away, ran on the CPU, or lack trace data."
        )
    return AnalysisResult(tuple(operators), tuple(diagnostics), database.input_format)
