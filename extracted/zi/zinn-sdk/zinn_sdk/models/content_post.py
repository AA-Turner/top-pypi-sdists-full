from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.content_post_status import ContentPostStatus

T = TypeVar("T", bound="ContentPost")


@_attrs_define
class ContentPost:
    """A customer-owned content item — V1's `Post`. It publishes nowhere until it is given a placement.

    Attributes:
        id (UUID):
        title (str):
        body_html (str): The post body as HTML, exactly as the customer wrote it. The `<a>` tags in it are the anchors;
            the platform never rewrites them, on the way in or the way out.
        notes (str): The customer's own notes — V1's `Post.notes`. Never published.
        status (ContentPostStatus):
        placement_count (int): Sites this post is scheduled or live on.
        published_count (int):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    title: str
    body_html: str
    notes: str
    status: ContentPostStatus
    placement_count: int
    published_count: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        body_html = self.body_html

        notes = self.notes

        status = self.status.value

        placement_count = self.placement_count

        published_count = self.published_count

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "body_html": body_html,
                "notes": notes,
                "status": status,
                "placement_count": placement_count,
                "published_count": published_count,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        body_html = d.pop("body_html")

        notes = d.pop("notes")

        status = ContentPostStatus(d.pop("status"))

        placement_count = d.pop("placement_count")

        published_count = d.pop("published_count")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        content_post = cls(
            id=id,
            title=title,
            body_html=body_html,
            notes=notes,
            status=status,
            placement_count=placement_count,
            published_count=published_count,
            created_at=created_at,
            updated_at=updated_at,
        )

        content_post.additional_properties = d
        return content_post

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
