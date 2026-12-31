"""When and where a run went quiet (`runs.silence_facts`), beside why (`silence.py`)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict

from .silence import NoticeSource


def _drop_unknown_cloud(cloud: str | None) -> str | None:
    return cloud if cloud in frozenset(NoticeSource) else None


class SilenceFacts(BaseModel):
    """When and where a run went quiet. What is not known is null."""

    model_config = ConfigDict(frozen=True)

    #: When its machine shut down, restarted, went quiet or was taken back, or its process ended. Never set for a run that
    #: may still be going on its machine.
    at: datetime | None = None
    #: The machine the reason is about, else the one it was last on.
    machine_name: str | None = None
    #: The cloud that took the machine back; one this copy does not know reads as none.
    cloud: Annotated[NoticeSource | None, BeforeValidator(_drop_unknown_cloud)] = None
