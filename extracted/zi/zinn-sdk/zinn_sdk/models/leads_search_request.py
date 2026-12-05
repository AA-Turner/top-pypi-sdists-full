from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.leads_search_request_page_size import LeadsSearchRequestPageSize
from ..models.leads_search_request_sort import LeadsSearchRequestSort
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.leads_filters import LeadsFilters


T = TypeVar("T", bound="LeadsSearchRequest")


@_attrs_define
class LeadsSearchRequest:
    """
    Attributes:
        filters (LeadsFilters | Unset): Every list is optional; an empty filter matches every sellable lead.
        page (int | Unset):  Default: 1.
        page_size (LeadsSearchRequestPageSize | Unset):  Default: LeadsSearchRequestPageSize.VALUE_10.
        sort (LeadsSearchRequestSort | Unset):  Default: LeadsSearchRequestSort.NEWEST.
    """

    filters: LeadsFilters | Unset = UNSET
    page: int | Unset = 1
    page_size: LeadsSearchRequestPageSize | Unset = LeadsSearchRequestPageSize.VALUE_10
    sort: LeadsSearchRequestSort | Unset = LeadsSearchRequestSort.NEWEST
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        filters: dict[str, Any] | Unset = UNSET
        if not isinstance(self.filters, Unset):
            filters = self.filters.to_dict()

        page = self.page

        page_size: int | Unset = UNSET
        if not isinstance(self.page_size, Unset):
            page_size = self.page_size.value

        sort: str | Unset = UNSET
        if not isinstance(self.sort, Unset):
            sort = self.sort.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if filters is not UNSET:
            field_dict["filters"] = filters
        if page is not UNSET:
            field_dict["page"] = page
        if page_size is not UNSET:
            field_dict["page_size"] = page_size
        if sort is not UNSET:
            field_dict["sort"] = sort

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.leads_filters import LeadsFilters  # noqa: PLC0415

        d = dict(src_dict)
        _filters = d.pop("filters", UNSET)
        filters: LeadsFilters | Unset
        if isinstance(_filters, Unset):
            filters = UNSET
        else:
            filters = LeadsFilters.from_dict(_filters)

        page = d.pop("page", UNSET)

        _page_size = d.pop("page_size", UNSET)
        page_size: LeadsSearchRequestPageSize | Unset
        if isinstance(_page_size, Unset):
            page_size = UNSET
        else:
            page_size = LeadsSearchRequestPageSize(_page_size)

        _sort = d.pop("sort", UNSET)
        sort: LeadsSearchRequestSort | Unset
        if isinstance(_sort, Unset):
            sort = UNSET
        else:
            sort = LeadsSearchRequestSort(_sort)

        leads_search_request = cls(
            filters=filters,
            page=page,
            page_size=page_size,
            sort=sort,
        )

        leads_search_request.additional_properties = d
        return leads_search_request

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
