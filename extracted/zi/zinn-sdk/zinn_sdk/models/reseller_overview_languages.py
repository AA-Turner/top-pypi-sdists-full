from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerOverviewLanguages")


@_attrs_define
class ResellerOverviewLanguages:
    """
    Attributes:
        offered_count (int):
        total_count (int):
        offers_all (bool):
        default_locale (str):
        manage_route (str):
    """

    offered_count: int
    total_count: int
    offers_all: bool
    default_locale: str
    manage_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offered_count = self.offered_count

        total_count = self.total_count

        offers_all = self.offers_all

        default_locale = self.default_locale

        manage_route = self.manage_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offered_count": offered_count,
                "total_count": total_count,
                "offers_all": offers_all,
                "default_locale": default_locale,
                "manage_route": manage_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        offered_count = d.pop("offered_count")

        total_count = d.pop("total_count")

        offers_all = d.pop("offers_all")

        default_locale = d.pop("default_locale")

        manage_route = d.pop("manage_route")

        reseller_overview_languages = cls(
            offered_count=offered_count,
            total_count=total_count,
            offers_all=offers_all,
            default_locale=default_locale,
            manage_route=manage_route,
        )

        reseller_overview_languages.additional_properties = d
        return reseller_overview_languages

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
