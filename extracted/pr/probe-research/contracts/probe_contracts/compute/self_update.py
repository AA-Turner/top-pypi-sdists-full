"""What a plain server says about updating its own probe-node (D11-D15). Twin: probe-node's internal/wire/update.go."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..records.machine.vocabulary import SelfUpdateBlock, SelfUpdateFailure


class SelfUpdate(BaseModel):
    """Host mode only, and only to a server whose ack lists `self_update` (ReportFeature)."""

    model_config = ConfigDict(extra="forbid")

    #: The release binary this machine runs, e.g. `linux-amd64`.
    platform: str = Field(min_length=1, max_length=32)
    block: SelfUpdateBlock | None = None
    #: The version that failed here, and how. Sent until a report carrying it is accepted.
    failed_version: str | None = Field(default=None, min_length=1, max_length=64)
    failure: SelfUpdateFailure | None = None

    @model_validator(mode="after")
    def check_failure_named(self) -> SelfUpdate:
        if (self.failed_version is None) != (self.failure is None):
            raise ValueError("failed_version and failure come together")
        return self
