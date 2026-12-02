from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_signal_value_kind import AdsSignalValueKind
from ..models.ads_signal_value_status import AdsSignalValueStatus

T = TypeVar("T", bound="AdsSignalValue")


@_attrs_define
class AdsSignalValue:
    """What one signal is worth on the account (za-155). Money is minor units of `currency`; rates are basis points.

    Attributes:
        kind (AdsSignalValueKind):
        action (str): The customer's chosen conversion action ("" = the upload action for the kind).
        target_action (str): The conversion action the value is set on ("" = none).
        auto (bool):
        override_minor (int | None): The customer's own value; null = the measured one.
        cohort (int):
        paid (int):
        unjoined (int):
        measured_bp (int | None):
        prior_bp (int):
        blended_bp (int):
        revenue_minor (int | None):
        value_minor (int | None):
        currency (str):
        network_minor (int | None):
        proposed_minor (int | None):
        change_id (None | UUID):
        status (AdsSignalValueStatus):
        reason (str):
        measured_at (datetime.datetime | None):
        sent_at (datetime.datetime | None):
    """

    kind: AdsSignalValueKind
    action: str
    target_action: str
    auto: bool
    override_minor: int | None
    cohort: int
    paid: int
    unjoined: int
    measured_bp: int | None
    prior_bp: int
    blended_bp: int
    revenue_minor: int | None
    value_minor: int | None
    currency: str
    network_minor: int | None
    proposed_minor: int | None
    change_id: None | UUID
    status: AdsSignalValueStatus
    reason: str
    measured_at: datetime.datetime | None
    sent_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        action = self.action

        target_action = self.target_action

        auto = self.auto

        override_minor: int | None
        override_minor = self.override_minor

        cohort = self.cohort

        paid = self.paid

        unjoined = self.unjoined

        measured_bp: int | None
        measured_bp = self.measured_bp

        prior_bp = self.prior_bp

        blended_bp = self.blended_bp

        revenue_minor: int | None
        revenue_minor = self.revenue_minor

        value_minor: int | None
        value_minor = self.value_minor

        currency = self.currency

        network_minor: int | None
        network_minor = self.network_minor

        proposed_minor: int | None
        proposed_minor = self.proposed_minor

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        status = self.status.value

        reason = self.reason

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        sent_at: None | str
        if isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "action": action,
                "target_action": target_action,
                "auto": auto,
                "override_minor": override_minor,
                "cohort": cohort,
                "paid": paid,
                "unjoined": unjoined,
                "measured_bp": measured_bp,
                "prior_bp": prior_bp,
                "blended_bp": blended_bp,
                "revenue_minor": revenue_minor,
                "value_minor": value_minor,
                "currency": currency,
                "network_minor": network_minor,
                "proposed_minor": proposed_minor,
                "change_id": change_id,
                "status": status,
                "reason": reason,
                "measured_at": measured_at,
                "sent_at": sent_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdsSignalValueKind(d.pop("kind"))

        action = d.pop("action")

        target_action = d.pop("target_action")

        auto = d.pop("auto")

        def _parse_override_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        override_minor = _parse_override_minor(d.pop("override_minor"))

        cohort = d.pop("cohort")

        paid = d.pop("paid")

        unjoined = d.pop("unjoined")

        def _parse_measured_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        measured_bp = _parse_measured_bp(d.pop("measured_bp"))

        prior_bp = d.pop("prior_bp")

        blended_bp = d.pop("blended_bp")

        def _parse_revenue_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        revenue_minor = _parse_revenue_minor(d.pop("revenue_minor"))

        def _parse_value_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        value_minor = _parse_value_minor(d.pop("value_minor"))

        currency = d.pop("currency")

        def _parse_network_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        network_minor = _parse_network_minor(d.pop("network_minor"))

        def _parse_proposed_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        proposed_minor = _parse_proposed_minor(d.pop("proposed_minor"))

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        status = AdsSignalValueStatus(d.pop("status"))

        reason = d.pop("reason")

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        def _parse_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        sent_at = _parse_sent_at(d.pop("sent_at"))

        ads_signal_value = cls(
            kind=kind,
            action=action,
            target_action=target_action,
            auto=auto,
            override_minor=override_minor,
            cohort=cohort,
            paid=paid,
            unjoined=unjoined,
            measured_bp=measured_bp,
            prior_bp=prior_bp,
            blended_bp=blended_bp,
            revenue_minor=revenue_minor,
            value_minor=value_minor,
            currency=currency,
            network_minor=network_minor,
            proposed_minor=proposed_minor,
            change_id=change_id,
            status=status,
            reason=reason,
            measured_at=measured_at,
            sent_at=sent_at,
        )

        ads_signal_value.additional_properties = d
        return ads_signal_value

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
