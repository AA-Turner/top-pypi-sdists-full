from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignSiteSourceMappingEav")


@_attrs_define
class CampaignSiteSourceMappingEav:
    """
    Attributes:
        table (str | Unset):
        fk (str | Unset):
        key (str | Unset):
        value (str | Unset):
    """

    table: str | Unset = UNSET
    fk: str | Unset = UNSET
    key: str | Unset = UNSET
    value: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        table = self.table

        fk = self.fk

        key = self.key

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if table is not UNSET:
            field_dict["table"] = table
        if fk is not UNSET:
            field_dict["fk"] = fk
        if key is not UNSET:
            field_dict["key"] = key
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        table = d.pop("table", UNSET)

        fk = d.pop("fk", UNSET)

        key = d.pop("key", UNSET)

        value = d.pop("value", UNSET)

        campaign_site_source_mapping_eav = cls(
            table=table,
            fk=fk,
            key=key,
            value=value,
        )

        campaign_site_source_mapping_eav.additional_properties = d
        return campaign_site_source_mapping_eav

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
