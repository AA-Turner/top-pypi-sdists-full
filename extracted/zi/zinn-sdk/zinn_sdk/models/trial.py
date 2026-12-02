from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.trial_status import TrialStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.trial_end_timeline_type_0 import TrialEndTimelineType0
    from ..models.trial_plan_type_0 import TrialPlanType0
    from ..models.trial_upgrade_offer import TrialUpgradeOffer


T = TypeVar("T", bound="Trial")


@_attrs_define
class Trial:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        status (TrialStatus):
        product_line (str): The line's CODE, not its display name — the dashboard renders the label from its own
            catalogue, so prose here would be a second, untranslated source of that word on the screen.
        max_sites (int):
        started_at (datetime.datetime):
        ends_at (datetime.datetime):
        auto_convert_opt_in (bool | Unset): Whether the customer agreed **at the start** that this may become a paid
            subscription when the period ends. Captured per trial rather than read from the template at expiry, so consent
            given today cannot be re-interpreted by a template edited in three months.
        days_remaining (int | Unset): Whole days until `ends_at`, rounded UP and floored at zero. Computed on the server
            on purpose: a client doing `(ends_at - Date.now())` measures the **device** clock, so a laptop a day out tells
            the customer their trial ends tomorrow when it ends today — and this is the number that drives an increasingly
            insistent upgrade prompt. `0` means the trial has ended, never "today", so a screen can branch on it.
        upgrade (None | TrialUpgradeOffer | Unset): The plan this trial invites the customer to buy, priced in their own
            currency (`X-Zinn-Currency`, falling back to the org default). ⛔ `null` when the template names no target or
            when there is no price in that currency — the screen must then offer a plan picker and **never** derive a target
            of its own (docs/20 §1a). An offer we cannot honour at checkout is worse than no offer.
        switch_deadline (datetime.datetime | None | Unset): s1014 L58 (owner 2026-10-16). Until when this trial may
            still be switched to another product (`POST /v1/trials/{trial_id}/switch`): its first three days. `null` when it
            cannot be — not running, already the result of a switch, or the window is over.
        app (str | Unset): s1014 APPTRIAL — the app picked at trial start, empty when none was.
        plan (None | TrialPlanType0 | Unset): s1014 L70. The plan this trial was started for (the one the customer
            clicked) and the application it installs, so the create-site form opens on that application — a "Moodle Pro"
            trial opens on Moodle, not WordPress. `null` when no plan was recorded (a staff grant); the form then keeps its
            own default.
        end_timeline (None | TrialEndTimelineType0 | Unset): P1-071. What happens to the trial's sites after it ends,
            read from the rules that apply it (the template's grace days and the live keep window): the day they stop
            serving and the earliest day they and all their backups are deleted. `null` for a trial that is converted,
            cancelled or switched.
    """

    id: UUID
    org_id: UUID
    status: TrialStatus
    product_line: str
    max_sites: int
    started_at: datetime.datetime
    ends_at: datetime.datetime
    auto_convert_opt_in: bool | Unset = UNSET
    days_remaining: int | Unset = UNSET
    upgrade: None | TrialUpgradeOffer | Unset = UNSET
    switch_deadline: datetime.datetime | None | Unset = UNSET
    app: str | Unset = UNSET
    plan: None | TrialPlanType0 | Unset = UNSET
    end_timeline: None | TrialEndTimelineType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.trial_end_timeline_type_0 import TrialEndTimelineType0  # noqa: PLC0415
        from ..models.trial_plan_type_0 import TrialPlanType0  # noqa: PLC0415
        from ..models.trial_upgrade_offer import TrialUpgradeOffer  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        status = self.status.value

        product_line = self.product_line

        max_sites = self.max_sites

        started_at = self.started_at.isoformat()

        ends_at = self.ends_at.isoformat()

        auto_convert_opt_in = self.auto_convert_opt_in

        days_remaining = self.days_remaining

        upgrade: dict[str, Any] | None | Unset
        if isinstance(self.upgrade, Unset):
            upgrade = UNSET
        elif isinstance(self.upgrade, TrialUpgradeOffer):
            upgrade = self.upgrade.to_dict()
        else:
            upgrade = self.upgrade

        switch_deadline: None | str | Unset
        if isinstance(self.switch_deadline, Unset):
            switch_deadline = UNSET
        elif isinstance(self.switch_deadline, datetime.datetime):
            switch_deadline = self.switch_deadline.isoformat()
        else:
            switch_deadline = self.switch_deadline

        app = self.app

        plan: dict[str, Any] | None | Unset
        if isinstance(self.plan, Unset):
            plan = UNSET
        elif isinstance(self.plan, TrialPlanType0):
            plan = self.plan.to_dict()
        else:
            plan = self.plan

        end_timeline: dict[str, Any] | None | Unset
        if isinstance(self.end_timeline, Unset):
            end_timeline = UNSET
        elif isinstance(self.end_timeline, TrialEndTimelineType0):
            end_timeline = self.end_timeline.to_dict()
        else:
            end_timeline = self.end_timeline

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "status": status,
                "product_line": product_line,
                "max_sites": max_sites,
                "started_at": started_at,
                "ends_at": ends_at,
            }
        )
        if auto_convert_opt_in is not UNSET:
            field_dict["auto_convert_opt_in"] = auto_convert_opt_in
        if days_remaining is not UNSET:
            field_dict["days_remaining"] = days_remaining
        if upgrade is not UNSET:
            field_dict["upgrade"] = upgrade
        if switch_deadline is not UNSET:
            field_dict["switch_deadline"] = switch_deadline
        if app is not UNSET:
            field_dict["app"] = app
        if plan is not UNSET:
            field_dict["plan"] = plan
        if end_timeline is not UNSET:
            field_dict["end_timeline"] = end_timeline

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.trial_end_timeline_type_0 import TrialEndTimelineType0  # noqa: PLC0415
        from ..models.trial_plan_type_0 import TrialPlanType0  # noqa: PLC0415
        from ..models.trial_upgrade_offer import TrialUpgradeOffer  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        status = TrialStatus(d.pop("status"))

        product_line = d.pop("product_line")

        max_sites = d.pop("max_sites")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        auto_convert_opt_in = d.pop("auto_convert_opt_in", UNSET)

        days_remaining = d.pop("days_remaining", UNSET)

        def _parse_upgrade(data: object) -> None | TrialUpgradeOffer | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                upgrade_type_1 = TrialUpgradeOffer.from_dict(data)

                return upgrade_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TrialUpgradeOffer | Unset, data)

        upgrade = _parse_upgrade(d.pop("upgrade", UNSET))

        def _parse_switch_deadline(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                switch_deadline_type_0 = datetime.datetime.fromisoformat(data)

                return switch_deadline_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        switch_deadline = _parse_switch_deadline(d.pop("switch_deadline", UNSET))

        app = d.pop("app", UNSET)

        def _parse_plan(data: object) -> None | TrialPlanType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_type_0 = TrialPlanType0.from_dict(data)

                return plan_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TrialPlanType0 | Unset, data)

        plan = _parse_plan(d.pop("plan", UNSET))

        def _parse_end_timeline(data: object) -> None | TrialEndTimelineType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                end_timeline_type_0 = TrialEndTimelineType0.from_dict(data)

                return end_timeline_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TrialEndTimelineType0 | Unset, data)

        end_timeline = _parse_end_timeline(d.pop("end_timeline", UNSET))

        trial = cls(
            id=id,
            org_id=org_id,
            status=status,
            product_line=product_line,
            max_sites=max_sites,
            started_at=started_at,
            ends_at=ends_at,
            auto_convert_opt_in=auto_convert_opt_in,
            days_remaining=days_remaining,
            upgrade=upgrade,
            switch_deadline=switch_deadline,
            app=app,
            plan=plan,
            end_timeline=end_timeline,
        )

        trial.additional_properties = d
        return trial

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
