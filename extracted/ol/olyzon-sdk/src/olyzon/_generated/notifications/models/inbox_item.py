from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notification_level import NotificationLevel
from ..models.relationship import Relationship
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.actor import Actor
    from ..models.item_subject import ItemSubject


T = TypeVar("T", bound="InboxItem")


@_attrs_define
class InboxItem:
    """A notification in the signed-in person's inbox, in the session's
    workspace, rendered in their language. Live (`@live`): each new item and
    each change is published to its person only.

        Attributes:
            id (str): An inbox item's ID: `inb_` and a UUIDv7.
            notification (str): A notification's ID: `ntf_` and a UUIDv7.
            type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
                service's registry name, then its ID in that service's catalog.
            level (NotificationLevel): How urgent a type is: `critical` is pushed even to an active person.
            relationship (Relationship): Why a person is in a notification's audience, strongest first: `owner`
                and `requester` are stated by the sender, `member` is everyone else.
            subject (ItemSubject): What an item is about: the link that opens it.
            title (str):
            body (str):
            actor (Actor): Who made the change an item tells of.
            count (int): How many notifications it groups: 1 unless the type groups them.
            created_at (datetime.datetime):
            updated_at (datetime.datetime): Its last change; its creation until then.
            version (int): 1 at its creation, one more at each change: its `ETag`.
            read_at (datetime.datetime | Unset): When they read it: absent while unread.
            seen_at (datetime.datetime | Unset): When they saw it in a list (the badge): absent until then.
            archived_at (datetime.datetime | Unset): When they archived it: absent while in the inbox.
            resolved_at (datetime.datetime | Unset): When its sender withdrew it: absent while it holds.
    """

    id: str
    notification: str
    type_: str
    level: NotificationLevel
    relationship: Relationship
    subject: ItemSubject
    title: str
    body: str
    actor: Actor
    count: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    read_at: datetime.datetime | Unset = UNSET
    seen_at: datetime.datetime | Unset = UNSET
    archived_at: datetime.datetime | Unset = UNSET
    resolved_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.actor import Actor  # noqa: PLC0415
        from ..models.item_subject import ItemSubject  # noqa: PLC0415

        id = self.id

        notification = self.notification

        type_ = self.type_

        level = self.level.value

        relationship = self.relationship.value

        subject = self.subject.to_dict()

        title = self.title

        body = self.body

        actor = self.actor.to_dict()

        count = self.count

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        read_at: str | Unset = UNSET
        if not isinstance(self.read_at, Unset):
            read_at = self.read_at.isoformat()

        seen_at: str | Unset = UNSET
        if not isinstance(self.seen_at, Unset):
            seen_at = self.seen_at.isoformat()

        archived_at: str | Unset = UNSET
        if not isinstance(self.archived_at, Unset):
            archived_at = self.archived_at.isoformat()

        resolved_at: str | Unset = UNSET
        if not isinstance(self.resolved_at, Unset):
            resolved_at = self.resolved_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "notification": notification,
                "type": type_,
                "level": level,
                "relationship": relationship,
                "subject": subject,
                "title": title,
                "body": body,
                "actor": actor,
                "count": count,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
            }
        )
        if read_at is not UNSET:
            field_dict["readAt"] = read_at
        if seen_at is not UNSET:
            field_dict["seenAt"] = seen_at
        if archived_at is not UNSET:
            field_dict["archivedAt"] = archived_at
        if resolved_at is not UNSET:
            field_dict["resolvedAt"] = resolved_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.actor import Actor  # noqa: PLC0415
        from ..models.item_subject import ItemSubject  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        notification = d.pop("notification")

        type_ = d.pop("type")

        level = NotificationLevel(d.pop("level"))

        relationship = Relationship(d.pop("relationship"))

        subject = ItemSubject.from_dict(d.pop("subject"))

        title = d.pop("title")

        body = d.pop("body")

        actor = Actor.from_dict(d.pop("actor"))

        count = d.pop("count")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        _read_at = d.pop("readAt", UNSET)
        read_at: datetime.datetime | Unset
        if isinstance(_read_at, Unset):
            read_at = UNSET
        else:
            read_at = datetime.datetime.fromisoformat(_read_at)

        _seen_at = d.pop("seenAt", UNSET)
        seen_at: datetime.datetime | Unset
        if isinstance(_seen_at, Unset):
            seen_at = UNSET
        else:
            seen_at = datetime.datetime.fromisoformat(_seen_at)

        _archived_at = d.pop("archivedAt", UNSET)
        archived_at: datetime.datetime | Unset
        if isinstance(_archived_at, Unset):
            archived_at = UNSET
        else:
            archived_at = datetime.datetime.fromisoformat(_archived_at)

        _resolved_at = d.pop("resolvedAt", UNSET)
        resolved_at: datetime.datetime | Unset
        if isinstance(_resolved_at, Unset):
            resolved_at = UNSET
        else:
            resolved_at = datetime.datetime.fromisoformat(_resolved_at)

        inbox_item = cls(
            id=id,
            notification=notification,
            type_=type_,
            level=level,
            relationship=relationship,
            subject=subject,
            title=title,
            body=body,
            actor=actor,
            count=count,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
            read_at=read_at,
            seen_at=seen_at,
            archived_at=archived_at,
            resolved_at=resolved_at,
        )

        inbox_item.additional_properties = d
        return inbox_item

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
