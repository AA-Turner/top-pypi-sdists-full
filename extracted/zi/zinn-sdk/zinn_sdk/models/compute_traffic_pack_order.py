from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_traffic_pack import ComputeTrafficPack


T = TypeVar("T", bound="ComputeTrafficPackOrder")


@_attrs_define
class ComputeTrafficPackOrder:
    """
    Attributes:
        pack (ComputeTrafficPack):
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subtotal_minor (int):
        tax_minor (int):
        total_minor (int):
        currency (str):
        expiry_note (str):
    """

    pack: ComputeTrafficPack
    order_id: UUID
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    currency: str
    expiry_note: str

    def to_dict(self) -> dict[str, Any]:
        pack = self.pack.to_dict()

        order_id = str(self.order_id)

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        currency = self.currency

        expiry_note = self.expiry_note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pack": pack,
                "order_id": order_id,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "currency": currency,
                "expiry_note": expiry_note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_traffic_pack import ComputeTrafficPack  # noqa: PLC0415

        d = dict(src_dict)
        pack = ComputeTrafficPack.from_dict(d.pop("pack"))

        order_id = UUID(d.pop("order_id"))

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        expiry_note = d.pop("expiry_note")

        compute_traffic_pack_order = cls(
            pack=pack,
            order_id=order_id,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            currency=currency,
            expiry_note=expiry_note,
        )

        return compute_traffic_pack_order
