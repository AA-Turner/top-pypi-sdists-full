from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.trial_upgrade_offer_interval import TrialUpgradeOfferInterval

T = TypeVar("T", bound="TrialUpgradeOffer")


@_attrs_define
class TrialUpgradeOffer:
    """A priced upgrade offer for a trialling customer (docs/20 §1c.2 row 3).
    ⛔ This is **not** `TrialTemplate.converts_to`, which arms *automatic* conversion at expiry and is NULL on every
    template by owner decision (docs/20 §1b). The offer is a button a human clicks; the other is a charge nobody clicks.
    They were one column and are now two, because populating that column to label a button would have armed auto-billing
    platform-wide with nothing looking wrong.

        Attributes:
            plan_code (str):
            plan_name (str):
            plan_version_id (UUID):
            interval (TrialUpgradeOfferInterval):
            price_minor (int): Integer minor units of `price_currency` (§2.8 — money is never a float).
            price_currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
    """

    plan_code: str
    plan_name: str
    plan_version_id: UUID
    interval: TrialUpgradeOfferInterval
    price_minor: int
    price_currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        plan_version_id = str(self.plan_version_id)

        interval = self.interval.value

        price_minor = self.price_minor

        price_currency = self.price_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "plan_version_id": plan_version_id,
                "interval": interval,
                "price_minor": price_minor,
                "price_currency": price_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        plan_version_id = UUID(d.pop("plan_version_id"))

        interval = TrialUpgradeOfferInterval(d.pop("interval"))

        price_minor = d.pop("price_minor")

        price_currency = d.pop("price_currency")

        trial_upgrade_offer = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            plan_version_id=plan_version_id,
            interval=interval,
            price_minor=price_minor,
            price_currency=price_currency,
        )

        trial_upgrade_offer.additional_properties = d
        return trial_upgrade_offer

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
