"""Machine events: one-off things a machine reports (a lost GPU, a memory kill), each with an id made once."""

from __future__ import annotations

from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from ..compat import StrEnum
from .jobs import MAX_JOB_KEY_CHARS
from .text import NoNul

MAX_EVENTS_PER_REPORT = 64
MAX_EVENT_ID_CHARS = 64
MAX_EVENT_DETAIL_KEYS = 12
MAX_EVENT_DETAIL_KEY_CHARS = 64
MAX_EVENT_DETAIL_CHARS = 200


class NodeEventKind(StrEnum):
    """What happened. A fact, never a diagnosis (D8)."""

    GPU_LOST = "gpu_lost"
    XID = "xid"
    ECC_ERROR = "ecc_error"
    ROWS_REMAPPED = "rows_remapped"
    NVLINK_ERROR = "nvlink_error"
    PCIE_LINK_NARROW = "pcie_link_narrow"
    OOM_KILL = "oom_kill"
    DISK_LOW = "disk_low"
    DISK_ERROR = "disk_error"
    FILESYSTEM_READ_ONLY = "filesystem_read_only"
    MEMORY_HARDWARE_ERROR = "memory_hardware_error"
    NETWORK_LINK_DOWN = "network_link_down"
    NETWORK_ERRORS = "network_errors"
    CLOUD_NOTICE = "cloud_notice"
    NODE_CONDITION = "node_condition"
    # From the server only (SERVER_EVENT_KINDS).
    RESTARTED = "restarted"
    SILENT = "silent"
    STOPPED = "stopped"
    CLOCK_DRIFT = "clock_drift"


class StopKind(StrEnum):
    """What a goodbye says is stopping (`NodeReportIn.stop_kind`, and `stop_kind` in a `STOPPED` event's detail). Absent: the
    machine could not tell, or its probe-node is older."""

    MACHINE_SHUTDOWN = "machine_shutdown"
    MACHINE_REBOOT = "machine_reboot"
    #: probe-node alone (`systemctl restart`, an update): says nothing about the machine.
    SERVICE_STOP = "service_stop"


#: The longest part of a shutdown's own message that is kept, scrubbed.
MAX_STOP_MESSAGE_CHARS = 120

#: Kinds the server works out itself; one sent by a machine is refused.
SERVER_EVENT_KINDS = frozenset(
    {
        NodeEventKind.RESTARTED,
        NodeEventKind.SILENT,
        NodeEventKind.STOPPED,
        NodeEventKind.CLOCK_DRIFT,
    }
)

EventDetailKey = Annotated[str, Field(min_length=1, max_length=MAX_EVENT_DETAIL_KEY_CHARS), NoNul]
EventDetailValue = (
    Annotated[str, Field(max_length=MAX_EVENT_DETAIL_CHARS), NoNul] | bool | Annotated[int, Field(ge=-(2**63), le=2**63 - 1)] | float
)


class NodeEventIn(BaseModel):
    """One event from a machine. Resent with the same `id` until a report carrying it is accepted (D24)."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    id: Annotated[str, Field(min_length=1, max_length=MAX_EVENT_ID_CHARS), NoNul]
    kind: NodeEventKind
    at: AwareDatetime
    #: Empty for an event of the whole machine.
    gpu_uuid: Annotated[str, Field(max_length=128), NoNul] = ""
    #: The `JobReading.key` of the job it happened to, when the machine knows.
    job_key: Annotated[str, Field(min_length=1, max_length=MAX_JOB_KEY_CHARS), NoNul] | None = None
    #: Kind-specific numbers and names. Never raw log text, a command line or a file path.
    detail: dict[EventDetailKey, EventDetailValue] = Field(
        default_factory=dict, max_length=MAX_EVENT_DETAIL_KEYS
    )

    @field_validator("kind")
    @classmethod
    def check_kind_from_machine(cls, value: NodeEventKind) -> NodeEventKind:
        if value in SERVER_EVENT_KINDS:
            raise ValueError(f"{value.value} is written by the server, never sent by a machine")
        return value
