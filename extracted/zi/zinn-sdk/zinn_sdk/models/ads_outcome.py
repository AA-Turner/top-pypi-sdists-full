from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_outcome_consent import AdsOutcomeConsent
from ..models.ads_outcome_recovery_status import AdsOutcomeRecoveryStatus

T = TypeVar("T", bound="AdsOutcome")


@_attrs_define
class AdsOutcome:
    """
    Attributes:
        id (UUID):
        source (str): `store`, `plugin`, `crm`, `events`, `checkout` (a checkout provider's webhook) or `product` (the
            customer's product analytics, za-190: kinds `retained7`, `retained30`, `upgrade`).
        kind (str):
        external_ref (str):
        occurred_at (datetime.datetime):
        value_minor (int | None):
        currency (str):
        click_id (str): Masked to a prefix.
        has_email_hash (bool):
        consent (AdsOutcomeConsent): The ad-user-data consent the sender declared for this conversion, kept and passed
            to the network exactly as sent ("" = not stated); it is never inferred.
        referrer_host (str):
        outcome_host (str):
        recovery_status (AdsOutcomeRecoveryStatus):
        recovery_reason (str):
        recovered_at (datetime.datetime | None):
        refunded_at (datetime.datetime | None): When the checkout provider reported the sale refunded, or it was
            withdrawn with `retractAdsOutcomes`. A refunded sale that had not been uploaded is never uploaded.
    """

    id: UUID
    source: str
    kind: str
    external_ref: str
    occurred_at: datetime.datetime
    value_minor: int | None
    currency: str
    click_id: str
    has_email_hash: bool
    consent: AdsOutcomeConsent
    referrer_host: str
    outcome_host: str
    recovery_status: AdsOutcomeRecoveryStatus
    recovery_reason: str
    recovered_at: datetime.datetime | None
    refunded_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        source = self.source

        kind = self.kind

        external_ref = self.external_ref

        occurred_at = self.occurred_at.isoformat()

        value_minor: int | None
        value_minor = self.value_minor

        currency = self.currency

        click_id = self.click_id

        has_email_hash = self.has_email_hash

        consent = self.consent.value

        referrer_host = self.referrer_host

        outcome_host = self.outcome_host

        recovery_status = self.recovery_status.value

        recovery_reason = self.recovery_reason

        recovered_at: None | str
        if isinstance(self.recovered_at, datetime.datetime):
            recovered_at = self.recovered_at.isoformat()
        else:
            recovered_at = self.recovered_at

        refunded_at: None | str
        if isinstance(self.refunded_at, datetime.datetime):
            refunded_at = self.refunded_at.isoformat()
        else:
            refunded_at = self.refunded_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "source": source,
                "kind": kind,
                "external_ref": external_ref,
                "occurred_at": occurred_at,
                "value_minor": value_minor,
                "currency": currency,
                "click_id": click_id,
                "has_email_hash": has_email_hash,
                "consent": consent,
                "referrer_host": referrer_host,
                "outcome_host": outcome_host,
                "recovery_status": recovery_status,
                "recovery_reason": recovery_reason,
                "recovered_at": recovered_at,
                "refunded_at": refunded_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        source = d.pop("source")

        kind = d.pop("kind")

        external_ref = d.pop("external_ref")

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        def _parse_value_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        value_minor = _parse_value_minor(d.pop("value_minor"))

        currency = d.pop("currency")

        click_id = d.pop("click_id")

        has_email_hash = d.pop("has_email_hash")

        consent = AdsOutcomeConsent(d.pop("consent"))

        referrer_host = d.pop("referrer_host")

        outcome_host = d.pop("outcome_host")

        recovery_status = AdsOutcomeRecoveryStatus(d.pop("recovery_status"))

        recovery_reason = d.pop("recovery_reason")

        def _parse_recovered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recovered_at_type_0 = datetime.datetime.fromisoformat(data)

                return recovered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        recovered_at = _parse_recovered_at(d.pop("recovered_at"))

        def _parse_refunded_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refunded_at_type_0 = datetime.datetime.fromisoformat(data)

                return refunded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        refunded_at = _parse_refunded_at(d.pop("refunded_at"))

        ads_outcome = cls(
            id=id,
            source=source,
            kind=kind,
            external_ref=external_ref,
            occurred_at=occurred_at,
            value_minor=value_minor,
            currency=currency,
            click_id=click_id,
            has_email_hash=has_email_hash,
            consent=consent,
            referrer_host=referrer_host,
            outcome_host=outcome_host,
            recovery_status=recovery_status,
            recovery_reason=recovery_reason,
            recovered_at=recovered_at,
            refunded_at=refunded_at,
        )

        ads_outcome.additional_properties = d
        return ads_outcome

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
