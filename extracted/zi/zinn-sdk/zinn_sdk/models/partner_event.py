from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_event_data import PartnerEventData


T = TypeVar("T", bound="PartnerEvent")


@_attrs_define
class PartnerEvent:
    """
    Attributes:
        id (UUID): Unique per event; de-duplicate on it. Also the cursor.
        type_ (str): An `order.*` (`placed`, `paid`, `payment_failed`, `fulfilled`, `partially_fulfilled`, `canceled`,
            `refunded`) or `domain.*` (`registered`, `registration_failed`, `nameservers_changed`, `expiring`, `expired`,
            `renewed`, `entered_redemption`, `restored`, `suspended`, `transferred_out`, `deleted`, `transferred_in`,
            `transfer_failed`, `transfer_awaiting_approval`) event.
        occurred_at (datetime.datetime):
        external_id (str): Your id for the customer the event concerns.
        data (PartnerEventData): For `order.*`: `order_id`, `human_ref`, `status`, `previous_status`, `currency`,
            `total_minor`, `reason`, `reason_code`, `reason_message` and `held_line_ids`. On `order.partially_fulfilled`,
            `held_line_ids` lists the order lines that are held (their `line_id` on the order GETs; `[]` on every other
            event), and `reason` is a sentence safe to show the customer and `reason_code` its type (`delegation_unknown`,
            `registrant_local_presence`, `transfer_rejected`, `transfer_auth_code`, `transfer_pending`, or
            `delivery_failed`); both are "" when there is none. On `order.payment_failed`, `reason` is the payment
            provider's own text (unchanged), `reason_code` the decline class (`bank_declined`, `insufficient_funds`,
            `limit`, `authentication`, `card_expired`, `card_unusable`, `card_details`, `processing`, `unknown`, …) and
            `reason_message` the sentence to show your customer for that class, in the order owner's language — it never
            blames the customer's bank for a refusal that was not the bank's. `reason_message` is "" on every other event.
            For `partner.domain_*` (`partner.domain_registered`, `partner.domain_registration_failed`,
            `partner.domain_transferred_in`, `partner.domain_transfer_failed`): also `external_id` and `order_id` — the id
            of the order YOU placed for that domain, or `null` when the domain has none (or it was not placed through your
            API). For `domain.*`: `domain_id`, `fqdn`, `status`, and where known `previous_status`, `expires_at`,
            `nameservers` — except `domain.registrant_email_flagged` and `domain.registrant_email_confirmed`, which carry
            `registrant_email`, `deadline_at`, `suspended`, `domain_count` and `domains` (see
            `reportPartnerRegistrantEmailReminder`).
    """

    id: UUID
    type_: str
    occurred_at: datetime.datetime
    external_id: str
    data: PartnerEventData
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        type_ = self.type_

        occurred_at = self.occurred_at.isoformat()

        external_id = self.external_id

        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "type": type_,
                "occurred_at": occurred_at,
                "external_id": external_id,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_event_data import PartnerEventData  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        type_ = d.pop("type")

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        external_id = d.pop("external_id")

        data = PartnerEventData.from_dict(d.pop("data"))

        partner_event = cls(
            id=id,
            type_=type_,
            occurred_at=occurred_at,
            external_id=external_id,
            data=data,
        )

        partner_event.additional_properties = d
        return partner_event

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
