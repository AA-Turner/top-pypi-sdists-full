"""Native BigQuery declarations; identities are bound by the control plane."""

import re
from typing import ClassVar, Literal

from pydantic import BaseModel, ConfigDict, field_validator


class BigQueryConnection(BaseModel):
    """GA4 export query access through a backend-bound service account."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: ClassVar[Literal["bigquery"]] = "bigquery"
    provider: ClassVar[Literal["bigquery"]] = "bigquery"
    authentication: ClassVar[Literal["service_account_impersonation"]] = (
        "service_account_impersonation"
    )
    key: str
    name: str = "BigQuery"

    @field_validator("key")
    @classmethod
    def validate_key(cls, value: str) -> str:
        if re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value) is None:
            raise ValueError("connection key must be a lowercase identifier")
        return value

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        name = " ".join(value.split())
        if not 2 <= len(name) <= 80:
            raise ValueError("connection name must contain 2 to 80 characters")
        return name
