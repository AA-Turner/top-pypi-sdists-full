from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator

from elementary_runtime.config.secrets import resolve_file_backed


class ConfigModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        allow_inf_nan=False,
        validate_default=True,
    )

    @model_validator(mode="before")
    @classmethod
    def _resolve_file_backed(cls, data: Any) -> Any:
        return resolve_file_backed(cls, data)
