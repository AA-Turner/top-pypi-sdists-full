from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_plan_coverage import SitePlanCoverage
    from ..models.site_plan_option import SitePlanOption


T = TypeVar("T", bound="SitePlanChoices")


@_attrs_define
class SitePlanChoices:
    """Every plan a site could move to, priced, with each refusal already applied.

    Attributes:
        current (None | SitePlanOption): The plan the site is on now. Null when the site's package type matches no plan
            in our catalogue, which is a real state and not an error.
        options (list[SitePlanOption]): The plans the site could move to, each already scored.
        changeable (bool): Whether the surface is open at all for this site.
        reason (str): Why the whole surface is closed, as a **code** — `subscription_not_live` when the governing
            subscription is cancelled or expired and so is not a sale to change, `renewal_unpaid` when that subscription
            owes an unpaid renewal (pay first: pay it, then change plan), `no_eligible_plan` when nothing in the catalogue
            is a legal move. Empty when it is open.

            ⛔ `shared_subscription` is **retired** and this field never carries it again. It closed the surface whenever a
            subscription covered more than one site, which is what a multi-site plan IS, so a customer on PBN 25 had no
            upgrade path at all and was routed to support to buy something we were willing to sell. A plan covering several
            sites is now changed for all of them together; `coverage` says which.
        shared_with (int): How many sites OTHER than this one draw on the same plan. Retained for clients written
            against the old refusal, and now derived from `coverage.sites` so the count and the list cannot disagree. It is
            a fact about the plan, no longer a reason for anything.
        coverage (None | SitePlanCoverage): The sites this plan covers and the slots they use. Null only when the site
            has no governing subscription to read.
        choose_plan_code (str | Unset): `getSitePlanChoices` only. The plan a "Choose a plan" on this site opens: the
            entry plan of the application the site runs (a Moodle site on Application Hosting answers `app_moodle_pro`),
            when that plan is on sale on the site's own line. Empty when the site runs no mapped application; the client
            then uses its line's trial plan.: the line default sent a Moodle trial site to Joomla.
        org_id (UUID | Unset): `getSubscriptionPlanChoices` only. The org that owns the subscription. A member of
            several orgs can open any plan they hold `billing.view` on by id, whichever org the dashboard has active, so the
            screen compares this with the active org and says whose plan it is (with a switch) rather than showing it
            silently under the wrong org.
        renewal_unpaid (bool | Unset): A renewal is unpaid and only a cheaper plan the usage fits may be chosen.
            Choosing one cancels the unpaid renewal and opens ONE unpaid order at the cheaper price (`pay_order_id` on the
            change result), paid at once with any method; paying it reinstates the plan and its sites. Upgrades carry
            `blocked_reason: renewal_unpaid`. False otherwise (and `reason: renewal_unpaid` still closes the surface when
            the unpaid renewal cannot be replaced).
        paypal_rejoin (bool | Unset): The subscription is billed by a PayPal agreement. A change cancels that agreement
            and opens a new one at the new price, which the customer approves at PayPal (`paypal_approval_url` on the change
            result); the confirm dialog says so before the change is made. False otherwise.
        lve_ladder (list[str] | Unset): Every LVE performance rung key, lowest first. A client compares an option's
            `lve_tier` with a support recommendation's `advised_tier` by position in this list.
    """

    current: None | SitePlanOption
    options: list[SitePlanOption]
    changeable: bool
    reason: str
    shared_with: int
    coverage: None | SitePlanCoverage
    choose_plan_code: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    renewal_unpaid: bool | Unset = UNSET
    paypal_rejoin: bool | Unset = UNSET
    lve_ladder: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_plan_coverage import SitePlanCoverage  # noqa: PLC0415
        from ..models.site_plan_option import SitePlanOption  # noqa: PLC0415

        current: dict[str, Any] | None
        if isinstance(self.current, SitePlanOption):
            current = self.current.to_dict()
        else:
            current = self.current

        options = []
        for options_item_data in self.options:
            options_item = options_item_data.to_dict()
            options.append(options_item)

        changeable = self.changeable

        reason = self.reason

        shared_with = self.shared_with

        coverage: dict[str, Any] | None
        if isinstance(self.coverage, SitePlanCoverage):
            coverage = self.coverage.to_dict()
        else:
            coverage = self.coverage

        choose_plan_code = self.choose_plan_code

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        renewal_unpaid = self.renewal_unpaid

        paypal_rejoin = self.paypal_rejoin

        lve_ladder: list[str] | Unset = UNSET
        if not isinstance(self.lve_ladder, Unset):
            lve_ladder = self.lve_ladder

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "current": current,
                "options": options,
                "changeable": changeable,
                "reason": reason,
                "shared_with": shared_with,
                "coverage": coverage,
            }
        )
        if choose_plan_code is not UNSET:
            field_dict["choose_plan_code"] = choose_plan_code
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if renewal_unpaid is not UNSET:
            field_dict["renewal_unpaid"] = renewal_unpaid
        if paypal_rejoin is not UNSET:
            field_dict["paypal_rejoin"] = paypal_rejoin
        if lve_ladder is not UNSET:
            field_dict["lve_ladder"] = lve_ladder

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_plan_coverage import SitePlanCoverage  # noqa: PLC0415
        from ..models.site_plan_option import SitePlanOption  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_current(data: object) -> None | SitePlanOption:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                current_type_1 = SitePlanOption.from_dict(data)

                return current_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SitePlanOption, data)

        current = _parse_current(d.pop("current"))

        options = []
        _options = d.pop("options")
        for options_item_data in _options:
            options_item = SitePlanOption.from_dict(options_item_data)

            options.append(options_item)

        changeable = d.pop("changeable")

        reason = d.pop("reason")

        shared_with = d.pop("shared_with")

        def _parse_coverage(data: object) -> None | SitePlanCoverage:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                coverage_type_1 = SitePlanCoverage.from_dict(data)

                return coverage_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SitePlanCoverage, data)

        coverage = _parse_coverage(d.pop("coverage"))

        choose_plan_code = d.pop("choose_plan_code", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        renewal_unpaid = d.pop("renewal_unpaid", UNSET)

        paypal_rejoin = d.pop("paypal_rejoin", UNSET)

        lve_ladder = cast(list[str], d.pop("lve_ladder", UNSET))

        site_plan_choices = cls(
            current=current,
            options=options,
            changeable=changeable,
            reason=reason,
            shared_with=shared_with,
            coverage=coverage,
            choose_plan_code=choose_plan_code,
            org_id=org_id,
            renewal_unpaid=renewal_unpaid,
            paypal_rejoin=paypal_rejoin,
            lve_ladder=lve_ladder,
        )

        return site_plan_choices
