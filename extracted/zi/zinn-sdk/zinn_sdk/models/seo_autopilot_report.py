from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_autopilot_report_ai_mentions_item import SeoAutopilotReportAiMentionsItem
    from ..models.seo_autopilot_report_links import SeoAutopilotReportLinks
    from ..models.seo_autopilot_report_listings import SeoAutopilotReportListings
    from ..models.seo_autopilot_report_premium_directories import SeoAutopilotReportPremiumDirectories
    from ..models.seo_autopilot_report_search_item import SeoAutopilotReportSearchItem


T = TypeVar("T", bound="SeoAutopilotReport")


@_attrs_define
class SeoAutopilotReport:
    """
    Attributes:
        month (str):
        listings (SeoAutopilotReportListings):
        links (SeoAutopilotReportLinks):
        ai_mentions (list[SeoAutopilotReportAiMentionsItem]): Per customer brand, the month's latest finished AI-
            visibility check against the latest one before the month. Read from checks already run; viewing the report never
            asks an answer engine. `tracked: false` means the brand's website is not a watched AI-visibility target yet.
        search (list[SeoAutopilotReportSearchItem]): SEOAUTO r196: per brand, the month's latest finished rank run
            (Google positions for the tracked phrases) and domain-score run (domain score, estimated organic traffic), each
            against the latest one before the month. Read from runs already made; viewing the report never asks a search
            vendor. `tracked: false` means the brand's website is not a watched visibility target yet; `rank` /
            `domain_score` are null when no run finished in the month.
        premium_directories (SeoAutopilotReportPremiumDirectories | Unset): The optional paid premium directories
            (Loyalty bonus): how many the card offers now, and every one bought (any month), `in_progress` while staff list
            it.
    """

    month: str
    listings: SeoAutopilotReportListings
    links: SeoAutopilotReportLinks
    ai_mentions: list[SeoAutopilotReportAiMentionsItem]
    search: list[SeoAutopilotReportSearchItem]
    premium_directories: SeoAutopilotReportPremiumDirectories | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        month = self.month

        listings = self.listings.to_dict()

        links = self.links.to_dict()

        ai_mentions = []
        for ai_mentions_item_data in self.ai_mentions:
            ai_mentions_item = ai_mentions_item_data.to_dict()
            ai_mentions.append(ai_mentions_item)

        search = []
        for search_item_data in self.search:
            search_item = search_item_data.to_dict()
            search.append(search_item)

        premium_directories: dict[str, Any] | Unset = UNSET
        if not isinstance(self.premium_directories, Unset):
            premium_directories = self.premium_directories.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "month": month,
                "listings": listings,
                "links": links,
                "ai_mentions": ai_mentions,
                "search": search,
            }
        )
        if premium_directories is not UNSET:
            field_dict["premium_directories"] = premium_directories

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_report_ai_mentions_item import SeoAutopilotReportAiMentionsItem  # noqa: PLC0415
        from ..models.seo_autopilot_report_links import SeoAutopilotReportLinks  # noqa: PLC0415
        from ..models.seo_autopilot_report_listings import SeoAutopilotReportListings  # noqa: PLC0415
        from ..models.seo_autopilot_report_premium_directories import SeoAutopilotReportPremiumDirectories  # noqa: PLC0415
        from ..models.seo_autopilot_report_search_item import SeoAutopilotReportSearchItem  # noqa: PLC0415

        d = dict(src_dict)
        month = d.pop("month")

        listings = SeoAutopilotReportListings.from_dict(d.pop("listings"))

        links = SeoAutopilotReportLinks.from_dict(d.pop("links"))

        ai_mentions = []
        _ai_mentions = d.pop("ai_mentions")
        for ai_mentions_item_data in _ai_mentions:
            ai_mentions_item = SeoAutopilotReportAiMentionsItem.from_dict(ai_mentions_item_data)

            ai_mentions.append(ai_mentions_item)

        search = []
        _search = d.pop("search")
        for search_item_data in _search:
            search_item = SeoAutopilotReportSearchItem.from_dict(search_item_data)

            search.append(search_item)

        _premium_directories = d.pop("premium_directories", UNSET)
        premium_directories: SeoAutopilotReportPremiumDirectories | Unset
        if isinstance(_premium_directories, Unset):
            premium_directories = UNSET
        else:
            premium_directories = SeoAutopilotReportPremiumDirectories.from_dict(_premium_directories)

        seo_autopilot_report = cls(
            month=month,
            listings=listings,
            links=links,
            ai_mentions=ai_mentions,
            search=search,
            premium_directories=premium_directories,
        )

        seo_autopilot_report.additional_properties = d
        return seo_autopilot_report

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
