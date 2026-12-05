from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_preset_catalogue_presets_item_group import DnsPresetCataloguePresetsItemGroup

if TYPE_CHECKING:
    from ..models.dns_preset_catalogue_presets_item_records_item import DnsPresetCataloguePresetsItemRecordsItem


T = TypeVar("T", bound="DnsPresetCataloguePresetsItem")


@_attrs_define
class DnsPresetCataloguePresetsItem:
    """
    Attributes:
        key (str):
        group (DnsPresetCataloguePresetsItemGroup):
        params (list[str]):
        records (list[DnsPresetCataloguePresetsItemRecordsItem]):
    """

    key: str
    group: DnsPresetCataloguePresetsItemGroup
    params: list[str]
    records: list[DnsPresetCataloguePresetsItemRecordsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        group = self.group.value

        params = self.params

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "group": group,
                "params": params,
                "records": records,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_preset_catalogue_presets_item_records_item import DnsPresetCataloguePresetsItemRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        group = DnsPresetCataloguePresetsItemGroup(d.pop("group"))

        params = cast(list[str], d.pop("params"))

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = DnsPresetCataloguePresetsItemRecordsItem.from_dict(records_item_data)

            records.append(records_item)

        dns_preset_catalogue_presets_item = cls(
            key=key,
            group=group,
            params=params,
            records=records,
        )

        dns_preset_catalogue_presets_item.additional_properties = d
        return dns_preset_catalogue_presets_item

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
