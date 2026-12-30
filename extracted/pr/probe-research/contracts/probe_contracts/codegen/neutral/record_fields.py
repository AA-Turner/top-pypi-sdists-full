"""What each record's fields say about themselves, as TypeScript: the word on screen, how the value is drawn, its unit.
One constant per record (`RUN_FIELDS`), so a page loads only the records it shows."""

from __future__ import annotations

import json
import re

from ...probe_contracts import Contracts
from ...records import FieldFacts, Record, Unit, ValueType, get_field_facts
from ..typescript import HEADER, member_key, render_enum

_TYPES = """
/** What a field says about itself (contracts/probe_contracts/records/field_facts.py). */
export interface RecordField {
  readonly label: string;
  readonly valueType: ValueType;
  readonly unit?: Unit;
  readonly isList?: boolean;
  readonly isPublic: boolean;
  /** The server function a share link cuts the value with. Absent: a public value is shown whole. */
  readonly publicCut?: string;
}
"""


def make_fields_name(record: type[Record]) -> str:
    """`MetricPoint` -> `METRIC_POINT_FIELDS`."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", record.__name__).upper() + "_FIELDS"


def _render_field(name: str, facts: FieldFacts) -> str:
    parts = [f"label: {json.dumps(facts.label, ensure_ascii=False)}", f"valueType: ValueType.{member_key(facts.value_type.name)}"]
    if facts.unit is not None:
        parts.append(f"unit: Unit.{member_key(facts.unit.name)}")
    if facts.is_list:
        parts.append("isList: true")
    parts.append(f"isPublic: {'true' if facts.is_public else 'false'}")
    if facts.public_cut is not None:
        parts.append(f"publicCut: {json.dumps(facts.public_cut)}")
    return f"  {name}: {{ {', '.join(parts)} }},\n"


def render_record_fields_typescript(contracts: Contracts) -> str:
    blocks = [render_enum(ValueType), render_enum(Unit), _TYPES.lstrip("\n")]
    for record in contracts.records:
        fields = [(name, get_field_facts(record, name)) for name in record.model_fields]
        body = "".join(_render_field(name, facts) for name, facts in fields if facts is not None)
        if body:
            blocks.append(f"export const {make_fields_name(record)} = {{\n{body}}} as const satisfies Record<string, RecordField>;\n")
    return HEADER + "".join(f"\n{block}" for block in blocks)
