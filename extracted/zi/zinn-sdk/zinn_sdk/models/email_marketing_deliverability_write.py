from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingDeliverabilityWrite")


@_attrs_define
class EmailMarketingDeliverabilityWrite:
    """Only the fields sent change; `null` clears an override (back to the platform default).

    Attributes:
        bounce_pause_enabled (bool | None | Unset):
        bounce_pause_bps (int | None | Unset):
        complaint_pause_enabled (bool | None | Unset):
        complaint_pause_bps (int | None | Unset):
    """

    bounce_pause_enabled: bool | None | Unset = UNSET
    bounce_pause_bps: int | None | Unset = UNSET
    complaint_pause_enabled: bool | None | Unset = UNSET
    complaint_pause_bps: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        bounce_pause_enabled: bool | None | Unset
        if isinstance(self.bounce_pause_enabled, Unset):
            bounce_pause_enabled = UNSET
        else:
            bounce_pause_enabled = self.bounce_pause_enabled

        bounce_pause_bps: int | None | Unset
        if isinstance(self.bounce_pause_bps, Unset):
            bounce_pause_bps = UNSET
        else:
            bounce_pause_bps = self.bounce_pause_bps

        complaint_pause_enabled: bool | None | Unset
        if isinstance(self.complaint_pause_enabled, Unset):
            complaint_pause_enabled = UNSET
        else:
            complaint_pause_enabled = self.complaint_pause_enabled

        complaint_pause_bps: int | None | Unset
        if isinstance(self.complaint_pause_bps, Unset):
            complaint_pause_bps = UNSET
        else:
            complaint_pause_bps = self.complaint_pause_bps

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if bounce_pause_enabled is not UNSET:
            field_dict["bounce_pause_enabled"] = bounce_pause_enabled
        if bounce_pause_bps is not UNSET:
            field_dict["bounce_pause_bps"] = bounce_pause_bps
        if complaint_pause_enabled is not UNSET:
            field_dict["complaint_pause_enabled"] = complaint_pause_enabled
        if complaint_pause_bps is not UNSET:
            field_dict["complaint_pause_bps"] = complaint_pause_bps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_bounce_pause_enabled(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        bounce_pause_enabled = _parse_bounce_pause_enabled(d.pop("bounce_pause_enabled", UNSET))

        def _parse_bounce_pause_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        bounce_pause_bps = _parse_bounce_pause_bps(d.pop("bounce_pause_bps", UNSET))

        def _parse_complaint_pause_enabled(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        complaint_pause_enabled = _parse_complaint_pause_enabled(d.pop("complaint_pause_enabled", UNSET))

        def _parse_complaint_pause_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        complaint_pause_bps = _parse_complaint_pause_bps(d.pop("complaint_pause_bps", UNSET))

        email_marketing_deliverability_write = cls(
            bounce_pause_enabled=bounce_pause_enabled,
            bounce_pause_bps=bounce_pause_bps,
            complaint_pause_enabled=complaint_pause_enabled,
            complaint_pause_bps=complaint_pause_bps,
        )

        return email_marketing_deliverability_write
