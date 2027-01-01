"""Pure-FASM compiled `pydantic` facade (`BaseModel`, `Field`) for FastAPI apps."""

from __future__ import annotations

import json


class BaseModel:
    """Minimal typed base class for request/response models compiled into pure FASM."""

    def model_dump_json(self) -> str:
        return "{}"

    def dict_json(self) -> str:
        return self.model_dump_json()

    def _from_json(self, val: json.JsonValue) -> None:  # type: ignore[name-defined]
        _v: json.JsonValue = val  # type: ignore[name-defined]
        return


def Field(default: str = "", description: str = "") -> str:
    _d: str = description
    return default
