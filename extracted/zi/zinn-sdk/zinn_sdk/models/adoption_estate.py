from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdoptionEstate")


@_attrs_define
class AdoptionEstate:
    """
    Attributes:
        orgs (int): The denominator for every estate percentage — non-staff organisations that are active or suspended.
            Staff orgs are excluded because they resolve to unlimited entitlements and would sit in both numerator and
            denominator of every row.
        mixed_line_orgs (int):
        orgs_with_no_line (int): Signed up with neither a site nor a plan — a real state, not an error.
        lines_sum_to_more_than_estate (bool):
    """

    orgs: int
    mixed_line_orgs: int
    orgs_with_no_line: int
    lines_sum_to_more_than_estate: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        orgs = self.orgs

        mixed_line_orgs = self.mixed_line_orgs

        orgs_with_no_line = self.orgs_with_no_line

        lines_sum_to_more_than_estate = self.lines_sum_to_more_than_estate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "orgs": orgs,
                "mixed_line_orgs": mixed_line_orgs,
                "orgs_with_no_line": orgs_with_no_line,
                "lines_sum_to_more_than_estate": lines_sum_to_more_than_estate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        orgs = d.pop("orgs")

        mixed_line_orgs = d.pop("mixed_line_orgs")

        orgs_with_no_line = d.pop("orgs_with_no_line")

        lines_sum_to_more_than_estate = d.pop("lines_sum_to_more_than_estate")

        adoption_estate = cls(
            orgs=orgs,
            mixed_line_orgs=mixed_line_orgs,
            orgs_with_no_line=orgs_with_no_line,
            lines_sum_to_more_than_estate=lines_sum_to_more_than_estate,
        )

        adoption_estate.additional_properties = d
        return adoption_estate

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
