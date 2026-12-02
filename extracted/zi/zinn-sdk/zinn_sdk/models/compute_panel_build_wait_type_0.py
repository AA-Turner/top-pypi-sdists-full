from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputePanelBuildWaitType0")


@_attrs_define
class ComputePanelBuildWaitType0:
    """P3-005: how long a server ordered now with the Zinn® panel should take to be ready for sites. A panel server is
    built on a bounded number of build slots; the rest wait for one, so the screen states the wait BEFORE payment.
    `estimated_minutes` is one build (measured median, or the measured typical build when there is no recent sample) per
    full round of slots ahead plus this order's own, rounded up to 5. Null when the panel is not offered on the range or
    the queue could not be read — never a guessed estimate. Cached for 60 seconds.

        Attributes:
            queued (int): Panel servers ordered and not yet built.
            busy (bool): No build slot is free, so this order waits for one.
            estimated_minutes (int):
    """

    queued: int
    busy: bool
    estimated_minutes: int

    def to_dict(self) -> dict[str, Any]:
        queued = self.queued

        busy = self.busy

        estimated_minutes = self.estimated_minutes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "queued": queued,
                "busy": busy,
                "estimated_minutes": estimated_minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        queued = d.pop("queued")

        busy = d.pop("busy")

        estimated_minutes = d.pop("estimated_minutes")

        compute_panel_build_wait_type_0 = cls(
            queued=queued,
            busy=busy,
            estimated_minutes=estimated_minutes,
        )

        return compute_panel_build_wait_type_0
