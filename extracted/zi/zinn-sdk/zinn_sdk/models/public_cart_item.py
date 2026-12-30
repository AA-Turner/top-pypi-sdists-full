from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_cart_item_interval import PublicCartItemInterval
from ..models.public_cart_item_kind import PublicCartItemKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount
    from ..models.public_cart_item_allowed_years_type_0 import PublicCartItemAllowedYearsType0
    from ..models.public_cart_item_brief_type_0 import PublicCartItemBriefType0
    from ..models.public_cart_plan_domain import PublicCartPlanDomain


T = TypeVar("T", bound="PublicCartItem")


@_attrs_define
class PublicCartItem:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (PublicCartItemKind): `marketplace_package`: one package of a live marketplace listing, bought as a guest —
            the account is created at checkout and the line converts to the signed-in `marketplace_package` cart line; its
            `name` is "Listing — Package". What this line buys. The public funnel sold domain registrations only until
            D-W15-2 put hosting, free trials and machines through the same checkout — a client MUST branch on this rather
            than assuming a domain, or it renders an empty name for half the basket. `extra` joined in 2026-09-09 when
            addons became configurable alongside the plan they are bought with, and it is the one kind whose price may be
            **recurring or one-off** — read `interval` rather than assuming a basket total is a single figure.
        name (str): What the basket should CALL this line: the FQDN for a domain, the machine's name for a server, and
            `""` for a hosting plan (whose title the storefront already holds in its catalogue snapshot — looking it up here
            would be a query per line on every cart read).
        domain_name (str): The full FQDN this item registers; `""` on every non-domain line.
        tld (str): Empty on every non-domain line.
        period_years (int | None): The registration term in years; `null` on every non-domain line.
        interval (PublicCartItemInterval): The recurring cadence of a plan or server line; `""` for a one-off domain
            registration.
        plan_code (str): The catalogue code of the size a `compute_server` line buys (e.g. `zinn_cloud_business`); `""`
            on every other kind.
        extra_code (str): The catalogue code of the service an `extra` line buys; `""` on every other kind. Served
            alongside `name` because this payload looks nothing up per line — without the code and the captured name an
            addon row would render as a price with nothing beside it.
        is_trial (bool): Whether this line is a FREE TRIAL rather than a purchase (a trial takes no card and starts
            immediately). A trial line is priced at **zero**, and a basket that shows 0.00 with no other signal reads as a
            pricing fault: branch on this to label the line and to say "start trial" rather than "pay" on the button beneath
            it.
        domain (None | PublicCartPlanDomain): On a `hosting_plan` line, which domain it is for; `null` on every other
            kind and whenever the visitor has not said yet.

            ⛔ `null` and "an answer of nothing" are different states: the basket has to be able to offer the question again
            rather than assume it was asked.
        included_domain_applied (bool): Whether this line was priced free against the plan's `included_domains`
            allowance — the free domain a hosting plan grants (free year one, on a staff-editable TLD allow-list per plan).

            ⛔ **Branch on this rather than inferring it from "discounted to zero".** That inference is three facts about
            arithmetic standing in for one fact about intent, and it reads any other zero — a promo, a support credit — as
            the customer's free domain. A basket that shows an unexplained 0.00 is not believed; label the line "Free with
            your plan".

            ⭐ Only ONE year is covered however long the term, so on a multi-year registration this is `true` while
            `line_total_minor` is still positive. A client that treats it as "this line is free" will show the wrong price.
        privacy (bool): WHOIS privacy, when the TLD supports it (forced false when it does not).
        unit_amount_minor (int): Server-computed price in minor units — never a client-supplied figure.
        currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
        discount_minor (int):
        line_total_minor (int): Unit price less discount. Tax is added at checkout, not here.
        allowed_years (None | PublicCartItemAllowedYearsType0 | Unset): For a domain line, the terms (years) it can be
            changed to with `updatePublicCartItem` — the extension's own range, served by the engine so the basket, the
            dashboard and the AI read one source. Null on any other line.
        brief (None | PublicCartItemBriefType0 | Unset): A `marketplace_package` line's brief, asked in the basket
            BEFORE payment. `questions` in the `?locale=` language (the listing type's then the seller's, the document the
            sale freezes), `answers` stored for this basket, and `missing` = a required question is unanswered (checkout
            refuses until it is not). Null on every other line and on a package that asks nothing.
        listing_package_id (None | Unset | UUID): The package a `marketplace_package` line sells, for the checkout's tax
            quote (`POST /v1/public/pricing/tax-quote` rates it by the listing's service type); null on every other line
            (L66).
        listed_amount_minor (int | None | Unset): On a marketplace line CHARGED in EUR/GBP, the listed USD price (minor
            units) it was converted from at the locked rate; null on every other line.
        listed_currency (None | str | Unset): The listing currency (`USD`) when `listed_amount_minor` is set, else null.
        region (str | Unset): On a `hosting_plan` line, the data centre its sites will be placed in, as the public city
            slug `GET /v1/catalog/regions` publishes (`helsinki`); `""` when the visitor left it to us, and on every other
            kind. The checkout page shows it and changes it with `updatePublicCartItem`.
        renew_price (MoneyAmount | None | Unset): What ONE more year of this premium name costs, in the line's currency:
            its own renewal price, which is not its purchase price. Null on every ordinary line.
        is_premium (bool | Unset): Bound to a live per-name registrar quote rather than the TLD catalogue. The price
            holds for the availability token's TTL and is re-verified at checkout; a quote that has moved is a `409`, never
            a silent re-charge.
        privacy_amount_minor (int | Unset): How much of `unit_amount_minor` is the WHOIS-privacy extra; `0` when it was
            not bought or the TLD sells none. A guest cart cannot hold a second row for the same name, so privacy is priced
            **into** the domain item here and materialised as its own `privacy_addon` order line at checkout — this field is
            the breakdown that lets the basket show it as the separate purchasable it is.
    """

    id: UUID
    kind: PublicCartItemKind
    name: str
    domain_name: str
    tld: str
    period_years: int | None
    interval: PublicCartItemInterval
    plan_code: str
    extra_code: str
    is_trial: bool
    domain: None | PublicCartPlanDomain
    included_domain_applied: bool
    privacy: bool
    unit_amount_minor: int
    currency: str
    discount_minor: int
    line_total_minor: int
    allowed_years: None | PublicCartItemAllowedYearsType0 | Unset = UNSET
    brief: None | PublicCartItemBriefType0 | Unset = UNSET
    listing_package_id: None | Unset | UUID = UNSET
    listed_amount_minor: int | None | Unset = UNSET
    listed_currency: None | str | Unset = UNSET
    region: str | Unset = UNSET
    renew_price: MoneyAmount | None | Unset = UNSET
    is_premium: bool | Unset = UNSET
    privacy_amount_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.public_cart_item_allowed_years_type_0 import PublicCartItemAllowedYearsType0  # noqa: PLC0415
        from ..models.public_cart_item_brief_type_0 import PublicCartItemBriefType0  # noqa: PLC0415
        from ..models.public_cart_plan_domain import PublicCartPlanDomain  # noqa: PLC0415

        id = str(self.id)

        kind = self.kind.value

        name = self.name

        domain_name = self.domain_name

        tld = self.tld

        period_years: int | None
        period_years = self.period_years

        interval = self.interval.value

        plan_code = self.plan_code

        extra_code = self.extra_code

        is_trial = self.is_trial

        domain: dict[str, Any] | None
        if isinstance(self.domain, PublicCartPlanDomain):
            domain = self.domain.to_dict()
        else:
            domain = self.domain

        included_domain_applied = self.included_domain_applied

        privacy = self.privacy

        unit_amount_minor = self.unit_amount_minor

        currency = self.currency

        discount_minor = self.discount_minor

        line_total_minor = self.line_total_minor

        allowed_years: dict[str, Any] | None | Unset
        if isinstance(self.allowed_years, Unset):
            allowed_years = UNSET
        elif isinstance(self.allowed_years, PublicCartItemAllowedYearsType0):
            allowed_years = self.allowed_years.to_dict()
        else:
            allowed_years = self.allowed_years

        brief: dict[str, Any] | None | Unset
        if isinstance(self.brief, Unset):
            brief = UNSET
        elif isinstance(self.brief, PublicCartItemBriefType0):
            brief = self.brief.to_dict()
        else:
            brief = self.brief

        listing_package_id: None | str | Unset
        if isinstance(self.listing_package_id, Unset):
            listing_package_id = UNSET
        elif isinstance(self.listing_package_id, UUID):
            listing_package_id = str(self.listing_package_id)
        else:
            listing_package_id = self.listing_package_id

        listed_amount_minor: int | None | Unset
        if isinstance(self.listed_amount_minor, Unset):
            listed_amount_minor = UNSET
        else:
            listed_amount_minor = self.listed_amount_minor

        listed_currency: None | str | Unset
        if isinstance(self.listed_currency, Unset):
            listed_currency = UNSET
        else:
            listed_currency = self.listed_currency

        region = self.region

        renew_price: dict[str, Any] | None | Unset
        if isinstance(self.renew_price, Unset):
            renew_price = UNSET
        elif isinstance(self.renew_price, MoneyAmount):
            renew_price = self.renew_price.to_dict()
        else:
            renew_price = self.renew_price

        is_premium = self.is_premium

        privacy_amount_minor = self.privacy_amount_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "name": name,
                "domain_name": domain_name,
                "tld": tld,
                "period_years": period_years,
                "interval": interval,
                "plan_code": plan_code,
                "extra_code": extra_code,
                "is_trial": is_trial,
                "domain": domain,
                "included_domain_applied": included_domain_applied,
                "privacy": privacy,
                "unit_amount_minor": unit_amount_minor,
                "currency": currency,
                "discount_minor": discount_minor,
                "line_total_minor": line_total_minor,
            }
        )
        if allowed_years is not UNSET:
            field_dict["allowed_years"] = allowed_years
        if brief is not UNSET:
            field_dict["brief"] = brief
        if listing_package_id is not UNSET:
            field_dict["listing_package_id"] = listing_package_id
        if listed_amount_minor is not UNSET:
            field_dict["listed_amount_minor"] = listed_amount_minor
        if listed_currency is not UNSET:
            field_dict["listed_currency"] = listed_currency
        if region is not UNSET:
            field_dict["region"] = region
        if renew_price is not UNSET:
            field_dict["renew_price"] = renew_price
        if is_premium is not UNSET:
            field_dict["is_premium"] = is_premium
        if privacy_amount_minor is not UNSET:
            field_dict["privacy_amount_minor"] = privacy_amount_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.public_cart_item_allowed_years_type_0 import PublicCartItemAllowedYearsType0  # noqa: PLC0415
        from ..models.public_cart_item_brief_type_0 import PublicCartItemBriefType0  # noqa: PLC0415
        from ..models.public_cart_plan_domain import PublicCartPlanDomain  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = PublicCartItemKind(d.pop("kind"))

        name = d.pop("name")

        domain_name = d.pop("domain_name")

        tld = d.pop("tld")

        def _parse_period_years(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        period_years = _parse_period_years(d.pop("period_years"))

        interval = PublicCartItemInterval(d.pop("interval"))

        plan_code = d.pop("plan_code")

        extra_code = d.pop("extra_code")

        is_trial = d.pop("is_trial")

        def _parse_domain(data: object) -> None | PublicCartPlanDomain:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                domain_type_1 = PublicCartPlanDomain.from_dict(data)

                return domain_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicCartPlanDomain, data)

        domain = _parse_domain(d.pop("domain"))

        included_domain_applied = d.pop("included_domain_applied")

        privacy = d.pop("privacy")

        unit_amount_minor = d.pop("unit_amount_minor")

        currency = d.pop("currency")

        discount_minor = d.pop("discount_minor")

        line_total_minor = d.pop("line_total_minor")

        def _parse_allowed_years(data: object) -> None | PublicCartItemAllowedYearsType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                allowed_years_type_0 = PublicCartItemAllowedYearsType0.from_dict(data)

                return allowed_years_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicCartItemAllowedYearsType0 | Unset, data)

        allowed_years = _parse_allowed_years(d.pop("allowed_years", UNSET))

        def _parse_brief(data: object) -> None | PublicCartItemBriefType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                brief_type_0 = PublicCartItemBriefType0.from_dict(data)

                return brief_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicCartItemBriefType0 | Unset, data)

        brief = _parse_brief(d.pop("brief", UNSET))

        def _parse_listing_package_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listing_package_id_type_0 = UUID(data)

                return listing_package_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        listing_package_id = _parse_listing_package_id(d.pop("listing_package_id", UNSET))

        def _parse_listed_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        listed_amount_minor = _parse_listed_amount_minor(d.pop("listed_amount_minor", UNSET))

        def _parse_listed_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        listed_currency = _parse_listed_currency(d.pop("listed_currency", UNSET))

        region = d.pop("region", UNSET)

        def _parse_renew_price(data: object) -> MoneyAmount | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renew_price_type_0 = MoneyAmount.from_dict(data)

                return renew_price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None | Unset, data)

        renew_price = _parse_renew_price(d.pop("renew_price", UNSET))

        is_premium = d.pop("is_premium", UNSET)

        privacy_amount_minor = d.pop("privacy_amount_minor", UNSET)

        public_cart_item = cls(
            id=id,
            kind=kind,
            name=name,
            domain_name=domain_name,
            tld=tld,
            period_years=period_years,
            interval=interval,
            plan_code=plan_code,
            extra_code=extra_code,
            is_trial=is_trial,
            domain=domain,
            included_domain_applied=included_domain_applied,
            privacy=privacy,
            unit_amount_minor=unit_amount_minor,
            currency=currency,
            discount_minor=discount_minor,
            line_total_minor=line_total_minor,
            allowed_years=allowed_years,
            brief=brief,
            listing_package_id=listing_package_id,
            listed_amount_minor=listed_amount_minor,
            listed_currency=listed_currency,
            region=region,
            renew_price=renew_price,
            is_premium=is_premium,
            privacy_amount_minor=privacy_amount_minor,
        )

        public_cart_item.additional_properties = d
        return public_cart_item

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
