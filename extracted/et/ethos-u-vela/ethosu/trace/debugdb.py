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
"""Read Regor debug database tables and their identifiers."""
import csv
import io
import xml.etree.ElementTree as ET  # nosec B405
from dataclasses import dataclass
from pathlib import Path

_COLUMNS = {
    "queue": {"offset", "cmdstream_id", "scheduled_id"},
    "group": {"id", "group_id"},
    "perf": {"id", "source_id"},
    "source": {"id", "ext_key"},
}


@dataclass(frozen=True)
class Command:
    offset: int
    stream_id: int
    scheduled_id: int


@dataclass(frozen=True)
class SourceOperator:
    ext_key: int | None
    ext_subgraph_key: int | None
    operator: str


@dataclass(frozen=True)
class DebugDatabase:
    sources: dict[int, SourceOperator]
    commands: list[Command]
    parents: dict[int, int]
    source_by_scheduled: dict[int, int]
    scheduled_by_source: dict[int, list[int]]
    input_format: str | None = None


def _integer(value: str, context: str) -> int:
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"{context}: expected an integer, got {value!r}") from error


def _read_tables(root: ET.Element) -> dict[str, list[dict[str, str]]]:
    """Read required CSV tables from XML, preserving row order and text values."""
    tables = {}
    for table in root.findall("table"):
        name = table.get("name", "")
        if name not in _COLUMNS:
            continue
        if name in tables:
            raise ValueError(f"Duplicate debug database table: {name}")
        reader = csv.DictReader(io.StringIO((table.text or "").strip()), strict=True)
        try:
            columns = reader.fieldnames or []
            if len(set(columns)) != len(columns) or any(not column for column in columns):
                raise ValueError(f"Table {name} has duplicate or empty column names")
            missing = _COLUMNS[name] - set(columns)
            if missing:
                raise ValueError(f"Table {name} is missing required columns: {', '.join(sorted(missing))}")
            rows = list(reader)
        except csv.Error as error:
            raise ValueError(f"Invalid CSV in debug database table {name}: {error}") from error
        if any(None in row or None in row.values() for row in rows):
            raise ValueError(f"Table {name} has a row with the wrong number of columns")
        tables[name] = rows
    missing_tables = _COLUMNS.keys() - tables.keys()
    if missing_tables:
        raise ValueError(
            f"Missing required debug database tables: {', '.join(sorted(missing_tables))}. "
            "Expected Regor queue/group/perf/source tables. "
            "Databases from Vela's legacy Python backend are not supported."
        )
    return tables


def _index(rows: list[dict[str, str]], table: str) -> dict[int, dict[str, str]]:
    """Index rows by integer IDs, rejecting duplicates."""
    result = {}
    for row in rows:
        key = _integer(row["id"], f"{table}.id")
        if key in result:
            raise ValueError(f"Duplicate {table}.id: {key}")
        result[key] = row
    return result


def _external_key(row: dict[str, str], column: str) -> int | None:
    """Read a source model ID, treating -1 or an absent field as unknown."""
    value = _integer(row.get(column, "-1"), f"source.{column}")
    return None if value == -1 else value


def read_debug_db(path: Path) -> DebugDatabase:
    """Read Regor XML/CSV into source records, ordered commands and ID mappings.

    Convert numeric fields and validate one command stream and source subgraph.
    Source records retain database order. External IDs of -1 become None.
    The parents map links each grouped child scheduled ID to its parent ID.
    The root's input_format attribute identifies the original input format;
    older databases leave it unknown.
    """
    try:
        root = ET.parse(path).getroot()  # nosec B314
    except ET.ParseError as error:
        raise ValueError(f"Invalid debug database XML in {path}: {error}") from error
    tables = _read_tables(root)
    sources = {
        key: SourceOperator(
            _external_key(row, "ext_key"), _external_key(row, "ext_subgraph_key"), row.get("operator", "")
        )
        for key, row in _index(tables["source"], "source").items()
    }
    source_by_scheduled = {
        key: _integer(row["source_id"], "perf.source_id") for key, row in _index(tables["perf"], "perf").items()
    }
    parents = {
        key: _integer(row["group_id"], "group.group_id") for key, row in _index(tables["group"], "group").items()
    }
    parents = {key: parent for key, parent in parents.items() if key != parent}
    if any(parent in parents for parent in parents.values()):
        raise ValueError("Nested or cyclic scheduled operator groups are not supported")

    known_identities = set()
    subgraphs = set()
    for source in sources.values():
        identity = source.ext_subgraph_key, source.ext_key
        if source.ext_key is not None:
            if identity in known_identities:
                raise ValueError(
                    f"Duplicate source operator identity: subgraph {source.ext_subgraph_key}, operator {source.ext_key}"
                )
            known_identities.add(identity)
            subgraphs.add(source.ext_subgraph_key)
    if len(subgraphs) > 1:
        raise ValueError("Multiple or ambiguous source subgraphs are not supported")

    commands = [
        Command(
            _integer(row["offset"], "queue.offset"),
            _integer(row["cmdstream_id"], "queue.cmdstream_id"),
            _integer(row["scheduled_id"], "queue.scheduled_id"),
        )
        for row in tables["queue"]
    ]
    if not commands:
        raise ValueError("The queue table contains no commands")
    if len({command.stream_id for command in commands}) != 1:
        raise ValueError("Multiple command streams are not supported")
    offsets = [command.offset for command in commands]
    if any(offset % 4 for offset in offsets):
        raise ValueError("Queue offsets must be aligned to four-byte words")
    if any(left >= right for left, right in zip(offsets, offsets[1:])):
        raise ValueError("Queue offsets must be strictly increasing within one command stream")

    # A child shares timing with the preceding primary only if the group table
    # names that primary as its parent.
    primary = None
    for command in commands:
        scheduled = command.scheduled_id
        if scheduled in parents:
            if parents[scheduled] != primary:
                raise ValueError(f"Grouped scheduled operator {scheduled} does not follow its parent command")
        else:
            primary = scheduled

    scheduled_by_source: dict[int, list[int]] = {}
    for scheduled, source_id in source_by_scheduled.items():
        scheduled_by_source.setdefault(source_id, []).append(scheduled)
    return DebugDatabase(sources, commands, parents, source_by_scheduled, scheduled_by_source, root.get("input_format"))
