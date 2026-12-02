from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transfer_addon_code import TransferAddonCode
from ..models.transfer_aftercare_code import TransferAftercareCode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.transfer_quote_prices_minor import TransferQuotePricesMinor


T = TypeVar("T", bound="TransferQuote")


@_attrs_define
class TransferQuote:
    """
    Attributes:
        price_amount_minor (int):
        currency (str):
        price_usd_minor (int):
        minimum_applied (bool): The move priced below the minimum, so the minimum is charged.
        entity_total (int):
        addons (list[TransferAddonCode]):
        aftercare (TransferAftercareCode): Free re-runs after the move — standard 1 in 14 days, extended 2 in 28,
            premium 3 in 60.
        aftercare_reruns (int):
        aftercare_days (int):
        can_build_target (bool): We can build the new store on our hosting for this target.
        prices_minor (TransferQuotePricesMinor | Unset): This move's price in every currency the engine sells in (ISO
            code -> integer minor units, USD included), each equal to `price_amount_minor` of the same quote asked in that
            currency: what checkout charges. Lets a cached page show any visitor's currency without converting in the
            browser. A currency with no stored FX rate is absent, never filled with the USD figure.
        priced_at (datetime.datetime | None | Unset):
    """

    price_amount_minor: int
    currency: str
    price_usd_minor: int
    minimum_applied: bool
    entity_total: int
    addons: list[TransferAddonCode]
    aftercare: TransferAftercareCode
    aftercare_reruns: int
    aftercare_days: int
    can_build_target: bool
    prices_minor: TransferQuotePricesMinor | Unset = UNSET
    priced_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        price_amount_minor = self.price_amount_minor

        currency = self.currency

        price_usd_minor = self.price_usd_minor

        minimum_applied = self.minimum_applied

        entity_total = self.entity_total

        addons = []
        for addons_item_data in self.addons:
            addons_item = addons_item_data.value
            addons.append(addons_item)

        aftercare = self.aftercare.value

        aftercare_reruns = self.aftercare_reruns

        aftercare_days = self.aftercare_days

        can_build_target = self.can_build_target

        prices_minor: dict[str, Any] | Unset = UNSET
        if not isinstance(self.prices_minor, Unset):
            prices_minor = self.prices_minor.to_dict()

        priced_at: None | str | Unset
        if isinstance(self.priced_at, Unset):
            priced_at = UNSET
        elif isinstance(self.priced_at, datetime.datetime):
            priced_at = self.priced_at.isoformat()
        else:
            priced_at = self.priced_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "price_amount_minor": price_amount_minor,
                "currency": currency,
                "price_usd_minor": price_usd_minor,
                "minimum_applied": minimum_applied,
                "entity_total": entity_total,
                "addons": addons,
                "aftercare": aftercare,
                "aftercare_reruns": aftercare_reruns,
                "aftercare_days": aftercare_days,
                "can_build_target": can_build_target,
            }
        )
        if prices_minor is not UNSET:
            field_dict["prices_minor"] = prices_minor
        if priced_at is not UNSET:
            field_dict["priced_at"] = priced_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.transfer_quote_prices_minor import TransferQuotePricesMinor  # noqa: PLC0415

        d = dict(src_dict)
        price_amount_minor = d.pop("price_amount_minor")

        currency = d.pop("currency")

        price_usd_minor = d.pop("price_usd_minor")

        minimum_applied = d.pop("minimum_applied")

        entity_total = d.pop("entity_total")

        addons = []
        _addons = d.pop("addons")
        for addons_item_data in _addons:
            addons_item = TransferAddonCode(addons_item_data)

            addons.append(addons_item)

        aftercare = TransferAftercareCode(d.pop("aftercare"))

        aftercare_reruns = d.pop("aftercare_reruns")

        aftercare_days = d.pop("aftercare_days")

        can_build_target = d.pop("can_build_target")

        _prices_minor = d.pop("prices_minor", UNSET)
        prices_minor: TransferQuotePricesMinor | Unset
        if isinstance(_prices_minor, Unset):
            prices_minor = UNSET
        else:
            prices_minor = TransferQuotePricesMinor.from_dict(_prices_minor)

        def _parse_priced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                priced_at_type_0 = datetime.datetime.fromisoformat(data)

                return priced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        priced_at = _parse_priced_at(d.pop("priced_at", UNSET))

        transfer_quote = cls(
            price_amount_minor=price_amount_minor,
            currency=currency,
            price_usd_minor=price_usd_minor,
            minimum_applied=minimum_applied,
            entity_total=entity_total,
            addons=addons,
            aftercare=aftercare,
            aftercare_reruns=aftercare_reruns,
            aftercare_days=aftercare_days,
            can_build_target=can_build_target,
            prices_minor=prices_minor,
            priced_at=priced_at,
        )

        transfer_quote.additional_properties = d
        return transfer_quote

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
