from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_language import ResellerLanguage


T = TypeVar("T", bound="ResellerLanguagePolicy")


@_attrs_define
class ResellerLanguagePolicy:
    """
    Attributes:
        languages (list[ResellerLanguage]):
        offers_all (bool): You have made no choice, so your clients get every language.
        offered_count (int):
        total_count (int):
        default_locale (str): What a new client account starts in. Empty means the platform default.
        switcher (bool | Unset): Whether the language control renders in your clients' panel at all. `false` shows every
            client the panel in `default_locale`; it never removes their right to change their own account language.
    """

    languages: list[ResellerLanguage]
    offers_all: bool
    offered_count: int
    total_count: int
    default_locale: str
    switcher: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        languages = []
        for languages_item_data in self.languages:
            languages_item = languages_item_data.to_dict()
            languages.append(languages_item)

        offers_all = self.offers_all

        offered_count = self.offered_count

        total_count = self.total_count

        default_locale = self.default_locale

        switcher = self.switcher

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "languages": languages,
                "offers_all": offers_all,
                "offered_count": offered_count,
                "total_count": total_count,
                "default_locale": default_locale,
            }
        )
        if switcher is not UNSET:
            field_dict["switcher"] = switcher

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_language import ResellerLanguage  # noqa: PLC0415

        d = dict(src_dict)
        languages = []
        _languages = d.pop("languages")
        for languages_item_data in _languages:
            languages_item = ResellerLanguage.from_dict(languages_item_data)

            languages.append(languages_item)

        offers_all = d.pop("offers_all")

        offered_count = d.pop("offered_count")

        total_count = d.pop("total_count")

        default_locale = d.pop("default_locale")

        switcher = d.pop("switcher", UNSET)

        reseller_language_policy = cls(
            languages=languages,
            offers_all=offers_all,
            offered_count=offered_count,
            total_count=total_count,
            default_locale=default_locale,
            switcher=switcher,
        )

        reseller_language_policy.additional_properties = d
        return reseller_language_policy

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
