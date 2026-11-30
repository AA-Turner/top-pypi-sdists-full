# SPDX-FileCopyrightText: Copyright 2026 Arm Limited and/or its affiliates <open-source-office@arm.com>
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
"""Command-line interface for Ethos-U trace analysis."""
import argparse
import sys
from collections import Counter
from functools import partial
from pathlib import Path

from .overlay import build_overlay
from .overlay import save_overlay
from .pmu_analysis import analyse
from .pmu_analysis import AnalysisResult


class _TraceProgress:
    def __init__(self):
        self._active = False

    def __call__(self, percentage: int) -> None:
        filled = percentage // 5
        bar = "=" * filled + " " * (20 - filled)
        print(f"\rReading trace [{bar}] {percentage:3d}%", end="", file=sys.stderr, flush=True)
        self._active = True

    def close(self) -> None:
        if self._active:
            print(file=sys.stderr, flush=True)
            self._active = False


def _print_report(result: AnalysisResult) -> None:
    """Print an aligned table and explain the identities and timing statuses."""
    total = sum(
        operator.cycles
        for operator in result.operators
        if operator.status == "attributed" and operator.cycles is not None
    )
    headers = (
        "DB source ID",
        "Subgraph ID",
        "Model op ID",
        "DB scheduled IDs",
        "Operator",
        "Cycles",
        "Cycles %",
        "Status",
    )
    rows: list[tuple[str, ...]] = [headers]
    for operator in result.operators:
        fields = (
            operator.source_id,
            operator.ext_subgraph_key,
            operator.ext_key,
            ", ".join(map(str, operator.scheduled_ids)),
            operator.operator,
            None if operator.cycles is None else f"{operator.cycles:,}",
            f"{100 * operator.cycles / total:.2f}%"
            if operator.status == "attributed" and operator.cycles is not None and total
            else None,
            operator.status,
        )
        rows.append(
            tuple(
                "-" if field is None or field == "" else str(field).replace("\t", " ").replace("\n", " ")
                for field in fields
            )
        )

    widths = [max(len(row[column]) for row in rows) for column in range(len(headers))]
    alignments = (">", ">", ">", "<", "<", ">", ">", "<")
    row_format = "  ".join(f"{{:{alignment}{width}}}" for alignment, width in zip(alignments, widths))
    print(row_format.format(*headers).rstrip())
    print("  ".join("-" * width for width in widths))
    for row in rows[1:]:
        print(row_format.format(*row).rstrip())

    counts: Counter[str] = Counter(operator.status for operator in result.operators)
    labels = {"attributed": "timed", "grouped": "grouped", "partial": "partial", "unavailable": "unavailable"}
    summary = ", ".join(f"{counts[status]} {label}" for status, label in labels.items() if counts[status])
    print(f"\nSummary: {summary or 'no source operators'}.")
    if counts["attributed"]:
        print(f"Sum of attributed cycles: {total:,}.")
    else:
        print("Sum of attributed cycles: unavailable.")

    print("\nDB source ID: identifier in Vela's debug database.")
    print("DB scheduled IDs: comma-separated scheduled-operator identifiers in Vela's debug database.")
    print("Model op ID / Subgraph ID: identifiers in the original model.")
    print("Cycles %: percentage of the sum of attributed cycles.")
    if any("-" in row for row in rows[1:]):
        print("-: Unknown or unavailable value.")
    if result.operators and all(operator.ext_subgraph_key is None for operator in result.operators):
        print("Subgraph IDs are not available in this debug database.")
    descriptions = {
        "attributed": "Cycles assigned from trace command boundaries.",
        "grouped": "Shares command timing with another operator; no separate cycle count.",
        "partial": "Some timing is available, but no complete operator cycle count.",
        "unavailable": "No timing could be attributed to this operator.",
    }
    for status, description in descriptions.items():
        if counts[status]:
            print(f"{status}: {description}")


def main(argv: list[str] | None = None) -> None:
    """Print source operator cycle counts from an FVP trace and a Vela debug database."""
    parser = argparse.ArgumentParser(
        prog="ethosu-trace",
        description="Analyse an FVP PMU trace using Vela's debug database.",
        formatter_class=partial(argparse.RawDescriptionHelpFormatter, max_help_position=36),
        epilog="Example:\n  %(prog)s trace.json.gz debug.xml",
    )
    parser.add_argument(
        "trace_file",
        type=Path,
        metavar="TRACE",
        help="FVP trace (.json or .json.gz).",
    )
    parser.add_argument(
        "debug_db_file",
        type=Path,
        metavar="DEBUG_DB",
        help="Matching Vela Regor debug database (.xml).",
    )
    parser.add_argument(
        "-o", "--overlay", type=Path, help="Save Model Explorer cycle node data from TRACE and DEBUG_DB."
    )
    parser.add_argument(
        "--overlay-format",
        choices=("tflite", "tosa"),
        help="Source format for older databases (default: database input_format, otherwise tflite).",
    )
    parser.add_argument(
        "--overlay-graph", metavar="NAME", default="main", help="Graph name in Model Explorer (default: main)."
    )
    args = parser.parse_intermixed_args(argv)
    trace_file = args.trace_file
    debug_db_file = args.debug_db_file
    if not trace_file.name.endswith((".json", ".json.gz")):
        parser.error("TRACE must be an FVP trace (.json or .json.gz)")
    if debug_db_file.suffix != ".xml":
        parser.error("DEBUG_DB must be a Vela Regor debug database (.xml)")

    try:
        if args.overlay:
            output = args.overlay.expanduser().resolve()
            for input_file in (trace_file, debug_db_file):
                input_path = input_file.expanduser().resolve()
                if output == input_path or (output.exists() and output.samefile(input_path)):
                    raise ValueError("The overlay output must not overwrite an input file")
        progress = _TraceProgress()
        try:
            result = analyse(trace_file, debug_db_file, progress=progress)
        finally:
            progress.close()
        if args.overlay:
            save_overlay(
                build_overlay(result, input_format=args.overlay_format, graph_name=args.overlay_graph), args.overlay
            )
    except (OSError, ValueError) as error:
        parser.error(str(error))

    _print_report(result)
    for diagnostic in result.diagnostics:
        print(f"ethosu-trace: {diagnostic}", file=sys.stderr)
    if args.overlay:
        print(f"ethosu-trace: wrote cycle overlay to {args.overlay}", file=sys.stderr)


if __name__ == "__main__":
    main()
