"""What a machine says about updating its own probe-node: a plain server, or one in a Kubernetes cluster.
Twin: probe-node's internal/wire/update.go."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..records.machine.vocabulary import SelfUpdateBlock, SelfUpdateFailure


class SelfUpdate(BaseModel):
    """Only to a server whose ack lists it (ReportFeature): `self_update` for host mode, `cluster_self_update` for cluster mode."""

    model_config = ConfigDict(extra="forbid")

    #: The release binary this machine runs, e.g. `linux-amd64`.
    platform: str = Field(min_length=1, max_length=32)
    block: SelfUpdateBlock | None = None
    #: The version that failed here, and how. Sent until a report carrying it is accepted.
    failed_version: str | None = Field(default=None, min_length=1, max_length=64)
    failure: SelfUpdateFailure | None = None
    #: Cluster mode: the Helm chart that runs it. An update from inside the pod never changes the chart.
    chart_version: str | None = Field(default=None, min_length=1, max_length=64)

    @model_validator(mode="after")
    def check_failure_named(self) -> SelfUpdate:
        if (self.failed_version is None) != (self.failure is None):
            raise ValueError("failed_version and failure come together")
        return self


class StoredSelfUpdate(SelfUpdate):
    """A SelfUpdate as the machine's row kept it. A later image may have written it before a rollback, so a field or word
    this one does not know is let through: one refused row fails its team's whole machine list."""

    model_config = ConfigDict(extra="ignore")

    block: SelfUpdateBlock | str | None = Field(None, union_mode="left_to_right")
    failure: SelfUpdateFailure | str | None = Field(None, union_mode="left_to_right")
