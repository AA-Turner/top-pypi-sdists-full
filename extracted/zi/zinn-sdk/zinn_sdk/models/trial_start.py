from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.trial_start_app import TrialStartApp
from ..models.trial_start_refund_terms_door import TrialStartRefundTermsDoor
from ..types import UNSET, Unset

T = TypeVar("T", bound="TrialStart")


@_attrs_define
class TrialStart:
    """
    Attributes:
        plan_code (str):
        org_id (None | Unset | UUID): Required only when the caller bills for more than one organization. With exactly
            one it is unambiguous; with several it is asked for rather than guessed, because starting a reseller's one-per-
            org trial on the wrong client is not a choice an API should make by picking the first row.
        auto_convert_opt_in (bool | Unset): ⛔ Defaults to false — the direction that cannot take money nobody agreed to.
            Default: False.
        device_id (str | Unset): the dashboard's random per-browser id, used only by the free-trial abuse guard ("same
            browser as an account that already had a trial"). Stored only as a keyed hash.
        campaign (str | Unset): ⚖️ A campaign-only trial (owner 2026-10-21 — the "Move from Zeabur" page's 30-day
            Developer Hosting trial, `zeabur`). Honoured only when an active template of that campaign is offered on the
            plan; otherwise the plan's public trial applies. A card-required template (`requires_card`) answers 422
            `refusal.trial.cardRequired` until a verified card is on file — it is never charged. Default: ''.
        accept_refund_terms (bool | Unset): The customer agreed "refunds are paid as account credit, not back to my
            original payment method" on the line directly above the button that started this trial: the public trial form's
            social buttons, the app's sign-up form for a trial, the app's "I agree and start my free trial" confirmation
            after sign-in, or an in-app trial button. `true` records the agreement for the org (channel from
            `refund_terms_door`) once the trial has started, so no paid checkout asks again. Only the customer's own signed-
            in session records it: never an API key, never staff acting as them. Default: False.
        refund_terms_door (TrialStartRefundTermsDoor | Unset): Where the agreement in `accept_refund_terms` was given,
            recorded as the acceptance's channel: `public_trial_social` (the public trial form's social start) or
            `app_trial` (the app's sign-up form, its post-sign-in confirmation or an in-app trial button). Ignored unless
            `accept_refund_terms` is `true`. Default: TrialStartRefundTermsDoor.PUBLIC_TRIAL_SOCIAL.
        app (TrialStartApp | Unset): s1014 APPTRIAL — the app picked at trial start. Must be an app of `plan_code`
            (Node.js/Python on `dev_start`, PHP on `linux_basic`, a one-click app on its `app_<app>_business|pro` plan;
            WordPress, WooCommerce, Nextcloud, ownCloud, Strapi, Payload and WHMCS on `mainstream_start`), else 422.
            Recorded on the trial as `app`, and the first step's create form opens on it (`?stack=`, plus `&app=` where the
            stack asks which application). Default: TrialStartApp.VALUE_0.
    """

    plan_code: str
    org_id: None | Unset | UUID = UNSET
    auto_convert_opt_in: bool | Unset = False
    device_id: str | Unset = UNSET
    campaign: str | Unset = ""
    accept_refund_terms: bool | Unset = False
    refund_terms_door: TrialStartRefundTermsDoor | Unset = TrialStartRefundTermsDoor.PUBLIC_TRIAL_SOCIAL
    app: TrialStartApp | Unset = TrialStartApp.VALUE_0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        auto_convert_opt_in = self.auto_convert_opt_in

        device_id = self.device_id

        campaign = self.campaign

        accept_refund_terms = self.accept_refund_terms

        refund_terms_door: str | Unset = UNSET
        if not isinstance(self.refund_terms_door, Unset):
            refund_terms_door = self.refund_terms_door.value

        app: str | Unset = UNSET
        if not isinstance(self.app, Unset):
            app = self.app.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if auto_convert_opt_in is not UNSET:
            field_dict["auto_convert_opt_in"] = auto_convert_opt_in
        if device_id is not UNSET:
            field_dict["device_id"] = device_id
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if refund_terms_door is not UNSET:
            field_dict["refund_terms_door"] = refund_terms_door
        if app is not UNSET:
            field_dict["app"] = app

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        auto_convert_opt_in = d.pop("auto_convert_opt_in", UNSET)

        device_id = d.pop("device_id", UNSET)

        campaign = d.pop("campaign", UNSET)

        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        _refund_terms_door = d.pop("refund_terms_door", UNSET)
        refund_terms_door: TrialStartRefundTermsDoor | Unset
        if isinstance(_refund_terms_door, Unset):
            refund_terms_door = UNSET
        else:
            refund_terms_door = TrialStartRefundTermsDoor(_refund_terms_door)

        _app = d.pop("app", UNSET)
        app: TrialStartApp | Unset
        if isinstance(_app, Unset):
            app = UNSET
        else:
            app = TrialStartApp(_app)

        trial_start = cls(
            plan_code=plan_code,
            org_id=org_id,
            auto_convert_opt_in=auto_convert_opt_in,
            device_id=device_id,
            campaign=campaign,
            accept_refund_terms=accept_refund_terms,
            refund_terms_door=refund_terms_door,
            app=app,
        )

        trial_start.additional_properties = d
        return trial_start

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
