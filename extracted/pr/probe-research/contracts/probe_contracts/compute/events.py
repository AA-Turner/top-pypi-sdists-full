"""Machine events: one-off things a machine reports (a lost GPU, a memory kill), each with an id made once."""

from __future__ import annotations

from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from ..records.machine.vocabulary import MachineEventKind
from .jobs import MAX_JOB_KEY_CHARS
from .text import NoNul

MAX_EVENTS_PER_REPORT = 64
MAX_EVENT_ID_CHARS = 64
MAX_EVENT_DETAIL_KEYS = 12
MAX_EVENT_DETAIL_KEY_CHARS = 64
MAX_EVENT_DETAIL_CHARS = 200


#: The longest part of a shutdown's own message that is kept, scrubbed.
MAX_STOP_MESSAGE_CHARS = 120

#: Kinds the server works out itself; one sent by a machine is refused.
SERVER_EVENT_KINDS = frozenset(
    {
        MachineEventKind.RESTARTED,
        MachineEventKind.SILENT,
        MachineEventKind.STOPPED,
        MachineEventKind.CLOCK_DRIFT,
    }
)

#: In an event's `detail`: the boot whose report told it. The server writes it from that report, over whatever a machine puts there, and
#: no answer shows it. Events from before 2026-12-31 have none.
BOOT_ID_KEY = "boot_id"
#: In a `RESTARTED` event's detail: the boot before.
FROM_BOOT_ID_KEY = "from_boot_id"

EventDetailKey = Annotated[str, Field(min_length=1, max_length=MAX_EVENT_DETAIL_KEY_CHARS), NoNul]
EventDetailValue = (
    Annotated[str, Field(max_length=MAX_EVENT_DETAIL_CHARS), NoNul]
    | bool
    | Annotated[int, Field(ge=-(2**63), le=2**63 - 1)]
    | float
)


class MachineEventIn(BaseModel):
    """One event from a machine. Resent with the same `id` until a report carrying it is accepted (D24)."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    id: Annotated[str, Field(min_length=1, max_length=MAX_EVENT_ID_CHARS), NoNul]
    kind: MachineEventKind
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
    def check_kind_from_machine(cls, value: MachineEventKind) -> MachineEventKind:
        if value in SERVER_EVENT_KINDS:
            raise ValueError(f"{value.value} is written by the server, never sent by a machine")
        return value
