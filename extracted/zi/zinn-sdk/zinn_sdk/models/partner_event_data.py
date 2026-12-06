from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerEventData")


@_attrs_define
class PartnerEventData:
    """For `order.*`: `order_id`, `human_ref`, `status`, `previous_status`, `currency`, `total_minor`, `reason`,
    `reason_code`, `reason_message` and `held_line_ids`. On `order.partially_fulfilled`, `held_line_ids` lists the order
    lines that are held (their `line_id` on the order GETs; `[]` on every other event), and `reason` is a sentence safe
    to show the customer and `reason_code` its type (`delegation_unknown`, `registrant_local_presence`,
    `transfer_rejected`, `transfer_auth_code`, `transfer_pending`, or `delivery_failed`); both are "" when there is
    none. On `order.payment_failed`, `reason` is the payment provider's own text (unchanged), `reason_code` the decline
    class (`bank_declined`, `insufficient_funds`, `limit`, `authentication`, `card_expired`, `card_unusable`,
    `card_details`, `processing`, `unknown`, …) and `reason_message` the sentence to show your customer for that class,
    in the order owner's language — it never blames the customer's bank for a refusal that was not the bank's.
    `reason_message` is "" on every other event. For `partner.domain_*` (`partner.domain_registered`,
    `partner.domain_registration_failed`, `partner.domain_transferred_in`, `partner.domain_transfer_failed`): also
    `external_id` and `order_id` — the id of the order YOU placed for that domain, or `null` when the domain has none
    (or it was not placed through your API). For `domain.*`: `domain_id`, `fqdn`, `status`, and where known
    `previous_status`, `expires_at`, `nameservers` — except `domain.registrant_email_flagged` and
    `domain.registrant_email_confirmed`, which carry `registrant_email`, `deadline_at`, `suspended`, `domain_count` and
    `domains` (see `reportPartnerRegistrantEmailReminder`).

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        partner_event_data = cls()

        partner_event_data.additional_properties = d
        return partner_event_data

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
