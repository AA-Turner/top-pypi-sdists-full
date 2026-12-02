from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_hosting_trial_status import PartnerHostingTrialStatus

if TYPE_CHECKING:
    from ..models.partner_hosting_trial_subscribe import PartnerHostingTrialSubscribe


T = TypeVar("T", bound="PartnerHostingTrial")


@_attrs_define
class PartnerHostingTrial:
    """
    Attributes:
        trial_id (None | UUID):
        status (PartnerHostingTrialStatus): `pending` until fulfilment starts it; `active` while the site serves free —
            including the grace window between `ends_at` and `cutoff_at`; `expired` once `cutoff_at` has passed and the
            trial's site is suspended; `converted` once the customer has paid for a plan (the site moved onto it);
            `canceled` by staff.
        plan_code (str): The plan trialled.
        started_at (datetime.datetime | None):
        ends_at (datetime.datetime | None): The end of the free period. The customer is e-mailed before it and at it;
            nothing is charged at it.
        cutoff_at (datetime.datetime | None): `ends_at` plus the grace window: when the trial is revoked and its site
            suspended if nothing has been bought. It moves if staff extend the trial.
        converted_subscription_id (None | UUID):
        subscribe (PartnerHostingTrialSubscribe): How the customer keeps the site: place an ordinary paid order
            (`createPartnerHostingOrder`, `trial` false, `trial_id` this trial, **no** `site`) for `plan_code` or any of
            `plan_codes` in one of `terms`, and send them its `pay_url`. Valid in every status but `converted` and
            `canceled`.
    """

    trial_id: None | UUID
    status: PartnerHostingTrialStatus
    plan_code: str
    started_at: datetime.datetime | None
    ends_at: datetime.datetime | None
    cutoff_at: datetime.datetime | None
    converted_subscription_id: None | UUID
    subscribe: PartnerHostingTrialSubscribe
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial_id: None | str
        if isinstance(self.trial_id, UUID):
            trial_id = str(self.trial_id)
        else:
            trial_id = self.trial_id

        status = self.status.value

        plan_code = self.plan_code

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        ends_at: None | str
        if isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        cutoff_at: None | str
        if isinstance(self.cutoff_at, datetime.datetime):
            cutoff_at = self.cutoff_at.isoformat()
        else:
            cutoff_at = self.cutoff_at

        converted_subscription_id: None | str
        if isinstance(self.converted_subscription_id, UUID):
            converted_subscription_id = str(self.converted_subscription_id)
        else:
            converted_subscription_id = self.converted_subscription_id

        subscribe = self.subscribe.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trial_id": trial_id,
                "status": status,
                "plan_code": plan_code,
                "started_at": started_at,
                "ends_at": ends_at,
                "cutoff_at": cutoff_at,
                "converted_subscription_id": converted_subscription_id,
                "subscribe": subscribe,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_hosting_trial_subscribe import PartnerHostingTrialSubscribe  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_trial_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_id_type_0 = UUID(data)

                return trial_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        trial_id = _parse_trial_id(d.pop("trial_id"))

        status = PartnerHostingTrialStatus(d.pop("status"))

        plan_code = d.pop("plan_code")

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        def _parse_cutoff_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cutoff_at_type_0 = datetime.datetime.fromisoformat(data)

                return cutoff_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        cutoff_at = _parse_cutoff_at(d.pop("cutoff_at"))

        def _parse_converted_subscription_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                converted_subscription_id_type_0 = UUID(data)

                return converted_subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        converted_subscription_id = _parse_converted_subscription_id(d.pop("converted_subscription_id"))

        subscribe = PartnerHostingTrialSubscribe.from_dict(d.pop("subscribe"))

        partner_hosting_trial = cls(
            trial_id=trial_id,
            status=status,
            plan_code=plan_code,
            started_at=started_at,
            ends_at=ends_at,
            cutoff_at=cutoff_at,
            converted_subscription_id=converted_subscription_id,
            subscribe=subscribe,
        )

        partner_hosting_trial.additional_properties = d
        return partner_hosting_trial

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
