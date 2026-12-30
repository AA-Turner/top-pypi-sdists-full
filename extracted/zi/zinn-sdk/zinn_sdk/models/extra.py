from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.extra_fulfilment_type import ExtraFulfilmentType
from ..models.extra_interval import ExtraInterval
from ..models.extra_scope_type_1 import ExtraScopeType1
from ..models.extra_scope_type_2_type_1 import ExtraScopeType2Type1
from ..models.extra_scope_type_3_type_1 import ExtraScopeType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.extra_seo_terms import ExtraSeoTerms
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="Extra")


@_attrs_define
class Extra:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        code (str):
        name (str):
        description (str):
        category (str):
        fulfilment_type (ExtraFulfilmentType): How an extra is delivered.
        interval (ExtraInterval): One-off charge or a recurring subscription. `annual` is a PURCHASE term only — an SEO
            tool bought twelve months at a time at V1's yearly saving (D19, 2026-09-25). No catalogue row carries it.
        price (MoneyAmount): A money value — integer minor units + an ISO 4217 code.
        sla_hours (int | None):
        product_lines (list[str]): Product-line codes this extra is offered on; empty = all lines.
        is_active (bool):
        requires_site (bool): Whether this extra acts on **one site** and therefore cannot be fulfilled unless the
            purchase names a `site_id`. A storefront must ask which site *before* charging: the fulfilment handler refuses a
            purchase with no site, so buying one account-level takes the money and refunds it minutes later.

            Derived from the fulfilment driver registry, so it cannot drift from what the handler actually requires.
            Example: True.
        scope (ExtraScopeType1 | ExtraScopeType2Type1 | ExtraScopeType3Type1 | None): What the add-on is bought **by** —
            the unit of sale. `account` means one per organisation, so owning it once means it cannot be bought again.
            `site` means one per hosted site: owning it for one site says nothing about another, and the customer may buy it
            again. `domain` means one per zone (Premium DNS).

            ⛔ NOT a synonym for `requires_site`, and the two disagree on purpose. That flag answers a charge-safety question
            — "will this refund if nobody names a site?" — and is read from the fulfilment registry, so it is `false` for
            every staff-fulfilled row including Malware Cleanup, SSL Setup and Managed Migration, all of which are sold per
            site. It is also `true` for Premium DNS, which is sold per domain. Neither direction of the implication holds.

            A storefront needs this to answer "do they already own it?", because an org-wide ownership check is wrong for
            every row that is not `account`-scoped: it hides the upsell and the customer cannot buy a thing they want for a
            second site.

            `null` for a category the platform has not classified. Serialised rather than omitted so a client can tell
            "account-scoped" from "we do not know" and degrade honestly rather than assuming. Example: site.
        sort_order (int): The operator's merchandising order for this add-on within its category, set in the staff
            console. Lower sorts first; ties fall back to price ascending, then name.

            A storefront must honour this rather than sorting by price, because a category can hold a base product AND a
            top-up that extends it: `private_network` holds a $24 network and a $10 five-seat pack, so price-ascending
            advertises the seats above the thing they are seats for. `premium_dns` holds retail, fleet and reseller pricing
            for one product, and price-ascending shows the reseller wholesale rate first to everybody. Example: 35.
        cadence_days (int | None): For a recurring product that RUNS on a schedule, how many days pass between automatic
            runs. This is what lets a storefront answer "how often does it run for that price" *before* anybody buys, rather
            than only after a subscription exists.

            `null` for everything without a schedule, which is most of the catalogue: a one-off job has no cadence, and a
            monthly *entitlement* such as Priority Support is not something that runs. A default would put a confident,
            wrong frequency on rows nobody has considered.

            Read from the same constant the sweep honours, so a card cannot advertise a cadence the engine does not keep.
            Example: 30.
        seo_terms (ExtraSeoTerms | None | Unset): The yearly price and 3-tool bundle of an **SEO tool**, priced by the
            engine so no screen types a percentage. `null` on every row that is not an SEO tool.
        ask_provider (bool | Unset): `true` when this add-on is arranged through the account's own provider: show "Ask
            your provider" instead of the price and the buy button. Ordering it directly is refused with
            `refusal.reseller.extraNotResold`. Add-ons already bought are unaffected. Example: False.
    """

    id: UUID
    code: str
    name: str
    description: str
    category: str
    fulfilment_type: ExtraFulfilmentType
    interval: ExtraInterval
    price: MoneyAmount
    sla_hours: int | None
    product_lines: list[str]
    is_active: bool
    requires_site: bool
    scope: ExtraScopeType1 | ExtraScopeType2Type1 | ExtraScopeType3Type1 | None
    sort_order: int
    cadence_days: int | None
    seo_terms: ExtraSeoTerms | None | Unset = UNSET
    ask_provider: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.extra_seo_terms import ExtraSeoTerms  # noqa: PLC0415

        id = str(self.id)

        code = self.code

        name = self.name

        description = self.description

        category = self.category

        fulfilment_type = self.fulfilment_type.value

        interval = self.interval.value

        price = self.price.to_dict()

        sla_hours: int | None
        sla_hours = self.sla_hours

        product_lines = self.product_lines

        is_active = self.is_active

        requires_site = self.requires_site

        scope: None | str
        if isinstance(self.scope, ExtraScopeType1):
            scope = self.scope.value
        elif isinstance(self.scope, ExtraScopeType2Type1):
            scope = self.scope.value
        elif isinstance(self.scope, ExtraScopeType3Type1):
            scope = self.scope.value
        else:
            scope = self.scope

        sort_order = self.sort_order

        cadence_days: int | None
        cadence_days = self.cadence_days

        seo_terms: dict[str, Any] | None | Unset
        if isinstance(self.seo_terms, Unset):
            seo_terms = UNSET
        elif isinstance(self.seo_terms, ExtraSeoTerms):
            seo_terms = self.seo_terms.to_dict()
        else:
            seo_terms = self.seo_terms

        ask_provider = self.ask_provider

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "name": name,
                "description": description,
                "category": category,
                "fulfilment_type": fulfilment_type,
                "interval": interval,
                "price": price,
                "sla_hours": sla_hours,
                "product_lines": product_lines,
                "is_active": is_active,
                "requires_site": requires_site,
                "scope": scope,
                "sort_order": sort_order,
                "cadence_days": cadence_days,
            }
        )
        if seo_terms is not UNSET:
            field_dict["seo_terms"] = seo_terms
        if ask_provider is not UNSET:
            field_dict["ask_provider"] = ask_provider

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra_seo_terms import ExtraSeoTerms  # noqa: PLC0415
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        name = d.pop("name")

        description = d.pop("description")

        category = d.pop("category")

        fulfilment_type = ExtraFulfilmentType(d.pop("fulfilment_type"))

        interval = ExtraInterval(d.pop("interval"))

        price = MoneyAmount.from_dict(d.pop("price"))

        def _parse_sla_hours(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        sla_hours = _parse_sla_hours(d.pop("sla_hours"))

        product_lines = cast(list[str], d.pop("product_lines"))

        is_active = d.pop("is_active")

        requires_site = d.pop("requires_site")

        def _parse_scope(data: object) -> ExtraScopeType1 | ExtraScopeType2Type1 | ExtraScopeType3Type1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_1 = ExtraScopeType1(data)

                return scope_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_2_type_1 = ExtraScopeType2Type1(data)

                return scope_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_3_type_1 = ExtraScopeType3Type1(data)

                return scope_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExtraScopeType1 | ExtraScopeType2Type1 | ExtraScopeType3Type1 | None, data)

        scope = _parse_scope(d.pop("scope"))

        sort_order = d.pop("sort_order")

        def _parse_cadence_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cadence_days = _parse_cadence_days(d.pop("cadence_days"))

        def _parse_seo_terms(data: object) -> ExtraSeoTerms | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                seo_terms_type_0 = ExtraSeoTerms.from_dict(data)

                return seo_terms_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExtraSeoTerms | None | Unset, data)

        seo_terms = _parse_seo_terms(d.pop("seo_terms", UNSET))

        ask_provider = d.pop("ask_provider", UNSET)

        extra = cls(
            id=id,
            code=code,
            name=name,
            description=description,
            category=category,
            fulfilment_type=fulfilment_type,
            interval=interval,
            price=price,
            sla_hours=sla_hours,
            product_lines=product_lines,
            is_active=is_active,
            requires_site=requires_site,
            scope=scope,
            sort_order=sort_order,
            cadence_days=cadence_days,
            seo_terms=seo_terms,
            ask_provider=ask_provider,
        )

        extra.additional_properties = d
        return extra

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
