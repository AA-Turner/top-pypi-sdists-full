from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="EmailMarketingThresholdValues")


@_attrs_define
class EmailMarketingThresholdValues:
    """
    Attributes:
        bounce_pause_enabled (bool):
        bounce_pause_bps (int): Basis points (500 = 5%).
        complaint_pause_enabled (bool):
        complaint_pause_bps (int): Basis points (30 = 0.3%).
        bounce_warn_bps (int): Soft guard line (staff alert, never a pause).
        complaint_warn_bps (int): Soft guard line (staff alert, never a pause).
    """

    bounce_pause_enabled: bool
    bounce_pause_bps: int
    complaint_pause_enabled: bool
    complaint_pause_bps: int
    bounce_warn_bps: int
    complaint_warn_bps: int

    def to_dict(self) -> dict[str, Any]:
        bounce_pause_enabled = self.bounce_pause_enabled

        bounce_pause_bps = self.bounce_pause_bps

        complaint_pause_enabled = self.complaint_pause_enabled

        complaint_pause_bps = self.complaint_pause_bps

        bounce_warn_bps = self.bounce_warn_bps

        complaint_warn_bps = self.complaint_warn_bps

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "bounce_pause_enabled": bounce_pause_enabled,
                "bounce_pause_bps": bounce_pause_bps,
                "complaint_pause_enabled": complaint_pause_enabled,
                "complaint_pause_bps": complaint_pause_bps,
                "bounce_warn_bps": bounce_warn_bps,
                "complaint_warn_bps": complaint_warn_bps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        bounce_pause_enabled = d.pop("bounce_pause_enabled")

        bounce_pause_bps = d.pop("bounce_pause_bps")

        complaint_pause_enabled = d.pop("complaint_pause_enabled")

        complaint_pause_bps = d.pop("complaint_pause_bps")

        bounce_warn_bps = d.pop("bounce_warn_bps")

        complaint_warn_bps = d.pop("complaint_warn_bps")

        email_marketing_threshold_values = cls(
            bounce_pause_enabled=bounce_pause_enabled,
            bounce_pause_bps=bounce_pause_bps,
            complaint_pause_enabled=complaint_pause_enabled,
            complaint_pause_bps=complaint_pause_bps,
            bounce_warn_bps=bounce_warn_bps,
            complaint_warn_bps=complaint_warn_bps,
        )

        return email_marketing_threshold_values
