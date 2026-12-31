from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostAppBookingBody")


@_attrs_define
class PostAppBookingBody:
    """
    Attributes:
        service (str):
        at (datetime.datetime):
        staff (str | Unset):
        tz (str | Unset):
    """

    service: str
    at: datetime.datetime
    staff: str | Unset = UNSET
    tz: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        service = self.service

        at = self.at.isoformat()

        staff = self.staff

        tz = self.tz

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "service": service,
                "at": at,
            }
        )
        if staff is not UNSET:
            field_dict["staff"] = staff
        if tz is not UNSET:
            field_dict["tz"] = tz

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        service = d.pop("service")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        staff = d.pop("staff", UNSET)

        tz = d.pop("tz", UNSET)

        post_app_booking_body = cls(
            service=service,
            at=at,
            staff=staff,
            tz=tz,
        )

        post_app_booking_body.additional_properties = d
        return post_app_booking_body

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
