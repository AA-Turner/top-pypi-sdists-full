from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_notification_connections_response_200_topics_item import (
        ListNotificationConnectionsResponse200TopicsItem,
    )
    from ..models.notification_connection import NotificationConnection


T = TypeVar("T", bound="ListNotificationConnectionsResponse200")


@_attrs_define
class ListNotificationConnectionsResponse200:
    """
    Attributes:
        connections (list[NotificationConnection] | Unset):
        can_change_shared (bool | Unset): Whether you may add, change or test destinations of the whole organisation.
            That needs `org.update`; your own destinations never do.
        topics (list[ListNotificationConnectionsResponse200TopicsItem] | Unset): The routing units. TOPICS, not
            notification types - the matrix used to address a type enum that no notification template declares, so no cell
            of it could ever have addressed a message whatever it was set to.
    """

    connections: list[NotificationConnection] | Unset = UNSET
    can_change_shared: bool | Unset = UNSET
    topics: list[ListNotificationConnectionsResponse200TopicsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connections: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.connections, Unset):
            connections = []
            for connections_item_data in self.connections:
                connections_item = connections_item_data.to_dict()
                connections.append(connections_item)

        can_change_shared = self.can_change_shared

        topics: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.topics, Unset):
            topics = []
            for topics_item_data in self.topics:
                topics_item = topics_item_data.to_dict()
                topics.append(topics_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if connections is not UNSET:
            field_dict["connections"] = connections
        if can_change_shared is not UNSET:
            field_dict["can_change_shared"] = can_change_shared
        if topics is not UNSET:
            field_dict["topics"] = topics

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_notification_connections_response_200_topics_item import (
            ListNotificationConnectionsResponse200TopicsItem,  # noqa: PLC0415
        )
        from ..models.notification_connection import NotificationConnection  # noqa: PLC0415

        d = dict(src_dict)
        _connections = d.pop("connections", UNSET)
        connections: list[NotificationConnection] | Unset = UNSET
        if _connections is not UNSET:
            connections = []
            for connections_item_data in _connections:
                connections_item = NotificationConnection.from_dict(connections_item_data)

                connections.append(connections_item)

        can_change_shared = d.pop("can_change_shared", UNSET)

        _topics = d.pop("topics", UNSET)
        topics: list[ListNotificationConnectionsResponse200TopicsItem] | Unset = UNSET
        if _topics is not UNSET:
            topics = []
            for topics_item_data in _topics:
                topics_item = ListNotificationConnectionsResponse200TopicsItem.from_dict(topics_item_data)

                topics.append(topics_item)

        list_notification_connections_response_200 = cls(
            connections=connections,
            can_change_shared=can_change_shared,
            topics=topics,
        )

        list_notification_connections_response_200.additional_properties = d
        return list_notification_connections_response_200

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
