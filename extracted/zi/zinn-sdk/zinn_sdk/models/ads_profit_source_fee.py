from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_profit_source_fee_provider import AdsProfitSourceFeeProvider
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsProfitSourceFee")


@_attrs_define
class AdsProfitSourceFee:
    """One checkout source's fee estimate, used when its webhook reports no fee.

    Attributes:
        id (UUID):
        provider (AdsProfitSourceFeeProvider | Unset):
        label (str | Unset):
        reports_fee (bool | Unset): true = the provider reports its own fee (Paddle, Freemius); the estimate is not
            used.
        fee_bp (int | Unset): Basis points of the sale (290 = 2.9 %).
        fee_fixed_minor (int | Unset):
        fee_currency (str | Unset): The fixed part applies only to sales in this currency.
    """

    id: UUID
    provider: AdsProfitSourceFeeProvider | Unset = UNSET
    label: str | Unset = UNSET
    reports_fee: bool | Unset = UNSET
    fee_bp: int | Unset = UNSET
    fee_fixed_minor: int | Unset = UNSET
    fee_currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider: str | Unset = UNSET
        if not isinstance(self.provider, Unset):
            provider = self.provider.value

        label = self.label

        reports_fee = self.reports_fee

        fee_bp = self.fee_bp

        fee_fixed_minor = self.fee_fixed_minor

        fee_currency = self.fee_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
            }
        )
        if provider is not UNSET:
            field_dict["provider"] = provider
        if label is not UNSET:
            field_dict["label"] = label
        if reports_fee is not UNSET:
            field_dict["reports_fee"] = reports_fee
        if fee_bp is not UNSET:
            field_dict["fee_bp"] = fee_bp
        if fee_fixed_minor is not UNSET:
            field_dict["fee_fixed_minor"] = fee_fixed_minor
        if fee_currency is not UNSET:
            field_dict["fee_currency"] = fee_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        _provider = d.pop("provider", UNSET)
        provider: AdsProfitSourceFeeProvider | Unset
        if isinstance(_provider, Unset):
            provider = UNSET
        else:
            provider = AdsProfitSourceFeeProvider(_provider)

        label = d.pop("label", UNSET)

        reports_fee = d.pop("reports_fee", UNSET)

        fee_bp = d.pop("fee_bp", UNSET)

        fee_fixed_minor = d.pop("fee_fixed_minor", UNSET)

        fee_currency = d.pop("fee_currency", UNSET)

        ads_profit_source_fee = cls(
            id=id,
            provider=provider,
            label=label,
            reports_fee=reports_fee,
            fee_bp=fee_bp,
            fee_fixed_minor=fee_fixed_minor,
            fee_currency=fee_currency,
        )

        ads_profit_source_fee.additional_properties = d
        return ads_profit_source_fee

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
