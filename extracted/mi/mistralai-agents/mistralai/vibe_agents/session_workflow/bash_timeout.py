"""How long an agent's bash commands may run."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from mistralai.vibe.harness.session_values import EXPERIMENTAL


class BashTimeout(BaseModel):
    """How long an agent's bash commands may run, in seconds.

    ``default_seconds`` is at most ``max_seconds``. Without a ``BashTimeout``, a command gets 120 seconds and may
    ask for at most 300. A deployed agent takes a ``max_seconds`` of at most 1200, or 300 when ``agents deploy``
    runs it without its code, and a session fails to start when ``max_seconds`` is above what its sandbox can run.

    Experimental: a minor release may change or remove this class. The `bash` tool's schema shows both
    values to the model.
    """

    model_config = ConfigDict(frozen=True, json_schema_extra=EXPERIMENTAL)

    default_seconds: int = Field(gt=0, le=9007199254740991)
    """What a call without a timeout gets."""
    max_seconds: int = Field(gt=0, le=9007199254740991)
    """The longest timeout a call may ask for."""

    @model_validator(mode="after")
    def reject_a_default_above_the_maximum(self) -> Self:
        if self.default_seconds > self.max_seconds:
            raise ValueError("default_seconds must be less than or equal to max_seconds")
        return self


__all__ = ["BashTimeout"]
