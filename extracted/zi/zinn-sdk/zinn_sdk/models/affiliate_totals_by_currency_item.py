from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.affiliate_money import AffiliateMoney


T = TypeVar("T", bound="AffiliateTotalsByCurrencyItem")


@_attrs_define
class AffiliateTotalsByCurrencyItem:
    """
    Attributes:
        currency (str):
        pending (AffiliateMoney): An amount in integer minor units plus its ISO currency (§2.8 — money is never a float,
            and never a pre-formatted string the caller cannot sum or re-localise).
        available (AffiliateMoney): An amount in integer minor units plus its ISO currency (§2.8 — money is never a
            float, and never a pre-formatted string the caller cannot sum or re-localise).
        paid (AffiliateMoney): An amount in integer minor units plus its ISO currency (§2.8 — money is never a float,
            and never a pre-formatted string the caller cannot sum or re-localise).
    """

    currency: str
    pending: AffiliateMoney
    available: AffiliateMoney
    paid: AffiliateMoney
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        pending = self.pending.to_dict()

        available = self.available.to_dict()

        paid = self.paid.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "pending": pending,
                "available": available,
                "paid": paid,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_money import AffiliateMoney  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        pending = AffiliateMoney.from_dict(d.pop("pending"))

        available = AffiliateMoney.from_dict(d.pop("available"))

        paid = AffiliateMoney.from_dict(d.pop("paid"))

        affiliate_totals_by_currency_item = cls(
            currency=currency,
            pending=pending,
            available=available,
            paid=paid,
        )

        affiliate_totals_by_currency_item.additional_properties = d
        return affiliate_totals_by_currency_item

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
