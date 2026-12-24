from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dashboard_section_id import DashboardSectionId

T = TypeVar("T", bound="DashboardSection")


@_attrs_define
class DashboardSection:
    """
    Attributes:
        section (DashboardSectionId | None): The section last worked in; null when never chosen.
    """

    section: DashboardSectionId | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        section: None | str
        if isinstance(self.section, DashboardSectionId):
            section = self.section.value
        else:
            section = self.section

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "section": section,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_section(data: object) -> DashboardSectionId | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                section_type_0 = DashboardSectionId(data)

                return section_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DashboardSectionId | None, data)

        section = _parse_section(d.pop("section"))

        dashboard_section = cls(
            section=section,
        )

        dashboard_section.additional_properties = d
        return dashboard_section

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
