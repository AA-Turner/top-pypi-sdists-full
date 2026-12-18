from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_update_input_contact_method import SeoClientUpdateInputContactMethod
from ..models.seo_client_update_input_search_console import SeoClientUpdateInputSearchConsole
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_client_keyword import SeoClientKeyword


T = TypeVar("T", bound="SeoClientUpdateInput")


@_attrs_define
class SeoClientUpdateInput:
    """Every field optional; only the fields sent change.

    Attributes:
        name (str | Unset):
        website (str | Unset):
        email (str | Unset):
        telegram_username (str | Unset):
        country (str | Unset):
        vat_number (str | Unset):
        locale (str | Unset):
        keyword_allowance (int | None | Unset): Whole number only; a string of digits is accepted, anything else is
            refused with refusal.seoClients.badAllowance.
        allowance_override (bool | Unset):
        keywords (list[SeoClientKeyword] | Unset):
        saved_as (str | Unset):
        main_language (str | Unset):
        site_age (str | Unset):
        earlier_seo (str | Unset):
        onsite_work (str | Unset):
        competitors (list[str] | Unset):
        main_goal (str | Unset):
        avoid (str | Unset):
        contact_method (SeoClientUpdateInputContactMethod | Unset):
        search_console (SeoClientUpdateInputSearchConsole | Unset):
        onboarding_complete (bool | Unset): True stamps onboarding complete now; false clears it.
    """

    name: str | Unset = UNSET
    website: str | Unset = UNSET
    email: str | Unset = UNSET
    telegram_username: str | Unset = UNSET
    country: str | Unset = UNSET
    vat_number: str | Unset = UNSET
    locale: str | Unset = UNSET
    keyword_allowance: int | None | Unset = UNSET
    allowance_override: bool | Unset = UNSET
    keywords: list[SeoClientKeyword] | Unset = UNSET
    saved_as: str | Unset = UNSET
    main_language: str | Unset = UNSET
    site_age: str | Unset = UNSET
    earlier_seo: str | Unset = UNSET
    onsite_work: str | Unset = UNSET
    competitors: list[str] | Unset = UNSET
    main_goal: str | Unset = UNSET
    avoid: str | Unset = UNSET
    contact_method: SeoClientUpdateInputContactMethod | Unset = UNSET
    search_console: SeoClientUpdateInputSearchConsole | Unset = UNSET
    onboarding_complete: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        website = self.website

        email = self.email

        telegram_username = self.telegram_username

        country = self.country

        vat_number = self.vat_number

        locale = self.locale

        keyword_allowance: int | None | Unset
        if isinstance(self.keyword_allowance, Unset):
            keyword_allowance = UNSET
        else:
            keyword_allowance = self.keyword_allowance

        allowance_override = self.allowance_override

        keywords: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = []
            for keywords_item_data in self.keywords:
                keywords_item = keywords_item_data.to_dict()
                keywords.append(keywords_item)

        saved_as = self.saved_as

        main_language = self.main_language

        site_age = self.site_age

        earlier_seo = self.earlier_seo

        onsite_work = self.onsite_work

        competitors: list[str] | Unset = UNSET
        if not isinstance(self.competitors, Unset):
            competitors = self.competitors

        main_goal = self.main_goal

        avoid = self.avoid

        contact_method: str | Unset = UNSET
        if not isinstance(self.contact_method, Unset):
            contact_method = self.contact_method.value

        search_console: str | Unset = UNSET
        if not isinstance(self.search_console, Unset):
            search_console = self.search_console.value

        onboarding_complete = self.onboarding_complete

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if website is not UNSET:
            field_dict["website"] = website
        if email is not UNSET:
            field_dict["email"] = email
        if telegram_username is not UNSET:
            field_dict["telegram_username"] = telegram_username
        if country is not UNSET:
            field_dict["country"] = country
        if vat_number is not UNSET:
            field_dict["vat_number"] = vat_number
        if locale is not UNSET:
            field_dict["locale"] = locale
        if keyword_allowance is not UNSET:
            field_dict["keyword_allowance"] = keyword_allowance
        if allowance_override is not UNSET:
            field_dict["allowance_override"] = allowance_override
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if saved_as is not UNSET:
            field_dict["saved_as"] = saved_as
        if main_language is not UNSET:
            field_dict["main_language"] = main_language
        if site_age is not UNSET:
            field_dict["site_age"] = site_age
        if earlier_seo is not UNSET:
            field_dict["earlier_seo"] = earlier_seo
        if onsite_work is not UNSET:
            field_dict["onsite_work"] = onsite_work
        if competitors is not UNSET:
            field_dict["competitors"] = competitors
        if main_goal is not UNSET:
            field_dict["main_goal"] = main_goal
        if avoid is not UNSET:
            field_dict["avoid"] = avoid
        if contact_method is not UNSET:
            field_dict["contact_method"] = contact_method
        if search_console is not UNSET:
            field_dict["search_console"] = search_console
        if onboarding_complete is not UNSET:
            field_dict["onboarding_complete"] = onboarding_complete

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_client_keyword import SeoClientKeyword  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        website = d.pop("website", UNSET)

        email = d.pop("email", UNSET)

        telegram_username = d.pop("telegram_username", UNSET)

        country = d.pop("country", UNSET)

        vat_number = d.pop("vat_number", UNSET)

        locale = d.pop("locale", UNSET)

        def _parse_keyword_allowance(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        keyword_allowance = _parse_keyword_allowance(d.pop("keyword_allowance", UNSET))

        allowance_override = d.pop("allowance_override", UNSET)

        _keywords = d.pop("keywords", UNSET)
        keywords: list[SeoClientKeyword] | Unset = UNSET
        if _keywords is not UNSET:
            keywords = []
            for keywords_item_data in _keywords:
                keywords_item = SeoClientKeyword.from_dict(keywords_item_data)

                keywords.append(keywords_item)

        saved_as = d.pop("saved_as", UNSET)

        main_language = d.pop("main_language", UNSET)

        site_age = d.pop("site_age", UNSET)

        earlier_seo = d.pop("earlier_seo", UNSET)

        onsite_work = d.pop("onsite_work", UNSET)

        competitors = cast(list[str], d.pop("competitors", UNSET))

        main_goal = d.pop("main_goal", UNSET)

        avoid = d.pop("avoid", UNSET)

        _contact_method = d.pop("contact_method", UNSET)
        contact_method: SeoClientUpdateInputContactMethod | Unset
        if isinstance(_contact_method, Unset):
            contact_method = UNSET
        else:
            contact_method = SeoClientUpdateInputContactMethod(_contact_method)

        _search_console = d.pop("search_console", UNSET)
        search_console: SeoClientUpdateInputSearchConsole | Unset
        if isinstance(_search_console, Unset):
            search_console = UNSET
        else:
            search_console = SeoClientUpdateInputSearchConsole(_search_console)

        onboarding_complete = d.pop("onboarding_complete", UNSET)

        seo_client_update_input = cls(
            name=name,
            website=website,
            email=email,
            telegram_username=telegram_username,
            country=country,
            vat_number=vat_number,
            locale=locale,
            keyword_allowance=keyword_allowance,
            allowance_override=allowance_override,
            keywords=keywords,
            saved_as=saved_as,
            main_language=main_language,
            site_age=site_age,
            earlier_seo=earlier_seo,
            onsite_work=onsite_work,
            competitors=competitors,
            main_goal=main_goal,
            avoid=avoid,
            contact_method=contact_method,
            search_console=search_console,
            onboarding_complete=onboarding_complete,
        )

        seo_client_update_input.additional_properties = d
        return seo_client_update_input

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
