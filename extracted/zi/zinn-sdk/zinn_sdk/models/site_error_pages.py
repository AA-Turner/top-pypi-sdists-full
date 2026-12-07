from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_error_page import SiteErrorPage


T = TypeVar("T", bound="SiteErrorPages")


@_attrs_define
class SiteErrorPages:
    """A site's custom error pages, as the machine serving it reports them.

    Attributes:
        pages (list[SiteErrorPage]): One row per status code that has a custom page; empty = the server's own.
        offered_codes (list[int]): The status codes that may have a custom page.
    """

    pages: list[SiteErrorPage]
    offered_codes: list[int]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pages = []
        for pages_item_data in self.pages:
            pages_item = pages_item_data.to_dict()
            pages.append(pages_item)

        offered_codes = self.offered_codes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pages": pages,
                "offered_codes": offered_codes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_error_page import SiteErrorPage  # noqa: PLC0415

        d = dict(src_dict)
        pages = []
        _pages = d.pop("pages")
        for pages_item_data in _pages:
            pages_item = SiteErrorPage.from_dict(pages_item_data)

            pages.append(pages_item)

        offered_codes = cast(list[int], d.pop("offered_codes"))

        site_error_pages = cls(
            pages=pages,
            offered_codes=offered_codes,
        )

        site_error_pages.additional_properties = d
        return site_error_pages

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
