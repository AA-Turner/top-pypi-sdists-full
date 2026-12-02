from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencySeoSiteScoresIndexType0")


@_attrs_define
class AgencySeoSiteScoresIndexType0:
    """
    Attributes:
        checked (int | Unset):
        indexed (int | Unset):
    """

    checked: int | Unset = UNSET
    indexed: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checked = self.checked

        indexed = self.indexed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if checked is not UNSET:
            field_dict["checked"] = checked
        if indexed is not UNSET:
            field_dict["indexed"] = indexed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        checked = d.pop("checked", UNSET)

        indexed = d.pop("indexed", UNSET)

        agency_seo_site_scores_index_type_0 = cls(
            checked=checked,
            indexed=indexed,
        )

        agency_seo_site_scores_index_type_0.additional_properties = d
        return agency_seo_site_scores_index_type_0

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
