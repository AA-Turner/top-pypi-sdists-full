from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminCdnProfileDriftPageCounts")


@_attrs_define
class AdminCdnProfileDriftPageCounts:
    """
    Attributes:
        drifted (int):
        unknown (int):
        zone_elsewhere (int):
        unchecked (int):
    """

    drifted: int
    unknown: int
    zone_elsewhere: int
    unchecked: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        drifted = self.drifted

        unknown = self.unknown

        zone_elsewhere = self.zone_elsewhere

        unchecked = self.unchecked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "drifted": drifted,
                "unknown": unknown,
                "zone_elsewhere": zone_elsewhere,
                "unchecked": unchecked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        drifted = d.pop("drifted")

        unknown = d.pop("unknown")

        zone_elsewhere = d.pop("zone_elsewhere")

        unchecked = d.pop("unchecked")

        admin_cdn_profile_drift_page_counts = cls(
            drifted=drifted,
            unknown=unknown,
            zone_elsewhere=zone_elsewhere,
            unchecked=unchecked,
        )

        admin_cdn_profile_drift_page_counts.additional_properties = d
        return admin_cdn_profile_drift_page_counts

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
