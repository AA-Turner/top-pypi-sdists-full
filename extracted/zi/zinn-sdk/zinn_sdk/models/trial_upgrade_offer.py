from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.trial_upgrade_offer_interval import TrialUpgradeOfferInterval
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.trial_upgrade_offer_terms_item import TrialUpgradeOfferTermsItem


T = TypeVar("T", bound="TrialUpgradeOffer")


@_attrs_define
class TrialUpgradeOffer:
    """A priced upgrade offer for a trialling customer (row 3).
    ⛔ This is **not** `TrialTemplate.converts_to`, which arms *automatic* conversion at expiry and is NULL on every
    template by owner decision. The offer is a button a human clicks; the other is a charge nobody clicks. They were one
    column and are now two, because populating that column to label a button would have armed auto-billing platform-wide
    with nothing looking wrong.

        Attributes:
            plan_code (str):
            plan_name (str):
            plan_version_id (UUID):
            interval (TrialUpgradeOfferInterval):
            price_minor (int): Integer minor units of `price_currency` (§2.8 — money is never a float).
            price_currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
            terms (list[TrialUpgradeOfferTermsItem] | Unset): P1-071 (4). The plan's monthly and annual prices in
                `price_currency`, in that order; a term with no price in that currency is left out (never quoted in somebody
                else's money). The annual entry is what `?interval=annual` checks out.
            annual_saving_minor (int | None | Unset): `12 × monthly − annual` in minor units, or `null` when either term is
                missing or the annual price saves nothing.
            annual_free_domain (bool | Unset): The annual term carries a free first-year domain (the plan includes a domain;
                P1-100: annual plans only, a monthly plan never grants it).
    """

    plan_code: str
    plan_name: str
    plan_version_id: UUID
    interval: TrialUpgradeOfferInterval
    price_minor: int
    price_currency: str
    terms: list[TrialUpgradeOfferTermsItem] | Unset = UNSET
    annual_saving_minor: int | None | Unset = UNSET
    annual_free_domain: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        plan_version_id = str(self.plan_version_id)

        interval = self.interval.value

        price_minor = self.price_minor

        price_currency = self.price_currency

        terms: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.terms, Unset):
            terms = []
            for terms_item_data in self.terms:
                terms_item = terms_item_data.to_dict()
                terms.append(terms_item)

        annual_saving_minor: int | None | Unset
        if isinstance(self.annual_saving_minor, Unset):
            annual_saving_minor = UNSET
        else:
            annual_saving_minor = self.annual_saving_minor

        annual_free_domain = self.annual_free_domain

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
        if terms is not UNSET:
            field_dict["terms"] = terms
        if annual_saving_minor is not UNSET:
            field_dict["annual_saving_minor"] = annual_saving_minor
        if annual_free_domain is not UNSET:
            field_dict["annual_free_domain"] = annual_free_domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.trial_upgrade_offer_terms_item import TrialUpgradeOfferTermsItem  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        plan_version_id = UUID(d.pop("plan_version_id"))

        interval = TrialUpgradeOfferInterval(d.pop("interval"))

        price_minor = d.pop("price_minor")

        price_currency = d.pop("price_currency")

        _terms = d.pop("terms", UNSET)
        terms: list[TrialUpgradeOfferTermsItem] | Unset = UNSET
        if _terms is not UNSET:
            terms = []
            for terms_item_data in _terms:
                terms_item = TrialUpgradeOfferTermsItem.from_dict(terms_item_data)

                terms.append(terms_item)

        def _parse_annual_saving_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        annual_saving_minor = _parse_annual_saving_minor(d.pop("annual_saving_minor", UNSET))

        annual_free_domain = d.pop("annual_free_domain", UNSET)

        trial_upgrade_offer = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            plan_version_id=plan_version_id,
            interval=interval,
            price_minor=price_minor,
            price_currency=price_currency,
            terms=terms,
            annual_saving_minor=annual_saving_minor,
            annual_free_domain=annual_free_domain,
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
