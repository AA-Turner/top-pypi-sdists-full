from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_connection_update_scopes_item import SeoConnectionUpdateScopesItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoConnectionUpdate")


@_attrs_define
class SeoConnectionUpdate:
    """
    Attributes:
        scopes (list[SeoConnectionUpdateScopesItem] | Unset): Must include `seo.read`.
        monthly_spend_cap_micros (int | None | Unset):
    """

    scopes: list[SeoConnectionUpdateScopesItem] | Unset = UNSET
    monthly_spend_cap_micros: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scopes: list[str] | Unset = UNSET
        if not isinstance(self.scopes, Unset):
            scopes = []
            for scopes_item_data in self.scopes:
                scopes_item = scopes_item_data.value
                scopes.append(scopes_item)

        monthly_spend_cap_micros: int | None | Unset
        if isinstance(self.monthly_spend_cap_micros, Unset):
            monthly_spend_cap_micros = UNSET
        else:
            monthly_spend_cap_micros = self.monthly_spend_cap_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if scopes is not UNSET:
            field_dict["scopes"] = scopes
        if monthly_spend_cap_micros is not UNSET:
            field_dict["monthly_spend_cap_micros"] = monthly_spend_cap_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _scopes = d.pop("scopes", UNSET)
        scopes: list[SeoConnectionUpdateScopesItem] | Unset = UNSET
        if _scopes is not UNSET:
            scopes = []
            for scopes_item_data in _scopes:
                scopes_item = SeoConnectionUpdateScopesItem(scopes_item_data)

                scopes.append(scopes_item)

        def _parse_monthly_spend_cap_micros(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        monthly_spend_cap_micros = _parse_monthly_spend_cap_micros(d.pop("monthly_spend_cap_micros", UNSET))

        seo_connection_update = cls(
            scopes=scopes,
            monthly_spend_cap_micros=monthly_spend_cap_micros,
        )

        seo_connection_update.additional_properties = d
        return seo_connection_update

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
