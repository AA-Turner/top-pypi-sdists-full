from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.converted_purse import ConvertedPurse


T = TypeVar("T", bound="BillingCurrencyChangeResult")


@_attrs_define
class BillingCurrencyChangeResult:
    """Everything the change did. ⛔⛔ Every field is here because the alternative is a silent partial: a result reporting
    only what succeeded is indistinguishable from one that could not see the rest. `subscriptions_unpriced` and
    `invoices_left_in_old_currency` must reach the screen — they are the parts a customer would otherwise meet on a
    bill.

        Attributes:
            dry_run (bool): True when nothing was applied.
            from_currency (str):
            to_currency (str):
            rate (str): Units of `to_currency` per unit of `from_currency`, to ten decimal places. ⛔ A **string**: JSON has
                no decimal type, and a float here would be the one place in this path that breaks §2.8 — on the number every
                other figure was derived from. Example: 0.9240000000.
            converted (list[ConvertedPurse]): The purses that moved. A purse whose balance rounds to zero in the target
                currency is **left alone** and is absent here — debiting it would destroy the customer's credit.
            subscriptions_repriced (int): Live subscriptions now priced from the catalogue in the new currency.
            subscriptions_unpriced (int): Live subscriptions whose plan has **no** price in the target currency. Left
                untouched in their original currency — never converted, never zeroed.
            invoices_left_in_old_currency (int): Issued invoices keeping the old currency, by design. Includes any still
                due.
    """

    dry_run: bool
    from_currency: str
    to_currency: str
    rate: str
    converted: list[ConvertedPurse]
    subscriptions_repriced: int
    subscriptions_unpriced: int
    invoices_left_in_old_currency: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dry_run = self.dry_run

        from_currency = self.from_currency

        to_currency = self.to_currency

        rate = self.rate

        converted = []
        for converted_item_data in self.converted:
            converted_item = converted_item_data.to_dict()
            converted.append(converted_item)

        subscriptions_repriced = self.subscriptions_repriced

        subscriptions_unpriced = self.subscriptions_unpriced

        invoices_left_in_old_currency = self.invoices_left_in_old_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dry_run": dry_run,
                "from_currency": from_currency,
                "to_currency": to_currency,
                "rate": rate,
                "converted": converted,
                "subscriptions_repriced": subscriptions_repriced,
                "subscriptions_unpriced": subscriptions_unpriced,
                "invoices_left_in_old_currency": invoices_left_in_old_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.converted_purse import ConvertedPurse  # noqa: PLC0415

        d = dict(src_dict)
        dry_run = d.pop("dry_run")

        from_currency = d.pop("from_currency")

        to_currency = d.pop("to_currency")

        rate = d.pop("rate")

        converted = []
        _converted = d.pop("converted")
        for converted_item_data in _converted:
            converted_item = ConvertedPurse.from_dict(converted_item_data)

            converted.append(converted_item)

        subscriptions_repriced = d.pop("subscriptions_repriced")

        subscriptions_unpriced = d.pop("subscriptions_unpriced")

        invoices_left_in_old_currency = d.pop("invoices_left_in_old_currency")

        billing_currency_change_result = cls(
            dry_run=dry_run,
            from_currency=from_currency,
            to_currency=to_currency,
            rate=rate,
            converted=converted,
            subscriptions_repriced=subscriptions_repriced,
            subscriptions_unpriced=subscriptions_unpriced,
            invoices_left_in_old_currency=invoices_left_in_old_currency,
        )

        billing_currency_change_result.additional_properties = d
        return billing_currency_change_result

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
