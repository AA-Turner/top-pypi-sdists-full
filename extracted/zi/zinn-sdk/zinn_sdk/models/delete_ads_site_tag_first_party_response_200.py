from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DeleteAdsSiteTagFirstPartyResponse200")


@_attrs_define
class DeleteAdsSiteTagFirstPartyResponse200:
    """
    Attributes:
        removed_at_edge (bool):
    """

    removed_at_edge: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        removed_at_edge = self.removed_at_edge

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "removed_at_edge": removed_at_edge,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        removed_at_edge = d.pop("removed_at_edge")

        delete_ads_site_tag_first_party_response_200 = cls(
            removed_at_edge=removed_at_edge,
        )

        delete_ads_site_tag_first_party_response_200.additional_properties = d
        return delete_ads_site_tag_first_party_response_200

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
