from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteVitalsScreenshotFrame")


@_attrs_define
class SiteVitalsScreenshotFrame:
    """One frame of the loading filmstrip.

    Attributes:
        timing_ms (int): Milliseconds after navigation start that this frame was captured.
        url (str): A short-lived **presigned** URL to the JPEG, minted per read and valid for minutes. ⛔ It carries the
            signature and is therefore a credential for its lifetime — clients must not persist, log or share it.
    """

    timing_ms: int
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        timing_ms = self.timing_ms

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "timing_ms": timing_ms,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        timing_ms = d.pop("timing_ms")

        url = d.pop("url")

        site_vitals_screenshot_frame = cls(
            timing_ms=timing_ms,
            url=url,
        )

        site_vitals_screenshot_frame.additional_properties = d
        return site_vitals_screenshot_frame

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
