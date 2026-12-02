from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_google_link_choices_analytics_item import SeoGoogleLinkChoicesAnalyticsItem
    from ..models.seo_google_link_choices_business_item import SeoGoogleLinkChoicesBusinessItem
    from ..models.seo_google_link_choices_search_console_item import SeoGoogleLinkChoicesSearchConsoleItem


T = TypeVar("T", bound="SeoGoogleLinkChoices")


@_attrs_define
class SeoGoogleLinkChoices:
    """Only with `choices=1`.

    Attributes:
        search_console (list[SeoGoogleLinkChoicesSearchConsoleItem] | Unset):
        analytics (list[SeoGoogleLinkChoicesAnalyticsItem] | Unset):
        business (list[SeoGoogleLinkChoicesBusinessItem] | Unset):
    """

    search_console: list[SeoGoogleLinkChoicesSearchConsoleItem] | Unset = UNSET
    analytics: list[SeoGoogleLinkChoicesAnalyticsItem] | Unset = UNSET
    business: list[SeoGoogleLinkChoicesBusinessItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        search_console: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.search_console, Unset):
            search_console = []
            for search_console_item_data in self.search_console:
                search_console_item = search_console_item_data.to_dict()
                search_console.append(search_console_item)

        analytics: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.analytics, Unset):
            analytics = []
            for analytics_item_data in self.analytics:
                analytics_item = analytics_item_data.to_dict()
                analytics.append(analytics_item)

        business: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.business, Unset):
            business = []
            for business_item_data in self.business:
                business_item = business_item_data.to_dict()
                business.append(business_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if search_console is not UNSET:
            field_dict["search_console"] = search_console
        if analytics is not UNSET:
            field_dict["analytics"] = analytics
        if business is not UNSET:
            field_dict["business"] = business

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_google_link_choices_analytics_item import SeoGoogleLinkChoicesAnalyticsItem  # noqa: PLC0415
        from ..models.seo_google_link_choices_business_item import SeoGoogleLinkChoicesBusinessItem  # noqa: PLC0415
        from ..models.seo_google_link_choices_search_console_item import SeoGoogleLinkChoicesSearchConsoleItem  # noqa: PLC0415

        d = dict(src_dict)
        _search_console = d.pop("search_console", UNSET)
        search_console: list[SeoGoogleLinkChoicesSearchConsoleItem] | Unset = UNSET
        if _search_console is not UNSET:
            search_console = []
            for search_console_item_data in _search_console:
                search_console_item = SeoGoogleLinkChoicesSearchConsoleItem.from_dict(search_console_item_data)

                search_console.append(search_console_item)

        _analytics = d.pop("analytics", UNSET)
        analytics: list[SeoGoogleLinkChoicesAnalyticsItem] | Unset = UNSET
        if _analytics is not UNSET:
            analytics = []
            for analytics_item_data in _analytics:
                analytics_item = SeoGoogleLinkChoicesAnalyticsItem.from_dict(analytics_item_data)

                analytics.append(analytics_item)

        _business = d.pop("business", UNSET)
        business: list[SeoGoogleLinkChoicesBusinessItem] | Unset = UNSET
        if _business is not UNSET:
            business = []
            for business_item_data in _business:
                business_item = SeoGoogleLinkChoicesBusinessItem.from_dict(business_item_data)

                business.append(business_item)

        seo_google_link_choices = cls(
            search_console=search_console,
            analytics=analytics,
            business=business,
        )

        seo_google_link_choices.additional_properties = d
        return seo_google_link_choices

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
