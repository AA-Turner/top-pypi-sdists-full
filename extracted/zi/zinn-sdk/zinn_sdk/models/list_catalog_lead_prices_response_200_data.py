from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.list_catalog_lead_prices_response_200_data_currency import ListCatalogLeadPricesResponse200DataCurrency

T = TypeVar("T", bound="ListCatalogLeadPricesResponse200Data")


@_attrs_define
class ListCatalogLeadPricesResponse200Data:
    """
    Attributes:
        currency (ListCatalogLeadPricesResponse200DataCurrency):
        stored_micros (int | None): Price of one stored lead, millionths of a US dollar.
        live_find_micros (int | None): Price of one new lead found live, millionths of a US dollar.
    """

    currency: ListCatalogLeadPricesResponse200DataCurrency
    stored_micros: int | None
    live_find_micros: int | None

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency.value

        stored_micros: int | None
        stored_micros = self.stored_micros

        live_find_micros: int | None
        live_find_micros = self.live_find_micros

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "currency": currency,
                "stored_micros": stored_micros,
                "live_find_micros": live_find_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = ListCatalogLeadPricesResponse200DataCurrency(d.pop("currency"))

        def _parse_stored_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        stored_micros = _parse_stored_micros(d.pop("stored_micros"))

        def _parse_live_find_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        live_find_micros = _parse_live_find_micros(d.pop("live_find_micros"))

        list_catalog_lead_prices_response_200_data = cls(
            currency=currency,
            stored_micros=stored_micros,
            live_find_micros=live_find_micros,
        )

        return list_catalog_lead_prices_response_200_data
