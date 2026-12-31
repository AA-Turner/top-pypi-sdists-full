from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_storage_offer_code import SiteStorageOfferCode

if TYPE_CHECKING:
    from ..models.site_storage_plan_suggestion import SiteStoragePlanSuggestion
    from ..models.site_storage_refusal import SiteStorageRefusal


T = TypeVar("T", bound="SiteStorageOffer")


@_attrs_define
class SiteStorageOffer:
    """One extra storage pack on sale for this site.

    Attributes:
        code (SiteStorageOfferCode):
        gb (int):
        inodes (int):
        price_minor (int): The monthly price in the caller's currency, in minor units.
        currency (str):
        first_charge_minor (int): What buying it today charges — prorated to `renews_on`.
        first_charge_gross_minor (int): `first_charge_minor` with the tax this buyer pays on it: the amount actually
            taken today, shown to the customer and checked against the wallet.
        renews_on (datetime.date): When it first renews at `price_minor` (the plan's renewal day).
        prorated (bool):
        can_buy (bool):
        refusal_code (None | str): `not_on_sale`, `on_trial` (a free trial: extra storage comes with a paid plan),
            `own_server` (the site runs on the customer's own server and uses its disk), `not_in_good_standing`,
            `not_enforceable`, `no_base_limit`, `unlimited`, `box_full`, `capacity_unknown`, or null.
        refusal (None | SiteStorageRefusal):
        move_available (bool): True when `box_full` and another server can take the site and the pack.
        move_region (str):
        plan_suggestion (None | SiteStoragePlanSuggestion):
    """

    code: SiteStorageOfferCode
    gb: int
    inodes: int
    price_minor: int
    currency: str
    first_charge_minor: int
    first_charge_gross_minor: int
    renews_on: datetime.date
    prorated: bool
    can_buy: bool
    refusal_code: None | str
    refusal: None | SiteStorageRefusal
    move_available: bool
    move_region: str
    plan_suggestion: None | SiteStoragePlanSuggestion

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_storage_plan_suggestion import SiteStoragePlanSuggestion  # noqa: PLC0415
        from ..models.site_storage_refusal import SiteStorageRefusal  # noqa: PLC0415

        code = self.code.value

        gb = self.gb

        inodes = self.inodes

        price_minor = self.price_minor

        currency = self.currency

        first_charge_minor = self.first_charge_minor

        first_charge_gross_minor = self.first_charge_gross_minor

        renews_on = self.renews_on.isoformat()

        prorated = self.prorated

        can_buy = self.can_buy

        refusal_code: None | str
        refusal_code = self.refusal_code

        refusal: dict[str, Any] | None
        if isinstance(self.refusal, SiteStorageRefusal):
            refusal = self.refusal.to_dict()
        else:
            refusal = self.refusal

        move_available = self.move_available

        move_region = self.move_region

        plan_suggestion: dict[str, Any] | None
        if isinstance(self.plan_suggestion, SiteStoragePlanSuggestion):
            plan_suggestion = self.plan_suggestion.to_dict()
        else:
            plan_suggestion = self.plan_suggestion

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "gb": gb,
                "inodes": inodes,
                "price_minor": price_minor,
                "currency": currency,
                "first_charge_minor": first_charge_minor,
                "first_charge_gross_minor": first_charge_gross_minor,
                "renews_on": renews_on,
                "prorated": prorated,
                "can_buy": can_buy,
                "refusal_code": refusal_code,
                "refusal": refusal,
                "move_available": move_available,
                "move_region": move_region,
                "plan_suggestion": plan_suggestion,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_storage_plan_suggestion import SiteStoragePlanSuggestion  # noqa: PLC0415
        from ..models.site_storage_refusal import SiteStorageRefusal  # noqa: PLC0415

        d = dict(src_dict)
        code = SiteStorageOfferCode(d.pop("code"))

        gb = d.pop("gb")

        inodes = d.pop("inodes")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        first_charge_minor = d.pop("first_charge_minor")

        first_charge_gross_minor = d.pop("first_charge_gross_minor")

        renews_on = datetime.date.fromisoformat(d.pop("renews_on"))

        prorated = d.pop("prorated")

        can_buy = d.pop("can_buy")

        def _parse_refusal_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal_code = _parse_refusal_code(d.pop("refusal_code"))

        def _parse_refusal(data: object) -> None | SiteStorageRefusal:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refusal_type_1 = SiteStorageRefusal.from_dict(data)

                return refusal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteStorageRefusal, data)

        refusal = _parse_refusal(d.pop("refusal"))

        move_available = d.pop("move_available")

        move_region = d.pop("move_region")

        def _parse_plan_suggestion(data: object) -> None | SiteStoragePlanSuggestion:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_suggestion_type_1 = SiteStoragePlanSuggestion.from_dict(data)

                return plan_suggestion_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteStoragePlanSuggestion, data)

        plan_suggestion = _parse_plan_suggestion(d.pop("plan_suggestion"))

        site_storage_offer = cls(
            code=code,
            gb=gb,
            inodes=inodes,
            price_minor=price_minor,
            currency=currency,
            first_charge_minor=first_charge_minor,
            first_charge_gross_minor=first_charge_gross_minor,
            renews_on=renews_on,
            prorated=prorated,
            can_buy=can_buy,
            refusal_code=refusal_code,
            refusal=refusal,
            move_available=move_available,
            move_region=move_region,
            plan_suggestion=plan_suggestion,
        )

        return site_storage_offer
