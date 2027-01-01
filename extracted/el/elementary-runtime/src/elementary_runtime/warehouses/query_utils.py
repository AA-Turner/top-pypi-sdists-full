from __future__ import annotations

import json

from elementary_runtime.warehouses.types import ElementaryComponent


def add_metadata_comment_to_query(query: str, *, component: ElementaryComponent) -> str:
    metadata = {"elementary_component": component.value}
    metadata_comment = (
        f"--ELEMENTARY-METADATA-- {json.dumps(metadata)} --END-ELEMENTARY-METADATA--"
    )
    return f"{query}\n/* {metadata_comment} */"
