from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingLeadAccountsStatusVendorsItem")


@_attrs_define
class EmailMarketingLeadAccountsStatusVendorsItem:
    """
    Attributes:
        vendor (str):
        connected (bool):
        key_hint (None | str | Unset):
        connected_at (None | str | Unset):
    """

    vendor: str
    connected: bool
    key_hint: None | str | Unset = UNSET
    connected_at: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor = self.vendor

        connected = self.connected

        key_hint: None | str | Unset
        if isinstance(self.key_hint, Unset):
            key_hint = UNSET
        else:
            key_hint = self.key_hint

        connected_at: None | str | Unset
        if isinstance(self.connected_at, Unset):
            connected_at = UNSET
        else:
            connected_at = self.connected_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "connected": connected,
            }
        )
        if key_hint is not UNSET:
            field_dict["key_hint"] = key_hint
        if connected_at is not UNSET:
            field_dict["connected_at"] = connected_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vendor = d.pop("vendor")

        connected = d.pop("connected")

        def _parse_key_hint(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        key_hint = _parse_key_hint(d.pop("key_hint", UNSET))

        def _parse_connected_at(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        connected_at = _parse_connected_at(d.pop("connected_at", UNSET))

        email_marketing_lead_accounts_status_vendors_item = cls(
            vendor=vendor,
            connected=connected,
            key_hint=key_hint,
            connected_at=connected_at,
        )

        email_marketing_lead_accounts_status_vendors_item.additional_properties = d
        return email_marketing_lead_accounts_status_vendors_item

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
