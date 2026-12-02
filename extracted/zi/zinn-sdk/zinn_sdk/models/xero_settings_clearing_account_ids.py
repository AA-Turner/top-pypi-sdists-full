from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="XeroSettingsClearingAccountIds")


@_attrs_define
class XeroSettingsClearingAccountIds:
    """`RAIL:CURRENCY` → the Xero **AccountID** each rail's money is paid into when a finalised period is settled
    (docs/311). ⛔ An AccountID, never a name: three apps post into one Xero organisation, and a name pick put another
    app's crypto into V2's account (ZH-4323). An absent key means that rail+currency is not settled by code; a
    configured id that is missing, archived or in another currency refuses that payment. ⛔ Crypto is settled in USD
    only: a `NOWPAYMENTS:<non-USD>` key is refused with 422 `refusal.accounting.cryptoClearingUsdOnly` and nothing is
    saved.

        Example:
            {'NOWPAYMENTS:USD': '96ade7e4-bb78-4fb7-8996-4f915bd9661f'}

    """

    additional_properties: dict[str, UUID] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = str(prop)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        xero_settings_clearing_account_ids = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = UUID(prop_dict)

            additional_properties[prop_name] = additional_property

        xero_settings_clearing_account_ids.additional_properties = additional_properties
        return xero_settings_clearing_account_ids

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> UUID:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: UUID) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
