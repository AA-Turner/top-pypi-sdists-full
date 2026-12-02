from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.page_meta import PageMeta
    from ..models.public_tld_price_row import PublicTldPriceRow
    from ..models.public_tld_pricing_summary import PublicTldPricingSummary


T = TypeVar("T", bound="PublicTldPricingPage")


@_attrs_define
class PublicTldPricingPage:
    """
    Attributes:
        data (list[PublicTldPriceRow]):
        page (PageMeta):
        summary (PublicTldPricingSummary | Unset): Whole-collection facts, counted rather than derived from the page in
            hand. First page only.
        related (list[PublicTldPriceRow] | Unset): Neighbour extensions worth offering beside an exact-TLD `q`. Absent
            when `q` is empty, is not an extension we sell, or on any page but the first.
    """

    data: list[PublicTldPriceRow]
    page: PageMeta
    summary: PublicTldPricingSummary | Unset = UNSET
    related: list[PublicTldPriceRow] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        related: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.related, Unset):
            related = []
            for related_item_data in self.related:
                related_item = related_item_data.to_dict()
                related.append(related_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary
        if related is not UNSET:
            field_dict["related"] = related

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_meta import PageMeta  # noqa: PLC0415
        from ..models.public_tld_price_row import PublicTldPriceRow  # noqa: PLC0415
        from ..models.public_tld_pricing_summary import PublicTldPricingSummary  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = PublicTldPriceRow.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        _summary = d.pop("summary", UNSET)
        summary: PublicTldPricingSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = PublicTldPricingSummary.from_dict(_summary)

        _related = d.pop("related", UNSET)
        related: list[PublicTldPriceRow] | Unset = UNSET
        if _related is not UNSET:
            related = []
            for related_item_data in _related:
                related_item = PublicTldPriceRow.from_dict(related_item_data)

                related.append(related_item)

        public_tld_pricing_page = cls(
            data=data,
            page=page,
            summary=summary,
            related=related,
        )

        public_tld_pricing_page.additional_properties = d
        return public_tld_pricing_page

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
