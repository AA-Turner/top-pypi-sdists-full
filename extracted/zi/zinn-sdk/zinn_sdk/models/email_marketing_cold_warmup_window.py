from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingColdWarmupWindow")


@_attrs_define
class EmailMarketingColdWarmupWindow:
    """The auto-pause window's counts.

    Attributes:
        days (int):
        sent (int):
        failed (int):
        rescued (int): Sent warm-up mail the partner found in spam.
    """

    days: int
    sent: int
    failed: int
    rescued: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        sent = self.sent

        failed = self.failed

        rescued = self.rescued

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "sent": sent,
                "failed": failed,
                "rescued": rescued,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        days = d.pop("days")

        sent = d.pop("sent")

        failed = d.pop("failed")

        rescued = d.pop("rescued")

        email_marketing_cold_warmup_window = cls(
            days=days,
            sent=sent,
            failed=failed,
            rescued=rescued,
        )

        email_marketing_cold_warmup_window.additional_properties = d
        return email_marketing_cold_warmup_window

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
