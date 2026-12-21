from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_plan_source import AdsPlanSource
from ..models.ads_plan_trial_end_reason import AdsPlanTrialEndReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_plan_addons import AdsPlanAddons
    from ..models.ads_plan_click_shield import AdsPlanClickShield
    from ..models.ads_plan_connections import AdsPlanConnections
    from ..models.ads_plan_features import AdsPlanFeatures
    from ..models.ads_plan_overage import AdsPlanOverage
    from ..models.ads_plan_trial_type_0 import AdsPlanTrialType0


T = TypeVar("T", bound="AdsPlan")


@_attrs_define
class AdsPlan:
    """
    Attributes:
        org_id (UUID):
        source (AdsPlanSource): `trial` = the tier comes from a live 14-day Zinn® Ads trial (`trial` says until when). A
            trial that ended unpaid reads `plan` on the Free plan with `trial_ended: true`.
        plan_code (None | str):
        plan_name (None | str):
        interval (None | str):
        connections (AdsPlanConnections): `used` is the same count the connect-time refusal (`connectionLimit`) checks:
            active and paused accounts across every org the plan pays for, never disconnected ones. It can be ABOVE `limit`
            (a downgrade, a trial ending on Free): nothing is disconnected, and no account can be connected until `used` is
            below `limit` again. `limit` -1 = no limit.
        monthly_spend_usd (int):
        managed_spend_usd (int | None):
        addons (AdsPlanAddons):
        overage (AdsPlanOverage):
        features (AdsPlanFeatures):
        click_shield (AdsPlanClickShield):
        in_good_standing (bool):
        trial (AdsPlanTrialType0 | None | Unset): The live Zinn® Ads trial folded into this plan, or null.
        trial_ended (bool | Unset): The org's Zinn® Ads trial ended unpaid, so it runs on the Free plan's limits
            (nothing deleted; automatic changes wait for approval). Buying any plan restores everything.
        trial_end_reason (AdsPlanTrialEndReason | Unset): Why the trial ended, "" while `trial_ended` is false.
            `shared_ad_account` = the one-trial-per-ad-account rule ended it early, because an ad account this org connected
            had already had a Zinn® Ads free trial in another customer's organisation. `ended` = any other end (the 14 days
            ran out, or staff ended it).
        subscription_id (None | Unset | UUID): The subscription that names the tier, when this org holds it itself.
            Moving to another Zinn® Ads plan CHANGES this subscription pro rata (`changeSubscriptionPlan`); it is never
            bought again beside it. Null for a staff plan, a plan held by a parent organisation, or no plan.
        ai_allowance_monthly_micros (int | Unset): The AI the plan states it includes every month, in USD micros (the
            Zinn® Ads AppSumo lifetime tiers); 0 when the plan states none. Honoured by the included daily AI allowance
            every account has; AI past it is paid from Zinn® credits.
    """

    org_id: UUID
    source: AdsPlanSource
    plan_code: None | str
    plan_name: None | str
    interval: None | str
    connections: AdsPlanConnections
    monthly_spend_usd: int
    managed_spend_usd: int | None
    addons: AdsPlanAddons
    overage: AdsPlanOverage
    features: AdsPlanFeatures
    click_shield: AdsPlanClickShield
    in_good_standing: bool
    trial: AdsPlanTrialType0 | None | Unset = UNSET
    trial_ended: bool | Unset = UNSET
    trial_end_reason: AdsPlanTrialEndReason | Unset = UNSET
    subscription_id: None | Unset | UUID = UNSET
    ai_allowance_monthly_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_plan_trial_type_0 import AdsPlanTrialType0  # noqa: PLC0415

        org_id = str(self.org_id)

        source = self.source.value

        plan_code: None | str
        plan_code = self.plan_code

        plan_name: None | str
        plan_name = self.plan_name

        interval: None | str
        interval = self.interval

        connections = self.connections.to_dict()

        monthly_spend_usd = self.monthly_spend_usd

        managed_spend_usd: int | None
        managed_spend_usd = self.managed_spend_usd

        addons = self.addons.to_dict()

        overage = self.overage.to_dict()

        features = self.features.to_dict()

        click_shield = self.click_shield.to_dict()

        in_good_standing = self.in_good_standing

        trial: dict[str, Any] | None | Unset
        if isinstance(self.trial, Unset):
            trial = UNSET
        elif isinstance(self.trial, AdsPlanTrialType0):
            trial = self.trial.to_dict()
        else:
            trial = self.trial

        trial_ended = self.trial_ended

        trial_end_reason: str | Unset = UNSET
        if not isinstance(self.trial_end_reason, Unset):
            trial_end_reason = self.trial_end_reason.value

        subscription_id: None | str | Unset
        if isinstance(self.subscription_id, Unset):
            subscription_id = UNSET
        elif isinstance(self.subscription_id, UUID):
            subscription_id = str(self.subscription_id)
        else:
            subscription_id = self.subscription_id

        ai_allowance_monthly_micros = self.ai_allowance_monthly_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "source": source,
                "plan_code": plan_code,
                "plan_name": plan_name,
                "interval": interval,
                "connections": connections,
                "monthly_spend_usd": monthly_spend_usd,
                "managed_spend_usd": managed_spend_usd,
                "addons": addons,
                "overage": overage,
                "features": features,
                "click_shield": click_shield,
                "in_good_standing": in_good_standing,
            }
        )
        if trial is not UNSET:
            field_dict["trial"] = trial
        if trial_ended is not UNSET:
            field_dict["trial_ended"] = trial_ended
        if trial_end_reason is not UNSET:
            field_dict["trial_end_reason"] = trial_end_reason
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if ai_allowance_monthly_micros is not UNSET:
            field_dict["ai_allowance_monthly_micros"] = ai_allowance_monthly_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_plan_addons import AdsPlanAddons  # noqa: PLC0415
        from ..models.ads_plan_click_shield import AdsPlanClickShield  # noqa: PLC0415
        from ..models.ads_plan_connections import AdsPlanConnections  # noqa: PLC0415
        from ..models.ads_plan_features import AdsPlanFeatures  # noqa: PLC0415
        from ..models.ads_plan_overage import AdsPlanOverage  # noqa: PLC0415
        from ..models.ads_plan_trial_type_0 import AdsPlanTrialType0  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        source = AdsPlanSource(d.pop("source"))

        def _parse_plan_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        plan_code = _parse_plan_code(d.pop("plan_code"))

        def _parse_plan_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        plan_name = _parse_plan_name(d.pop("plan_name"))

        def _parse_interval(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        interval = _parse_interval(d.pop("interval"))

        connections = AdsPlanConnections.from_dict(d.pop("connections"))

        monthly_spend_usd = d.pop("monthly_spend_usd")

        def _parse_managed_spend_usd(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        managed_spend_usd = _parse_managed_spend_usd(d.pop("managed_spend_usd"))

        addons = AdsPlanAddons.from_dict(d.pop("addons"))

        overage = AdsPlanOverage.from_dict(d.pop("overage"))

        features = AdsPlanFeatures.from_dict(d.pop("features"))

        click_shield = AdsPlanClickShield.from_dict(d.pop("click_shield"))

        in_good_standing = d.pop("in_good_standing")

        def _parse_trial(data: object) -> AdsPlanTrialType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                trial_type_0 = AdsPlanTrialType0.from_dict(data)

                return trial_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsPlanTrialType0 | None | Unset, data)

        trial = _parse_trial(d.pop("trial", UNSET))

        trial_ended = d.pop("trial_ended", UNSET)

        _trial_end_reason = d.pop("trial_end_reason", UNSET)
        trial_end_reason: AdsPlanTrialEndReason | Unset
        if isinstance(_trial_end_reason, Unset):
            trial_end_reason = UNSET
        else:
            trial_end_reason = AdsPlanTrialEndReason(_trial_end_reason)

        def _parse_subscription_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subscription_id_type_0 = UUID(data)

                return subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        subscription_id = _parse_subscription_id(d.pop("subscription_id", UNSET))

        ai_allowance_monthly_micros = d.pop("ai_allowance_monthly_micros", UNSET)

        ads_plan = cls(
            org_id=org_id,
            source=source,
            plan_code=plan_code,
            plan_name=plan_name,
            interval=interval,
            connections=connections,
            monthly_spend_usd=monthly_spend_usd,
            managed_spend_usd=managed_spend_usd,
            addons=addons,
            overage=overage,
            features=features,
            click_shield=click_shield,
            in_good_standing=in_good_standing,
            trial=trial,
            trial_ended=trial_ended,
            trial_end_reason=trial_end_reason,
            subscription_id=subscription_id,
            ai_allowance_monthly_micros=ai_allowance_monthly_micros,
        )

        ads_plan.additional_properties = d
        return ads_plan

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
