from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AcquisitionTouchRequestTouch")


@_attrs_define
class AcquisitionTouchRequestTouch:
    """Captured on landing. Kept keys: utm_source, utm_medium, utm_campaign, utm_term, utm_content, gclid, gbraid, wbraid,
    fbclid, ttclid, msclkid, twclid (a malformed twclid is dropped), oppref, ref, zd_vid, referrer_host, landing_page,
    first_seen (epoch seconds, only within the last 400 days; context only, never a touch on its own), and entry (only
    the value `direct`). Others are dropped, including method, which only the server writes.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        acquisition_touch_request_touch = cls()

        acquisition_touch_request_touch.additional_properties = d
        return acquisition_touch_request_touch

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
