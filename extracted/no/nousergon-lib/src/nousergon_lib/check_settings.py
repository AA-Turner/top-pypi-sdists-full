"""The settings every scheduled check's config file has."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class CheckSettings(BaseModel):
    """The settings every scheduled check declares."""

    model_config = ConfigDict(extra="forbid", strict=True)

    check_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9._-]+$")]
    #: How often the caller really runs this, and how late a run may be before its record is stale.
    cadence_minutes: Annotated[int, Field(gt=0)]
    grace_minutes: Annotated[int, Field(gt=0)]
