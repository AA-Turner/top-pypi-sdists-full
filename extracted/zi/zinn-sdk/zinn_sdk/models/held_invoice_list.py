from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.held_invoice_list_counts import HeldInvoiceListCounts
    from ..models.held_invoice_order import HeldInvoiceOrder


T = TypeVar("T", bound="HeldInvoiceList")


@_attrs_define
class HeldInvoiceList:
    """
    Attributes:
        data (list[HeldInvoiceOrder]):
        decided (list[HeldInvoiceOrder]):
        counts (HeldInvoiceListCounts):
    """

    data: list[HeldInvoiceOrder]
    decided: list[HeldInvoiceOrder]
    counts: HeldInvoiceListCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        decided = []
        for decided_item_data in self.decided:
            decided_item = decided_item_data.to_dict()
            decided.append(decided_item)

        counts = self.counts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "decided": decided,
                "counts": counts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.held_invoice_list_counts import HeldInvoiceListCounts  # noqa: PLC0415
        from ..models.held_invoice_order import HeldInvoiceOrder  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = HeldInvoiceOrder.from_dict(data_item_data)

            data.append(data_item)

        decided = []
        _decided = d.pop("decided")
        for decided_item_data in _decided:
            decided_item = HeldInvoiceOrder.from_dict(decided_item_data)

            decided.append(decided_item)

        counts = HeldInvoiceListCounts.from_dict(d.pop("counts"))

        held_invoice_list = cls(
            data=data,
            decided=decided,
            counts=counts,
        )

        held_invoice_list.additional_properties = d
        return held_invoice_list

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
