from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_cart_plan_create_interval import PublicCartPlanCreateInterval
from ..models.public_cart_plan_create_trial_app import PublicCartPlanCreateTrialApp
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_cart_plan_domain import PublicCartPlanDomain


T = TypeVar("T", bound="PublicCartPlanCreate")


@_attrs_define
class PublicCartPlanCreate:
    """
    Attributes:
        plan_version_id (UUID): The immutable plan VERSION being bought. Pinning the version rather than the plan is
            what stops a catalogue edit repricing a basket somebody is part-way through.
        interval (PublicCartPlanCreateInterval):
        domain (None | PublicCartPlanDomain | Unset): Which domain this hosting is for. **Optional** — "I will decide
            later" is a real and common answer, and refusing it would put a wall in front of the purchase this field exists
            to unblock.
        trial (bool | Unset): Start a free trial of this plan instead of buying it. The line prices at zero and the
            order completes with no payment step (owner ruling 2026-08-09 — a trial takes no card and starts immediately).
            Default: False.
        trial_campaign (str | Unset): The campaign a trial is started from (owner, 2026-10-21 — the "Move from Zeabur"
            page's 30-day trial, docs/1006). Sent only by that campaign's landing page. A campaign-only trial template is
            invisible to every public surface and is granted only when this names it and it is offered on the plan; any
            other value is ignored (the plan's public trial, if any, still applies). Meaningless without `trial`.
        trial_app (PublicCartPlanCreateTrialApp | Unset): The application a trial is started for (owner, 2026-11-02 — an
            application card's "Start a free trial" starts the matching hosting trial with that application). One of the
            app-trial picker's values (`APP_TRIAL_CHOICES`); honoured only on a `trial` line whose plan is that
            application's own trial plan, and refused (422) otherwise. Recorded on the trial as its app choice, so the first
            run opens the site form on that application's stack with the application chosen. Ignored on a purchase.
        region (str | Unset): The data centre the visitor chose for the sites this plan will host. Blank means *no
            preference* — we place them ourselves.

            Parity with the signed-in cart's `region`, which has carried the same choice since the owner ruled (2026-09-01)
            that a region is picked at purchase as well as per site. Without it the public configuration page could offer
            the picker and the answer would reach nothing.
            Accepts a placement code or a public city slug (`helsinki`, as `GET /v1/catalog/regions` publishes), and is
            checked against THIS plan's product line (s1014 R37): a city that line cannot use is refused.

            Validated against the data centres we can actually honour, not merely against the vocabulary: an unhonourable
            code is a `422` rather than a stored preference every site then quietly ignores. `OrderConfig.regions` is the
            list to offer — it is **empty** on Footprint-Free by owner ruling, and the picker must then not render at all.
    """

    plan_version_id: UUID
    interval: PublicCartPlanCreateInterval
    domain: None | PublicCartPlanDomain | Unset = UNSET
    trial: bool | Unset = False
    trial_campaign: str | Unset = UNSET
    trial_app: PublicCartPlanCreateTrialApp | Unset = UNSET
    region: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.public_cart_plan_domain import PublicCartPlanDomain  # noqa: PLC0415

        plan_version_id = str(self.plan_version_id)

        interval = self.interval.value

        domain: dict[str, Any] | None | Unset
        if isinstance(self.domain, Unset):
            domain = UNSET
        elif isinstance(self.domain, PublicCartPlanDomain):
            domain = self.domain.to_dict()
        else:
            domain = self.domain

        trial = self.trial

        trial_campaign = self.trial_campaign

        trial_app: str | Unset = UNSET
        if not isinstance(self.trial_app, Unset):
            trial_app = self.trial_app.value

        region = self.region

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_version_id": plan_version_id,
                "interval": interval,
            }
        )
        if domain is not UNSET:
            field_dict["domain"] = domain
        if trial is not UNSET:
            field_dict["trial"] = trial
        if trial_campaign is not UNSET:
            field_dict["trial_campaign"] = trial_campaign
        if trial_app is not UNSET:
            field_dict["trial_app"] = trial_app
        if region is not UNSET:
            field_dict["region"] = region

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_cart_plan_domain import PublicCartPlanDomain  # noqa: PLC0415

        d = dict(src_dict)
        plan_version_id = UUID(d.pop("plan_version_id"))

        interval = PublicCartPlanCreateInterval(d.pop("interval"))

        def _parse_domain(data: object) -> None | PublicCartPlanDomain | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                domain_type_1 = PublicCartPlanDomain.from_dict(data)

                return domain_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicCartPlanDomain | Unset, data)

        domain = _parse_domain(d.pop("domain", UNSET))

        trial = d.pop("trial", UNSET)

        trial_campaign = d.pop("trial_campaign", UNSET)

        _trial_app = d.pop("trial_app", UNSET)
        trial_app: PublicCartPlanCreateTrialApp | Unset
        if isinstance(_trial_app, Unset):
            trial_app = UNSET
        else:
            trial_app = PublicCartPlanCreateTrialApp(_trial_app)

        region = d.pop("region", UNSET)

        public_cart_plan_create = cls(
            plan_version_id=plan_version_id,
            interval=interval,
            domain=domain,
            trial=trial,
            trial_campaign=trial_campaign,
            trial_app=trial_app,
            region=region,
        )

        public_cart_plan_create.additional_properties = d
        return public_cart_plan_create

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
