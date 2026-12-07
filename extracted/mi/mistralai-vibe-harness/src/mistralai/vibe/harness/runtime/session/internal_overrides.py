"""Internal, unstable overrides for Harness evaluations; not a product setting.

When `VIBE_HARNESS_INTERNAL_OVERRIDES_FILE` names a JSON file, the Runtime reads
it once, at import. Its `prompts` object goes into each new Session's saved
configuration, and Core merges it over its default prompts and validates it.
A restored Session keeps the prompts it was created with.
"""

import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, JsonValue

_OVERRIDES_FILE_ENV = "VIBE_HARNESS_INTERNAL_OVERRIDES_FILE"


class _InternalOverrides(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    prompts: dict[str, JsonValue] | None = None


def _read_internal_overrides() -> _InternalOverrides:
    path = os.environ.get(_OVERRIDES_FILE_ENV)
    if not path:
        return _InternalOverrides()
    return _InternalOverrides.model_validate_json(Path(path).read_bytes())


# Read at import, outside Workflow code, so replay never reads the file.
INTERNAL_OVERRIDES = _read_internal_overrides()
