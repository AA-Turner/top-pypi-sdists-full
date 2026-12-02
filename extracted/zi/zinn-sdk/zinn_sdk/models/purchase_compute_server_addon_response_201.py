from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_addon_purchase import ComputeAddonPurchase


T = TypeVar("T", bound="PurchaseComputeServerAddonResponse201")


@_attrs_define
class PurchaseComputeServerAddonResponse201:
    """
    Attributes:
        data (ComputeAddonPurchase): One paid option a tenant actually bought against one machine.

            ⛔ `status` is `cancelling`, not `ended`, after a removal. The thing is still running and still ours to pay for
            until its contract expires — the provider charges the term up front and refunds nothing. A screen that showed
            "removed" would be wrong in both directions at once.
    """

    data: ComputeAddonPurchase

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_addon_purchase import ComputeAddonPurchase  # noqa: PLC0415

        d = dict(src_dict)
        data = ComputeAddonPurchase.from_dict(d.pop("data"))

        purchase_compute_server_addon_response_201 = cls(
            data=data,
        )

        return purchase_compute_server_addon_response_201
