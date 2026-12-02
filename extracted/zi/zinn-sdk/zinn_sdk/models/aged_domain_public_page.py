from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.aged_domain_public_page_currency import AgedDomainPublicPageCurrency

if TYPE_CHECKING:
    from ..models.aged_domain_public_page_applied import AgedDomainPublicPageApplied
    from ..models.aged_domain_public_page_data_item import AgedDomainPublicPageDataItem
    from ..models.aged_domain_public_page_facets import AgedDomainPublicPageFacets


T = TypeVar("T", bound="AgedDomainPublicPage")


@_attrs_define
class AgedDomainPublicPage:
    """
    Attributes:
        data (list[AgedDomainPublicPageDataItem]):
        total (int):
        page (int):
        per_page (int):
        applied (AgedDomainPublicPageApplied):
        currency (AgedDomainPublicPageCurrency):
        facets (AgedDomainPublicPageFacets):
    """

    data: list[AgedDomainPublicPageDataItem]
    total: int
    page: int
    per_page: int
    applied: AgedDomainPublicPageApplied
    currency: AgedDomainPublicPageCurrency
    facets: AgedDomainPublicPageFacets
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        page = self.page

        per_page = self.per_page

        applied = self.applied.to_dict()

        currency = self.currency.value

        facets = self.facets.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "page": page,
                "per_page": per_page,
                "applied": applied,
                "currency": currency,
                "facets": facets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain_public_page_applied import AgedDomainPublicPageApplied  # noqa: PLC0415
        from ..models.aged_domain_public_page_data_item import AgedDomainPublicPageDataItem  # noqa: PLC0415
        from ..models.aged_domain_public_page_facets import AgedDomainPublicPageFacets  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AgedDomainPublicPageDataItem.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        page = d.pop("page")

        per_page = d.pop("per_page")

        applied = AgedDomainPublicPageApplied.from_dict(d.pop("applied"))

        currency = AgedDomainPublicPageCurrency(d.pop("currency"))

        facets = AgedDomainPublicPageFacets.from_dict(d.pop("facets"))

        aged_domain_public_page = cls(
            data=data,
            total=total,
            page=page,
            per_page=per_page,
            applied=applied,
            currency=currency,
            facets=facets,
        )

        aged_domain_public_page.additional_properties = d
        return aged_domain_public_page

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
