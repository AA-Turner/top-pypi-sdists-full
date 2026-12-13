from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_bio_page_write_theme import SocialBioPageWriteTheme
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialBioPageWrite")


@_attrs_define
class SocialBioPageWrite:
    """
    Attributes:
        handle (str):
        org_id (UUID | Unset):
        title (str | Unset):
        bio (str | Unset):
        locale (str | Unset):
        theme (SocialBioPageWriteTheme | Unset):
        accent (str | Unset):
        published (bool | Unset):
    """

    handle: str
    org_id: UUID | Unset = UNSET
    title: str | Unset = UNSET
    bio: str | Unset = UNSET
    locale: str | Unset = UNSET
    theme: SocialBioPageWriteTheme | Unset = UNSET
    accent: str | Unset = UNSET
    published: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        handle = self.handle

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        title = self.title

        bio = self.bio

        locale = self.locale

        theme: str | Unset = UNSET
        if not isinstance(self.theme, Unset):
            theme = self.theme.value

        accent = self.accent

        published = self.published

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "handle": handle,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if title is not UNSET:
            field_dict["title"] = title
        if bio is not UNSET:
            field_dict["bio"] = bio
        if locale is not UNSET:
            field_dict["locale"] = locale
        if theme is not UNSET:
            field_dict["theme"] = theme
        if accent is not UNSET:
            field_dict["accent"] = accent
        if published is not UNSET:
            field_dict["published"] = published

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        handle = d.pop("handle")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        title = d.pop("title", UNSET)

        bio = d.pop("bio", UNSET)

        locale = d.pop("locale", UNSET)

        _theme = d.pop("theme", UNSET)
        theme: SocialBioPageWriteTheme | Unset
        if isinstance(_theme, Unset):
            theme = UNSET
        else:
            theme = SocialBioPageWriteTheme(_theme)

        accent = d.pop("accent", UNSET)

        published = d.pop("published", UNSET)

        social_bio_page_write = cls(
            handle=handle,
            org_id=org_id,
            title=title,
            bio=bio,
            locale=locale,
            theme=theme,
            accent=accent,
            published=published,
        )

        social_bio_page_write.additional_properties = d
        return social_bio_page_write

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
