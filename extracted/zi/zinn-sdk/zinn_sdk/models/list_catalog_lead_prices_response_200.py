from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.list_catalog_lead_prices_response_200_data import ListCatalogLeadPricesResponse200Data


T = TypeVar("T", bound="ListCatalogLeadPricesResponse200")


@_attrs_define
class ListCatalogLeadPricesResponse200:
    """
    Attributes:
        data (ListCatalogLeadPricesResponse200Data):
    """

    data: ListCatalogLeadPricesResponse200Data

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
        from ..models.list_catalog_lead_prices_response_200_data import ListCatalogLeadPricesResponse200Data  # noqa: PLC0415

        d = dict(src_dict)
        data = ListCatalogLeadPricesResponse200Data.from_dict(d.pop("data"))

        list_catalog_lead_prices_response_200 = cls(
            data=data,
        )

        return list_catalog_lead_prices_response_200
