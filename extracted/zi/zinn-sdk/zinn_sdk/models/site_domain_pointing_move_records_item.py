from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteDomainPointingMoveRecordsItem")


@_attrs_define
class SiteDomainPointingMoveRecordsItem:
    """
    Attributes:
        type_ (str | Unset):
        name (str | Unset):
        value (str | Unset):
        proxied (bool | None | Unset):
    """

    type_: str | Unset = UNSET
    name: str | Unset = UNSET
    value: str | Unset = UNSET
    proxied: bool | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        name = self.name

        value = self.value

        proxied: bool | None | Unset
        if isinstance(self.proxied, Unset):
            proxied = UNSET
        else:
            proxied = self.proxied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if name is not UNSET:
            field_dict["name"] = name
        if value is not UNSET:
            field_dict["value"] = value
        if proxied is not UNSET:
            field_dict["proxied"] = proxied

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        name = d.pop("name", UNSET)

        value = d.pop("value", UNSET)

        def _parse_proxied(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        proxied = _parse_proxied(d.pop("proxied", UNSET))

        site_domain_pointing_move_records_item = cls(
            type_=type_,
            name=name,
            value=value,
            proxied=proxied,
        )

        site_domain_pointing_move_records_item.additional_properties = d
        return site_domain_pointing_move_records_item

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
