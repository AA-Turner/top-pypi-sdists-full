from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeAddonPurchaseRequest")


@_attrs_define
class ComputeAddonPurchaseRequest:
    """
    Attributes:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    offer_id: UUID

    def to_dict(self) -> dict[str, Any]:
        offer_id = str(self.offer_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "offer_id": offer_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        offer_id = UUID(d.pop("offer_id"))

        compute_addon_purchase_request = cls(
            offer_id=offer_id,
        )

        return compute_addon_purchase_request
