from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_addon_purchase_interval import ComputeAddonPurchaseInterval
from ..models.compute_addon_purchase_kind import ComputeAddonPurchaseKind
from ..models.compute_addon_purchase_status import ComputeAddonPurchaseStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeAddonPurchase")


@_attrs_define
class ComputeAddonPurchase:
    """One paid option a tenant actually bought against one machine.

    ⛔ `status` is `cancelling`, not `ended`, after a removal. The thing is still running and still ours to pay for until
    its contract expires — the provider charges the term up front and refunds nothing. A screen that showed "removed"
    would be wrong in both directions at once.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            kind (ComputeAddonPurchaseKind):
            label (str):
            status (ComputeAddonPurchaseStatus):
            amount_minor (int): What the customer agreed to pay, captured at the moment of sale — not re-read from the
                catalogue, which may have been repriced since.
            currency (str):
            interval (ComputeAddonPurchaseInterval):
            created_at (datetime.datetime):
            vendor_addon_id (str | Unset): STAFF ONLY. The provider's id for the add-on contract.
            vendor_cost_minor (int | Unset): STAFF ONLY.
    """

    id: UUID
    kind: ComputeAddonPurchaseKind
    label: str
    status: ComputeAddonPurchaseStatus
    amount_minor: int
    currency: str
    interval: ComputeAddonPurchaseInterval
    created_at: datetime.datetime
    vendor_addon_id: str | Unset = UNSET
    vendor_cost_minor: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        label = self.label

        status = self.status.value

        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval.value

        created_at = self.created_at.isoformat()

        vendor_addon_id = self.vendor_addon_id

        vendor_cost_minor = self.vendor_cost_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "label": label,
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
                "created_at": created_at,
            }
        )
        if vendor_addon_id is not UNSET:
            field_dict["vendor_addon_id"] = vendor_addon_id
        if vendor_cost_minor is not UNSET:
            field_dict["vendor_cost_minor"] = vendor_cost_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = ComputeAddonPurchaseKind(d.pop("kind"))

        label = d.pop("label")

        status = ComputeAddonPurchaseStatus(d.pop("status"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        interval = ComputeAddonPurchaseInterval(d.pop("interval"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        vendor_addon_id = d.pop("vendor_addon_id", UNSET)

        vendor_cost_minor = d.pop("vendor_cost_minor", UNSET)

        compute_addon_purchase = cls(
            id=id,
            kind=kind,
            label=label,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
            created_at=created_at,
            vendor_addon_id=vendor_addon_id,
            vendor_cost_minor=vendor_cost_minor,
        )

        return compute_addon_purchase
