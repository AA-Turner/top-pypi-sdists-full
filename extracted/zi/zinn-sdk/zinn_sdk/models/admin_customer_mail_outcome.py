from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_customer_mail_outcome_outcome import AdminCustomerMailOutcomeOutcome
from ..models.admin_customer_mail_outcome_status import AdminCustomerMailOutcomeStatus

T = TypeVar("T", bound="AdminCustomerMailOutcome")


@_attrs_define
class AdminCustomerMailOutcome:
    """One e-mail we sent a customer and what became of it (MAILOUT1). `outcome` is derived from `status` + `delivered_at`:
    `delivered` when the provider reported delivery, otherwise the row's own `status` (so `sent` means *accepted by the
    provider, not yet heard of*).

        Attributes:
            id (str):
            event_type (str): The catalog event that produced it, e.g. `invoice.issued`.
            recipient (str): The address it was sent to (personal data; every read is audit-logged).
            subject (str):
            locale (str):
            status (AdminCustomerMailOutcomeStatus):
            outcome (AdminCustomerMailOutcomeOutcome):
            provider (str):
            last_error (str): The provider's reason for a bad outcome; empty otherwise.
            created_at (datetime.datetime | None):
            sent_at (datetime.datetime | None):
            delivered_at (datetime.datetime | None): Written by the Resend webhook (`email.delivered` / `email.opened`);
                null until then.
            delivered_at_exact (bool): True when `delivered_at` is the provider's own event time (the webhook). False when
                the delivery was learned by `reconcile_email_deliveries`, whose source carries no time: `delivered_at` is then
                the hand-off time (a lower bound) and the console says the time was not reported.
    """

    id: str
    event_type: str
    recipient: str
    subject: str
    locale: str
    status: AdminCustomerMailOutcomeStatus
    outcome: AdminCustomerMailOutcomeOutcome
    provider: str
    last_error: str
    created_at: datetime.datetime | None
    sent_at: datetime.datetime | None
    delivered_at: datetime.datetime | None
    delivered_at_exact: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        event_type = self.event_type

        recipient = self.recipient

        subject = self.subject

        locale = self.locale

        status = self.status.value

        outcome = self.outcome.value

        provider = self.provider

        last_error = self.last_error

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        sent_at: None | str
        if isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        delivered_at: None | str
        if isinstance(self.delivered_at, datetime.datetime):
            delivered_at = self.delivered_at.isoformat()
        else:
            delivered_at = self.delivered_at

        delivered_at_exact = self.delivered_at_exact

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "event_type": event_type,
                "recipient": recipient,
                "subject": subject,
                "locale": locale,
                "status": status,
                "outcome": outcome,
                "provider": provider,
                "last_error": last_error,
                "created_at": created_at,
                "sent_at": sent_at,
                "delivered_at": delivered_at,
                "delivered_at_exact": delivered_at_exact,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        event_type = d.pop("event_type")

        recipient = d.pop("recipient")

        subject = d.pop("subject")

        locale = d.pop("locale")

        status = AdminCustomerMailOutcomeStatus(d.pop("status"))

        outcome = AdminCustomerMailOutcomeOutcome(d.pop("outcome"))

        provider = d.pop("provider")

        last_error = d.pop("last_error")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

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

        def _parse_delivered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        delivered_at = _parse_delivered_at(d.pop("delivered_at"))

        delivered_at_exact = d.pop("delivered_at_exact")

        admin_customer_mail_outcome = cls(
            id=id,
            event_type=event_type,
            recipient=recipient,
            subject=subject,
            locale=locale,
            status=status,
            outcome=outcome,
            provider=provider,
            last_error=last_error,
            created_at=created_at,
            sent_at=sent_at,
            delivered_at=delivered_at,
            delivered_at_exact=delivered_at_exact,
        )

        admin_customer_mail_outcome.additional_properties = d
        return admin_customer_mail_outcome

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
