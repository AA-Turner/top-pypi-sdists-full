"""Evaluation declarations; SegmentStream selects the model and holds its credential."""

import re
from typing import ClassVar, Literal

from pydantic import BaseModel, ConfigDict, field_validator


class EvaluationConnection(BaseModel):
    """Typed evaluations of state against questions, answered with probabilities.

    Requests use Vercel AI Gateway's evaluation API without a model: SegmentStream
    chooses the model, so declaring the connection needs no configuration or
    authorization.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: ClassVar[Literal["evaluation"]] = "evaluation"
    key: str
    name: str = "Evaluation"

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
