from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.syndication_run_status import SyndicationRunStatus

if TYPE_CHECKING:
    from ..models.syndication_post import SyndicationPost


T = TypeVar("T", bound="SyndicationRun")


@_attrs_define
class SyndicationRun:
    """One article's fan-out.

    Attributes:
        id (UUID):
        placement_id (UUID):
        post_title (str):
        article_url (str): The article's REAL live URL, read back from the destination when it published. ⛔ Never a
            composed URL — the permalink structure belongs to the customer.
        status (SyndicationRunStatus): ⛔ `complete` means every channel SETTLED, not that every channel succeeded.
        posts (list[SyndicationPost]):
        created_at (datetime.datetime):
    """

    id: UUID
    placement_id: UUID
    post_title: str
    article_url: str
    status: SyndicationRunStatus
    posts: list[SyndicationPost]
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        placement_id = str(self.placement_id)

        post_title = self.post_title

        article_url = self.article_url

        status = self.status.value

        posts = []
        for posts_item_data in self.posts:
            posts_item = posts_item_data.to_dict()
            posts.append(posts_item)

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "placement_id": placement_id,
                "post_title": post_title,
                "article_url": article_url,
                "status": status,
                "posts": posts,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.syndication_post import SyndicationPost  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        placement_id = UUID(d.pop("placement_id"))

        post_title = d.pop("post_title")

        article_url = d.pop("article_url")

        status = SyndicationRunStatus(d.pop("status"))

        posts = []
        _posts = d.pop("posts")
        for posts_item_data in _posts:
            posts_item = SyndicationPost.from_dict(posts_item_data)

            posts.append(posts_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        syndication_run = cls(
            id=id,
            placement_id=placement_id,
            post_title=post_title,
            article_url=article_url,
            status=status,
            posts=posts,
            created_at=created_at,
        )

        syndication_run.additional_properties = d
        return syndication_run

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
