from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_bio_snapshot_blocks_item_data import SocialBioSnapshotBlocksItemData
    from ..models.social_bio_snapshot_blocks_item_posts_item import SocialBioSnapshotBlocksItemPostsItem


T = TypeVar("T", bound="SocialBioSnapshotBlocksItem")


@_attrs_define
class SocialBioSnapshotBlocksItem:
    """
    Attributes:
        id (UUID):
        kind (str):
        label (str):
        url (str):
        data (SocialBioSnapshotBlocksItemData):
        posts (list[SocialBioSnapshotBlocksItemPostsItem] | Unset): latest_posts only.
    """

    id: UUID
    kind: str
    label: str
    url: str
    data: SocialBioSnapshotBlocksItemData
    posts: list[SocialBioSnapshotBlocksItemPostsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind

        label = self.label

        url = self.url

        data = self.data.to_dict()

        posts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.posts, Unset):
            posts = []
            for posts_item_data in self.posts:
                posts_item = posts_item_data.to_dict()
                posts.append(posts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "label": label,
                "url": url,
                "data": data,
            }
        )
        if posts is not UNSET:
            field_dict["posts"] = posts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_bio_snapshot_blocks_item_data import SocialBioSnapshotBlocksItemData  # noqa: PLC0415
        from ..models.social_bio_snapshot_blocks_item_posts_item import SocialBioSnapshotBlocksItemPostsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = d.pop("kind")

        label = d.pop("label")

        url = d.pop("url")

        data = SocialBioSnapshotBlocksItemData.from_dict(d.pop("data"))

        _posts = d.pop("posts", UNSET)
        posts: list[SocialBioSnapshotBlocksItemPostsItem] | Unset = UNSET
        if _posts is not UNSET:
            posts = []
            for posts_item_data in _posts:
                posts_item = SocialBioSnapshotBlocksItemPostsItem.from_dict(posts_item_data)

                posts.append(posts_item)

        social_bio_snapshot_blocks_item = cls(
            id=id,
            kind=kind,
            label=label,
            url=url,
            data=data,
            posts=posts,
        )

        social_bio_snapshot_blocks_item.additional_properties = d
        return social_bio_snapshot_blocks_item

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
