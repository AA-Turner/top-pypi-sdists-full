"""Supported event collection protocols."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Json(BaseModel):
    """Accept a JSON object, optionally enabling JSON batches and text/plain beacons."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    type: Literal["json"] = "json"
    batch: bool = False
