from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteMailHoldSwitch")


@_attrs_define
class SiteMailHoldSwitch:
    """
    Attributes:
        armed (bool): true = hold; false = measure only.
        threshold (float): rspamd score at or above which a message is held.
        day_cap (int): Messages per site per UTC day before the rest are held.
        release_minutes (int): How long a staff release lasts.
    """

    armed: bool
    threshold: float
    day_cap: int
    release_minutes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        armed = self.armed

        threshold = self.threshold

        day_cap = self.day_cap

        release_minutes = self.release_minutes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "armed": armed,
                "threshold": threshold,
                "day_cap": day_cap,
                "release_minutes": release_minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        armed = d.pop("armed")

        threshold = d.pop("threshold")

        day_cap = d.pop("day_cap")

        release_minutes = d.pop("release_minutes")

        site_mail_hold_switch = cls(
            armed=armed,
            threshold=threshold,
            day_cap=day_cap,
            release_minutes=release_minutes,
        )

        site_mail_hold_switch.additional_properties = d
        return site_mail_hold_switch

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
