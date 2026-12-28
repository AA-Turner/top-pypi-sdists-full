"""What a plain server says about updating its own probe-node (D11-D15). Twin: probe-node's internal/wire/update.go."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..compat import StrEnum


class SelfUpdateBlock(StrEnum):
    """Why this install does not update itself. The first five last until its service restarts."""

    PINNED = "pinned"
    OFF = "off"
    #: Not running as the systemd service `probe-node install` wrote.
    NO_SERVICE = "no_service"
    #: A development build.
    NO_RELEASE = "no_release"
    #: It cannot write its own file, the unit folder or its state.
    NOT_WRITABLE = "not_writable"
    DISK_FULL = "disk_full"
    DOWNLOAD_FAILED = "download_failed"
    WRONG_DIGEST = "wrong_digest"
    #: The version it runs now fails the same checks.
    MACHINE_CHECK_FAILED = "machine_check_failed"


class SelfUpdateFailure(StrEnum):
    """How a version failed on a machine. It stops that version for every team."""

    DID_NOT_START = "did_not_start"
    SELFTEST_FAILED = "selftest_failed"
    #: No report was accepted in time; the old file is back.
    NO_REPORT = "no_report"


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
