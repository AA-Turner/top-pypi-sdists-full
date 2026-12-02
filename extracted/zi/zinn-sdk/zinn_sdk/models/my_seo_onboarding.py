from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.my_seo_onboarding_contact_method import MySeoOnboardingContactMethod
from ..models.my_seo_onboarding_search_console import MySeoOnboardingSearchConsole

if TYPE_CHECKING:
    from ..models.my_seo_onboarding_keyword import MySeoOnboardingKeyword


T = TypeVar("T", bound="MySeoOnboarding")


@_attrs_define
class MySeoOnboarding:
    """
    Attributes:
        engagement_id (UUID):
        website (str):
        country (str):
        keywords (list[MySeoOnboardingKeyword]):
        max_keywords (int | None):
        max_points (int | None):
        main_language (str):
        site_age (str):
        earlier_seo (str):
        main_goal (str):
        avoid (str):
        competitors (list[str]):
        contact_method (MySeoOnboardingContactMethod):
        search_console (MySeoOnboardingSearchConsole):
        earlier_reports (list[str]):
        completed_at (datetime.datetime | None):
    """

    engagement_id: UUID
    website: str
    country: str
    keywords: list[MySeoOnboardingKeyword]
    max_keywords: int | None
    max_points: int | None
    main_language: str
    site_age: str
    earlier_seo: str
    main_goal: str
    avoid: str
    competitors: list[str]
    contact_method: MySeoOnboardingContactMethod
    search_console: MySeoOnboardingSearchConsole
    earlier_reports: list[str]
    completed_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        engagement_id = str(self.engagement_id)

        website = self.website

        country = self.country

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        max_keywords: int | None
        max_keywords = self.max_keywords

        max_points: int | None
        max_points = self.max_points

        main_language = self.main_language

        site_age = self.site_age

        earlier_seo = self.earlier_seo

        main_goal = self.main_goal

        avoid = self.avoid

        competitors = self.competitors

        contact_method = self.contact_method.value

        search_console = self.search_console.value

        earlier_reports = self.earlier_reports

        completed_at: None | str
        if isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "engagement_id": engagement_id,
                "website": website,
                "country": country,
                "keywords": keywords,
                "max_keywords": max_keywords,
                "max_points": max_points,
                "main_language": main_language,
                "site_age": site_age,
                "earlier_seo": earlier_seo,
                "main_goal": main_goal,
                "avoid": avoid,
                "competitors": competitors,
                "contact_method": contact_method,
                "search_console": search_console,
                "earlier_reports": earlier_reports,
                "completed_at": completed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.my_seo_onboarding_keyword import MySeoOnboardingKeyword  # noqa: PLC0415

        d = dict(src_dict)
        engagement_id = UUID(d.pop("engagement_id"))

        website = d.pop("website")

        country = d.pop("country")

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = MySeoOnboardingKeyword.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        def _parse_max_keywords(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_keywords = _parse_max_keywords(d.pop("max_keywords"))

        def _parse_max_points(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_points = _parse_max_points(d.pop("max_points"))

        main_language = d.pop("main_language")

        site_age = d.pop("site_age")

        earlier_seo = d.pop("earlier_seo")

        main_goal = d.pop("main_goal")

        avoid = d.pop("avoid")

        competitors = cast(list[str], d.pop("competitors"))

        contact_method = MySeoOnboardingContactMethod(d.pop("contact_method"))

        search_console = MySeoOnboardingSearchConsole(d.pop("search_console"))

        earlier_reports = cast(list[str], d.pop("earlier_reports"))

        def _parse_completed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        completed_at = _parse_completed_at(d.pop("completed_at"))

        my_seo_onboarding = cls(
            engagement_id=engagement_id,
            website=website,
            country=country,
            keywords=keywords,
            max_keywords=max_keywords,
            max_points=max_points,
            main_language=main_language,
            site_age=site_age,
            earlier_seo=earlier_seo,
            main_goal=main_goal,
            avoid=avoid,
            competitors=competitors,
            contact_method=contact_method,
            search_console=search_console,
            earlier_reports=earlier_reports,
            completed_at=completed_at,
        )

        my_seo_onboarding.additional_properties = d
        return my_seo_onboarding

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
