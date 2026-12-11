from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.leads_search_result_currency import LeadsSearchResultCurrency

if TYPE_CHECKING:
    from ..models.leads_search_result_packs_item import LeadsSearchResultPacksItem
    from ..models.leads_search_sample import LeadsSearchSample


T = TypeVar("T", bound="LeadsSearchResult")


@_attrs_define
class LeadsSearchResult:
    """
    Attributes:
        count (int):
        page (int):
        page_size (int):
        sort (str):
        sample (list[LeadsSearchSample]):
        unit_price_micros (int): The price of one lead in millionths of a US dollar (integer, never a float).
        packs (list[LeadsSearchResultPacksItem]): The lead packs, smallest first (500, 1,000, 5,000, 10,000): an order
            of at least a pack's size is priced per lead at that pack's rate; `total_minor` is the whole pack in USD cents.
            Catalogue rows, never typed in the client.
        currency (LeadsSearchResultCurrency):
        livefind_unit_price_micros (int): The price of one lead found live by a vendor for the order (Live Find), in
            millionths of a US dollar.
        livefind_max_quantity (int): The most leads one Live Find order may ask for.
    """

    count: int
    page: int
    page_size: int
    sort: str
    sample: list[LeadsSearchSample]
    unit_price_micros: int
    packs: list[LeadsSearchResultPacksItem]
    currency: LeadsSearchResultCurrency
    livefind_unit_price_micros: int
    livefind_max_quantity: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        page = self.page

        page_size = self.page_size

        sort = self.sort

        sample = []
        for sample_item_data in self.sample:
            sample_item = sample_item_data.to_dict()
            sample.append(sample_item)

        unit_price_micros = self.unit_price_micros

        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        currency = self.currency.value

        livefind_unit_price_micros = self.livefind_unit_price_micros

        livefind_max_quantity = self.livefind_max_quantity

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "page": page,
                "page_size": page_size,
                "sort": sort,
                "sample": sample,
                "unit_price_micros": unit_price_micros,
                "packs": packs,
                "currency": currency,
                "livefind_unit_price_micros": livefind_unit_price_micros,
                "livefind_max_quantity": livefind_max_quantity,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.leads_search_result_packs_item import LeadsSearchResultPacksItem  # noqa: PLC0415
        from ..models.leads_search_sample import LeadsSearchSample  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count")

        page = d.pop("page")

        page_size = d.pop("page_size")

        sort = d.pop("sort")

        sample = []
        _sample = d.pop("sample")
        for sample_item_data in _sample:
            sample_item = LeadsSearchSample.from_dict(sample_item_data)

            sample.append(sample_item)

        unit_price_micros = d.pop("unit_price_micros")

        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = LeadsSearchResultPacksItem.from_dict(packs_item_data)

            packs.append(packs_item)

        currency = LeadsSearchResultCurrency(d.pop("currency"))

        livefind_unit_price_micros = d.pop("livefind_unit_price_micros")

        livefind_max_quantity = d.pop("livefind_max_quantity")

        leads_search_result = cls(
            count=count,
            page=page,
            page_size=page_size,
            sort=sort,
            sample=sample,
            unit_price_micros=unit_price_micros,
            packs=packs,
            currency=currency,
            livefind_unit_price_micros=livefind_unit_price_micros,
            livefind_max_quantity=livefind_max_quantity,
        )

        leads_search_result.additional_properties = d
        return leads_search_result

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
