from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoPlannedLinkMonitorType0")


@_attrs_define
class SeoPlannedLinkMonitorType0:
    """The last monthly check of a placed link (DAY-1100), null before the first one: the target link is still on the page,
    still followed, and whether Google has the page (`indexed` null = the index check could not answer, never "not
    indexed").

        Attributes:
            present (bool):
            dofollow (bool):
            indexed (bool | None):
            checked_at (datetime.datetime):
    """

    present: bool
    dofollow: bool
    indexed: bool | None
    checked_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        present = self.present

        dofollow = self.dofollow

        indexed: bool | None
        indexed = self.indexed

        checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "present": present,
                "dofollow": dofollow,
                "indexed": indexed,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        present = d.pop("present")

        dofollow = d.pop("dofollow")

        def _parse_indexed(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        indexed = _parse_indexed(d.pop("indexed"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        seo_planned_link_monitor_type_0 = cls(
            present=present,
            dofollow=dofollow,
            indexed=indexed,
            checked_at=checked_at,
        )

        seo_planned_link_monitor_type_0.additional_properties = d
        return seo_planned_link_monitor_type_0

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
