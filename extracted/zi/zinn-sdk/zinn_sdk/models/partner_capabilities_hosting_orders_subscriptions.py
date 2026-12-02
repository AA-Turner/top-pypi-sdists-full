from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="PartnerCapabilitiesHostingOrdersSubscriptions")


@_attrs_define
class PartnerCapabilitiesHostingOrdersSubscriptions:
    """ADR 0036 (owner ruling 2026-09-28). `multiple`: a customer may hold ANY number of plan subscriptions, on any product
    line, several on the same line included, and a paid hosting order ADDS a plan — it never cancels or supersedes
    another. `replaces_subscription_id`: an order may name the ONE live plan subscription it replaces (an upgrade or
    downgrade on the same product line); exactly that one is cancelled when the order is fulfilled and its sites move
    onto the new plan. `replace_refusal_codes` are the `details[0].code` values that field can be refused with.

        Attributes:
            multiple (bool):
            replaces_subscription_id (bool):
            replace_refusal_codes (list[str]):
    """

    multiple: bool
    replaces_subscription_id: bool
    replace_refusal_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        multiple = self.multiple

        replaces_subscription_id = self.replaces_subscription_id

        replace_refusal_codes = self.replace_refusal_codes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "multiple": multiple,
                "replaces_subscription_id": replaces_subscription_id,
                "replace_refusal_codes": replace_refusal_codes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        multiple = d.pop("multiple")

        replaces_subscription_id = d.pop("replaces_subscription_id")

        replace_refusal_codes = cast(list[str], d.pop("replace_refusal_codes"))

        partner_capabilities_hosting_orders_subscriptions = cls(
            multiple=multiple,
            replaces_subscription_id=replaces_subscription_id,
            replace_refusal_codes=replace_refusal_codes,
        )

        return partner_capabilities_hosting_orders_subscriptions
