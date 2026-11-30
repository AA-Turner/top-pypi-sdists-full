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
"""Portable source-operator cycle annotations. See README.md in this directory."""
import json
from pathlib import Path
from typing import Any

from .pmu_analysis import AnalysisResult


def build_overlay(
    result: AnalysisResult, *, input_format: str | None = None, graph_name: str = "main"
) -> dict[str, Any]:
    """Build Model Explorer compatible node data for one source graph.

    Use the database's input format, falling back to TFLite for older databases.
    An explicit format can identify older TOSA inputs but must agree with known
    metadata. Graph names must match the viewer; no model is read to verify them.
    Omit unknown identities and unavailable timings, preserving measured zero.
    """
    if input_format is not None and result.input_format is not None and input_format != result.input_format:
        raise ValueError(
            f"Overlay format {input_format!r} conflicts with database input_format {result.input_format!r}"
        )
    if input_format is None:
        input_format = result.input_format if result.input_format is not None else "tflite"
    if input_format not in ("tflite", "tosa"):
        raise ValueError(f"Unsupported overlay input format: {input_format!r}; expected 'tflite' or 'tosa'")
    if not graph_name:
        raise ValueError("The overlay graph name must not be empty")

    # Match the built-in TFLite Flatbuffer adapter and the Arm TOSA adapter.
    prefix = f"{graph_name}/op" if input_format == "tosa" else ""
    return {
        graph_name: {
            "name": "op_cycles",
            "results": {
                f"{prefix}{operator.ext_key}": {"value": operator.cycles}
                for operator in result.operators
                if operator.ext_key is not None and operator.cycles is not None and operator.status == "attributed"
            },
            "gradient": [{"stop": 0, "bgColor": "yellow"}, {"stop": 1, "bgColor": "red"}],
        },
    }


def save_overlay(overlay: dict[str, Any], output_file: str | Path) -> None:
    """Write UTF-8 JSON with indentation and a trailing newline.

    Raise ordinary I/O or serialization errors, including non-finite numbers.
    """
    Path(output_file).expanduser().write_text(json.dumps(overlay, indent=2, allow_nan=False) + "\n", encoding="utf-8")
