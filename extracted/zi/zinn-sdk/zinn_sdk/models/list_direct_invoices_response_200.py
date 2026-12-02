from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.direct_invoice import DirectInvoice
    from ..models.list_direct_invoices_response_200_outstanding_minor import (
        ListDirectInvoicesResponse200OutstandingMinor,
    )
    from ..models.list_direct_invoices_response_200_overdue_minor import ListDirectInvoicesResponse200OverdueMinor


T = TypeVar("T", bound="ListDirectInvoicesResponse200")


@_attrs_define
class ListDirectInvoicesResponse200:
    """
    Attributes:
        items (list[DirectInvoice]):
        total (int): Every matching row, not just the window returned. A cap that read as an empty tail is what this
            number exists to prevent.
        returned (int):
        outstanding_minor (ListDirectInvoicesResponse200OutstandingMinor): {currency: minor units} still owed on sent
            invoices.
        overdue_minor (ListDirectInvoicesResponse200OverdueMinor): {currency: minor units} past their due date.
    """

    items: list[DirectInvoice]
    total: int
    returned: int
    outstanding_minor: ListDirectInvoicesResponse200OutstandingMinor
    overdue_minor: ListDirectInvoicesResponse200OverdueMinor
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        total = self.total

        returned = self.returned

        outstanding_minor = self.outstanding_minor.to_dict()

        overdue_minor = self.overdue_minor.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "total": total,
                "returned": returned,
                "outstanding_minor": outstanding_minor,
                "overdue_minor": overdue_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.direct_invoice import DirectInvoice  # noqa: PLC0415
        from ..models.list_direct_invoices_response_200_outstanding_minor import (
            ListDirectInvoicesResponse200OutstandingMinor,  # noqa: PLC0415
        )
        from ..models.list_direct_invoices_response_200_overdue_minor import ListDirectInvoicesResponse200OverdueMinor  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = DirectInvoice.from_dict(items_item_data)

            items.append(items_item)

        total = d.pop("total")

        returned = d.pop("returned")

        outstanding_minor = ListDirectInvoicesResponse200OutstandingMinor.from_dict(d.pop("outstanding_minor"))

        overdue_minor = ListDirectInvoicesResponse200OverdueMinor.from_dict(d.pop("overdue_minor"))

        list_direct_invoices_response_200 = cls(
            items=items,
            total=total,
            returned=returned,
            outstanding_minor=outstanding_minor,
            overdue_minor=overdue_minor,
        )

        list_direct_invoices_response_200.additional_properties = d
        return list_direct_invoices_response_200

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
