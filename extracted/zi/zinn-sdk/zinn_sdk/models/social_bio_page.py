from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_bio_page_theme import SocialBioPageTheme

if TYPE_CHECKING:
    from ..models.social_bio_block import SocialBioBlock


T = TypeVar("T", bound="SocialBioPage")


@_attrs_define
class SocialBioPage:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        handle (str):
        title (str):
        bio (str):
        locale (str):
        theme (SocialBioPageTheme):
        accent (str): #rrggbb (a short #rgb is accepted and stored as #rrggbb)
        published (bool):
        public_url (str):
        blocks (list[SocialBioBlock]):
    """

    id: UUID
    org_id: UUID
    handle: str
    title: str
    bio: str
    locale: str
    theme: SocialBioPageTheme
    accent: str
    published: bool
    public_url: str
    blocks: list[SocialBioBlock]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        handle = self.handle

        title = self.title

        bio = self.bio

        locale = self.locale

        theme = self.theme.value

        accent = self.accent

        published = self.published

        public_url = self.public_url

        blocks = []
        for blocks_item_data in self.blocks:
            blocks_item = blocks_item_data.to_dict()
            blocks.append(blocks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "handle": handle,
                "title": title,
                "bio": bio,
                "locale": locale,
                "theme": theme,
                "accent": accent,
                "published": published,
                "public_url": public_url,
                "blocks": blocks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_bio_block import SocialBioBlock  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        handle = d.pop("handle")

        title = d.pop("title")

        bio = d.pop("bio")

        locale = d.pop("locale")

        theme = SocialBioPageTheme(d.pop("theme"))

        accent = d.pop("accent")

        published = d.pop("published")

        public_url = d.pop("public_url")

        blocks = []
        _blocks = d.pop("blocks")
        for blocks_item_data in _blocks:
            blocks_item = SocialBioBlock.from_dict(blocks_item_data)

            blocks.append(blocks_item)

        social_bio_page = cls(
            id=id,
            org_id=org_id,
            handle=handle,
            title=title,
            bio=bio,
            locale=locale,
            theme=theme,
            accent=accent,
            published=published,
            public_url=public_url,
            blocks=blocks,
        )

        social_bio_page.additional_properties = d
        return social_bio_page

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
