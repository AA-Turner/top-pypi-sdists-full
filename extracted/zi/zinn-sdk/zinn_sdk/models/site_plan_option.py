from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_plan_option_direction import SitePlanOptionDirection
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_plan_option_blocked_detail import SitePlanOptionBlockedDetail
    from ..models.site_plan_quote import SitePlanQuote


T = TypeVar("T", bound="SitePlanOption")


@_attrs_define
class SitePlanOption:
    """One catalogue plan, already scored against this site. A refusal is a **code**, never a sentence: the engine sends no
    prose a customer reads, because it would be one language on every screen that renders it.

        Attributes:
            plan_code (str): The plan's code in our catalogue.
            plan_name (str): The plan's name as the catalogue publishes it.
            plan_version_id (str): The priced version of the plan, and what `changeSitePlan` names. A plan code is not
                enough: prices are versioned, and the customer agreed to a version.
            package_type (str): The vendor package type this plan resolves to, or `""` when it names none — which is **every
                plan on our own fleet**, where there is no vendor template and the plan is its entitlement set. A client must
                not read `""` as an error or as "unknown": it is the ordinary value on the platform that carries 79 of the 122
                live plan versions.
            package_type_label (str): The package type's own label, or `""` when the type is unknown to us.
            price_minor (int): The plan's period price in minor units. On the current plan (`direction` `same`) it is what
                this subscription pays (its locked, discounted or comped price), never the catalogue list price, so it always
                equals `current.price_minor`.
            currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
            interval (str): The billing interval the price is for. Example: month.
            direction (SitePlanOptionDirection): Where this plan sits relative to the site's current one. `same` is the plan
                the site is already on: it is listed and marked, and never eligible, because a "change" to the same package type
                would mint an order for nothing.
            eligible (bool): Whether `changeSitePlan` would accept this option.
            blocked_reason (str): Why it is not eligible, as a **stable code** the client localises — `no_price`,
                `no_package_type`, `unknown_package_type`, `different_target`, `platform_mismatch`, `usage_exceeds`,
                `account_over_limit`, `renewal_unpaid` (: a renewal is unpaid, so only a cheaper plan may be chosen, pay the
                renewal first to move to this one). Empty when the option is eligible, and empty for the plan the site is
                already on.

                ⛔ `usage_exceeds` and `account_over_limit` are **two different refusals and are deliberately not merged**.
                `usage_exceeds` is about **this site** and is read live from the vendor — too many databases, FTP accounts or
                subdomains for the target package type. `account_over_limit` is about **the whole account** and is read from
                stored rows — too many sites, mailboxes, mailbox storage or disk for the plan being applied, anywhere in the
                org's subtree. The customer's next action differs: the first is fixed on this site's screen, the second may mean
                deleting a different site entirely. Collapsing them would send somebody to look in the wrong place.
            blocked_detail (SitePlanOptionBlockedDetail): The numbers behind `usage_exceeds` **and** `account_over_limit`,
                keyed by the limit's identifier, each with `in_use` and `allowed`. Empty for every other reason. It exists so
                the screen can say *which* limit and by how much, rather than "you are using too much".

                ⛔ For an account-wide limit that is **per-site** (`disk_gb`, `mysql_databases`, `ftp_users`, `subdomains` are
                pushed to each package, so several sites can breach the same limit at once) the entry carries the **worst**
                breach rather than an arbitrary one, so two identical requests do not report different numbers depending on row
                order. The refusal from `changeSitePlan` names every breached site.
            losing (list[str]): Capabilities the site has today that the target package type does not include. Stable
                identifiers the client localises, not prose.
            quote (None | SitePlanQuote): What this change would cost. Null for an option that is not eligible — there is no
                honest figure to state for a change that will be refused.
            lve_tier (str | Unset): The LVE performance rung (a `lve_ladder` key) the site would run on from this plan,
                before its box floor and boosts. Blank when it could not be read.
            stops_domains (list[str] | Unset): Zinn® Deploy only: the app's own domains that stop answering on this plan,
                because the plan does not include them (the free plan). They stay saved and work again on a paid plan. Empty for
                every other plan. While it is not empty, the change is refused (`422`, `refusal.planChange.domainsStop`) unless
                `accept_domain_stop` is `true`. Example: ['shop.example.com'].
            kept_address (str | Unset): The free address the app keeps when `stops_domains` is not empty; otherwise `""`.
    """

    plan_code: str
    plan_name: str
    plan_version_id: str
    package_type: str
    package_type_label: str
    price_minor: int
    currency: str
    interval: str
    direction: SitePlanOptionDirection
    eligible: bool
    blocked_reason: str
    blocked_detail: SitePlanOptionBlockedDetail
    losing: list[str]
    quote: None | SitePlanQuote
    lve_tier: str | Unset = UNSET
    stops_domains: list[str] | Unset = UNSET
    kept_address: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_plan_quote import SitePlanQuote  # noqa: PLC0415

        plan_code = self.plan_code

        plan_name = self.plan_name

        plan_version_id = self.plan_version_id

        package_type = self.package_type

        package_type_label = self.package_type_label

        price_minor = self.price_minor

        currency = self.currency

        interval = self.interval

        direction = self.direction.value

        eligible = self.eligible

        blocked_reason = self.blocked_reason

        blocked_detail = self.blocked_detail.to_dict()

        losing = self.losing

        quote: dict[str, Any] | None
        if isinstance(self.quote, SitePlanQuote):
            quote = self.quote.to_dict()
        else:
            quote = self.quote

        lve_tier = self.lve_tier

        stops_domains: list[str] | Unset = UNSET
        if not isinstance(self.stops_domains, Unset):
            stops_domains = self.stops_domains

        kept_address = self.kept_address

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "plan_version_id": plan_version_id,
                "package_type": package_type,
                "package_type_label": package_type_label,
                "price_minor": price_minor,
                "currency": currency,
                "interval": interval,
                "direction": direction,
                "eligible": eligible,
                "blocked_reason": blocked_reason,
                "blocked_detail": blocked_detail,
                "losing": losing,
                "quote": quote,
            }
        )
        if lve_tier is not UNSET:
            field_dict["lve_tier"] = lve_tier
        if stops_domains is not UNSET:
            field_dict["stops_domains"] = stops_domains
        if kept_address is not UNSET:
            field_dict["kept_address"] = kept_address

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_plan_option_blocked_detail import SitePlanOptionBlockedDetail  # noqa: PLC0415
        from ..models.site_plan_quote import SitePlanQuote  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        plan_version_id = d.pop("plan_version_id")

        package_type = d.pop("package_type")

        package_type_label = d.pop("package_type_label")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        direction = SitePlanOptionDirection(d.pop("direction"))

        eligible = d.pop("eligible")

        blocked_reason = d.pop("blocked_reason")

        blocked_detail = SitePlanOptionBlockedDetail.from_dict(d.pop("blocked_detail"))

        losing = cast(list[str], d.pop("losing"))

        def _parse_quote(data: object) -> None | SitePlanQuote:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                quote_type_1 = SitePlanQuote.from_dict(data)

                return quote_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SitePlanQuote, data)

        quote = _parse_quote(d.pop("quote"))

        lve_tier = d.pop("lve_tier", UNSET)

        stops_domains = cast(list[str], d.pop("stops_domains", UNSET))

        kept_address = d.pop("kept_address", UNSET)

        site_plan_option = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            plan_version_id=plan_version_id,
            package_type=package_type,
            package_type_label=package_type_label,
            price_minor=price_minor,
            currency=currency,
            interval=interval,
            direction=direction,
            eligible=eligible,
            blocked_reason=blocked_reason,
            blocked_detail=blocked_detail,
            losing=losing,
            quote=quote,
            lve_tier=lve_tier,
            stops_domains=stops_domains,
            kept_address=kept_address,
        )

        return site_plan_option
