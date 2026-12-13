from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_bio_snapshot_blocks_item import SocialBioSnapshotBlocksItem


T = TypeVar("T", bound="SocialBioSnapshot")


@_attrs_define
class SocialBioSnapshot:
    """What the edge renders. Only enabled blocks; no org id, no subscriber data.

    Attributes:
        handle (str):
        title (str):
        bio (str):
        locale (str):
        theme (str):
        accent (str):
        blocks (list[SocialBioSnapshotBlocksItem]):
    """

    handle: str
    title: str
    bio: str
    locale: str
    theme: str
    accent: str
    blocks: list[SocialBioSnapshotBlocksItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        handle = self.handle

        title = self.title

        bio = self.bio

        locale = self.locale

        theme = self.theme

        accent = self.accent

        blocks = []
        for blocks_item_data in self.blocks:
            blocks_item = blocks_item_data.to_dict()
            blocks.append(blocks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "handle": handle,
                "title": title,
                "bio": bio,
                "locale": locale,
                "theme": theme,
                "accent": accent,
                "blocks": blocks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_bio_snapshot_blocks_item import SocialBioSnapshotBlocksItem  # noqa: PLC0415

        d = dict(src_dict)
        handle = d.pop("handle")

        title = d.pop("title")

        bio = d.pop("bio")

        locale = d.pop("locale")

        theme = d.pop("theme")

        accent = d.pop("accent")

        blocks = []
        _blocks = d.pop("blocks")
        for blocks_item_data in _blocks:
            blocks_item = SocialBioSnapshotBlocksItem.from_dict(blocks_item_data)

            blocks.append(blocks_item)

        social_bio_snapshot = cls(
            handle=handle,
            title=title,
            bio=bio,
            locale=locale,
            theme=theme,
            accent=accent,
            blocks=blocks,
        )

        social_bio_snapshot.additional_properties = d
        return social_bio_snapshot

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
