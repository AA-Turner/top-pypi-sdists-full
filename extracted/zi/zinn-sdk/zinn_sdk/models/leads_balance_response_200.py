from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.leads_balance_response_200_affordable import LeadsBalanceResponse200Affordable
    from ..models.leads_balance_response_200_unit_price_micros import LeadsBalanceResponse200UnitPriceMicros


T = TypeVar("T", bound="LeadsBalanceResponse200")


@_attrs_define
class LeadsBalanceResponse200:
    """
    Attributes:
        currency (str):  Example: USD.
        wallet_minor (int):
        unit_price_micros (LeadsBalanceResponse200UnitPriceMicros):
        affordable (LeadsBalanceResponse200Affordable):
    """

    currency: str
    wallet_minor: int
    unit_price_micros: LeadsBalanceResponse200UnitPriceMicros
    affordable: LeadsBalanceResponse200Affordable
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        wallet_minor = self.wallet_minor

        unit_price_micros = self.unit_price_micros.to_dict()

        affordable = self.affordable.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "wallet_minor": wallet_minor,
                "unit_price_micros": unit_price_micros,
                "affordable": affordable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.leads_balance_response_200_affordable import LeadsBalanceResponse200Affordable  # noqa: PLC0415
        from ..models.leads_balance_response_200_unit_price_micros import LeadsBalanceResponse200UnitPriceMicros  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        wallet_minor = d.pop("wallet_minor")

        unit_price_micros = LeadsBalanceResponse200UnitPriceMicros.from_dict(d.pop("unit_price_micros"))

        affordable = LeadsBalanceResponse200Affordable.from_dict(d.pop("affordable"))

        leads_balance_response_200 = cls(
            currency=currency,
            wallet_minor=wallet_minor,
            unit_price_micros=unit_price_micros,
            affordable=affordable,
        )

        leads_balance_response_200.additional_properties = d
        return leads_balance_response_200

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
