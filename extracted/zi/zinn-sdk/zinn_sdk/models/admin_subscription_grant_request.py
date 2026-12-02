from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_subscription_grant_request_kind import AdminSubscriptionGrantRequestKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminSubscriptionGrantRequest")


@_attrs_define
class AdminSubscriptionGrantRequest:
    """A mid-cycle grant. `kind: "days"` needs `days`; `kind: "credit"` needs `amount_minor` + `currency`; `kind:
    "restore_owing"` needs `reason`.

        Attributes:
            kind (AdminSubscriptionGrantRequestKind):
            days (int | Unset): Free days to add (kind `days`).
            amount_minor (int | Unset): Credit to grant in integer minor units (kind `credit`, §2.8).
            currency (str | Unset): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example:
                USD.
            subscription_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            reason (str | Unset):
    """

    kind: AdminSubscriptionGrantRequestKind
    days: int | Unset = UNSET
    amount_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    subscription_id: UUID | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        days = self.days

        amount_minor = self.amount_minor

        currency = self.currency

        subscription_id: str | Unset = UNSET
        if not isinstance(self.subscription_id, Unset):
            subscription_id = str(self.subscription_id)

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if days is not UNSET:
            field_dict["days"] = days
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdminSubscriptionGrantRequestKind(d.pop("kind"))

        days = d.pop("days", UNSET)

        amount_minor = d.pop("amount_minor", UNSET)

        currency = d.pop("currency", UNSET)

        _subscription_id = d.pop("subscription_id", UNSET)
        subscription_id: UUID | Unset
        if isinstance(_subscription_id, Unset):
            subscription_id = UNSET
        else:
            subscription_id = UUID(_subscription_id)

        reason = d.pop("reason", UNSET)

        admin_subscription_grant_request = cls(
            kind=kind,
            days=days,
            amount_minor=amount_minor,
            currency=currency,
            subscription_id=subscription_id,
            reason=reason,
        )

        admin_subscription_grant_request.additional_properties = d
        return admin_subscription_grant_request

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
