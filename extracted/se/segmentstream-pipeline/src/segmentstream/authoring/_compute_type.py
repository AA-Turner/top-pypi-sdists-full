"""Author-declared execution placement on native Dagster op tags."""

from collections.abc import Mapping

COMPUTE_TYPE_TAG = "compute_type"


def compute_type(tags: Mapping[str, str], *, step: str) -> str:
    value = tags.get(COMPUTE_TYPE_TAG, "python")
    if value not in {"sql", "python"}:
        raise ValueError(
            f"Op {step!r} has unsupported compute_type {value!r}; "
            'use op_tags={"compute_type": "sql"} or {"compute_type": "python"}.'
        )
    return value
