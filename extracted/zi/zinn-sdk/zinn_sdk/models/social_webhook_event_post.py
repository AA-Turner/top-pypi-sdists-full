from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_webhook_event_name import SocialWebhookEventName
from ..models.social_webhook_event_post_version import SocialWebhookEventPostVersion
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_webhook_event_post_post import SocialWebhookEventPostPost


T = TypeVar("T", bound="SocialWebhookEventPost")


@_attrs_define
class SocialWebhookEventPost:
    """`post.scheduled`, `post.published` or `post.failed`: one channel copy of a post changed state.

    Attributes:
        event (SocialWebhookEventName): A Zinn® Social webhook event.
        version (SocialWebhookEventPostVersion):
        id (UUID): The event id (UUIDv5: the same moment is the same id).
        occurred_at (datetime.datetime):
        org_id (UUID):
        post (SocialWebhookEventPostPost):
        test (bool | Unset): Present and true only on a Test press.
    """

    event: SocialWebhookEventName
    version: SocialWebhookEventPostVersion
    id: UUID
    occurred_at: datetime.datetime
    org_id: UUID
    post: SocialWebhookEventPostPost
    test: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event = self.event.value

        version = self.version.value

        id = str(self.id)

        occurred_at = self.occurred_at.isoformat()

        org_id = str(self.org_id)

        post = self.post.to_dict()

        test = self.test

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "event": event,
                "version": version,
                "id": id,
                "occurred_at": occurred_at,
                "org_id": org_id,
                "post": post,
            }
        )
        if test is not UNSET:
            field_dict["test"] = test

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_webhook_event_post_post import SocialWebhookEventPostPost  # noqa: PLC0415

        d = dict(src_dict)
        event = SocialWebhookEventName(d.pop("event"))

        version = SocialWebhookEventPostVersion(d.pop("version"))

        id = UUID(d.pop("id"))

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        org_id = UUID(d.pop("org_id"))

        post = SocialWebhookEventPostPost.from_dict(d.pop("post"))

        test = d.pop("test", UNSET)

        social_webhook_event_post = cls(
            event=event,
            version=version,
            id=id,
            occurred_at=occurred_at,
            org_id=org_id,
            post=post,
            test=test,
        )

        social_webhook_event_post.additional_properties = d
        return social_webhook_event_post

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
