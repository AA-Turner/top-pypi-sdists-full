from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.affiliate_sales_page_sales_item import AffiliateSalesPageSalesItem


T = TypeVar("T", bound="AffiliateSalesPage")


@_attrs_define
class AffiliateSalesPage:
    """
    Attributes:
        next_before (None | UUID):
        sales (list[AffiliateSalesPageSalesItem]):
    """

    next_before: None | UUID
    sales: list[AffiliateSalesPageSalesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        next_before: None | str
        if isinstance(self.next_before, UUID):
            next_before = str(self.next_before)
        else:
            next_before = self.next_before

        sales = []
        for sales_item_data in self.sales:
            sales_item = sales_item_data.to_dict()
            sales.append(sales_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "next_before": next_before,
                "sales": sales,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_sales_page_sales_item import AffiliateSalesPageSalesItem  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_next_before(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_before_type_0 = UUID(data)

                return next_before_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        next_before = _parse_next_before(d.pop("next_before"))

        sales = []
        _sales = d.pop("sales")
        for sales_item_data in _sales:
            sales_item = AffiliateSalesPageSalesItem.from_dict(sales_item_data)

            sales.append(sales_item)

        affiliate_sales_page = cls(
            next_before=next_before,
            sales=sales,
        )

        affiliate_sales_page.additional_properties = d
        return affiliate_sales_page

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
