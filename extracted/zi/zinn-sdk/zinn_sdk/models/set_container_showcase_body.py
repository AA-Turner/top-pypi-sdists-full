from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetContainerShowcaseBody")


@_attrs_define
class SetContainerShowcaseBody:
    """
    Attributes:
        site (bool):
        social (bool):
        title (str | Unset):
        summary (str | Unset):
        locale (str | Unset): The language of `summary`.
    """

    site: bool
    social: bool
    title: str | Unset = UNSET
    summary: str | Unset = UNSET
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site = self.site

        social = self.social

        title = self.title

        summary = self.summary

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site": site,
                "social": social,
            }
        )
        if title is not UNSET:
            field_dict["title"] = title
        if summary is not UNSET:
            field_dict["summary"] = summary
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site = d.pop("site")

        social = d.pop("social")

        title = d.pop("title", UNSET)

        summary = d.pop("summary", UNSET)

        locale = d.pop("locale", UNSET)

        set_container_showcase_body = cls(
            site=site,
            social=social,
            title=title,
            summary=summary,
            locale=locale,
        )

        set_container_showcase_body.additional_properties = d
        return set_container_showcase_body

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
