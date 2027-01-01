from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.relationship import Relationship
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.escalate_mode import EscalateMode
    from ..models.inbox_mode import InboxMode
    from ..models.none_mode import NoneMode
    from ..models.push_if_inactive_mode import PushIfInactiveMode
    from ..models.push_if_unread_mode import PushIfUnreadMode


T = TypeVar("T", bound="WorkspaceDefault")


@_attrs_define
class WorkspaceDefault:
    """A workspace's default mode for a type and relationship, and whether it
    is locked. Live (`@live`): each change is published to every member,
    whose effective preferences it changes.

        Attributes:
            id (str): `<type>:<relationship>`.
            type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
                service's registry name, then its ID in that service's catalog.
            relationship (Relationship): Why a person is in a notification's audience, strongest first: `owner`
                and `requester` are stated by the sender, `member` is everyone else.
            mode (EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode): What a person picks for a
                type and relationship.
            locked (bool): People's own settings do not apply while it is locked.
            updated_by (str): The admin who set it last.
            updated_at (datetime.datetime):
            version (int):
    """

    id: str
    type_: str
    relationship: Relationship
    mode: EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode
    locked: bool
    updated_by: str
    updated_at: datetime.datetime
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.escalate_mode import EscalateMode  # noqa: PLC0415
        from ..models.inbox_mode import InboxMode  # noqa: PLC0415
        from ..models.none_mode import NoneMode  # noqa: PLC0415
        from ..models.push_if_inactive_mode import PushIfInactiveMode  # noqa: PLC0415
        from ..models.push_if_unread_mode import PushIfUnreadMode  # noqa: PLC0415

        id = self.id

        type_ = self.type_

        relationship = self.relationship.value

        mode: dict[str, Any]
        if isinstance(self.mode, NoneMode):
            mode = self.mode.to_dict()
        elif isinstance(self.mode, InboxMode):
            mode = self.mode.to_dict()
        elif isinstance(self.mode, PushIfInactiveMode):
            mode = self.mode.to_dict()
        elif isinstance(self.mode, PushIfUnreadMode):
            mode = self.mode.to_dict()
        else:
            mode = self.mode.to_dict()

        locked = self.locked

        updated_by = self.updated_by

        updated_at = self.updated_at.isoformat()

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "type": type_,
                "relationship": relationship,
                "mode": mode,
                "locked": locked,
                "updatedBy": updated_by,
                "updatedAt": updated_at,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.escalate_mode import EscalateMode  # noqa: PLC0415
        from ..models.inbox_mode import InboxMode  # noqa: PLC0415
        from ..models.none_mode import NoneMode  # noqa: PLC0415
        from ..models.push_if_inactive_mode import PushIfInactiveMode  # noqa: PLC0415
        from ..models.push_if_unread_mode import PushIfUnreadMode  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        type_ = d.pop("type")

        relationship = Relationship(d.pop("relationship"))

        def _parse_mode(
            data: object,
        ) -> EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_notification_mode_type_0 = NoneMode.from_dict(data)

                return componentsschemas_notification_mode_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_notification_mode_type_1 = InboxMode.from_dict(data)

                return componentsschemas_notification_mode_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_notification_mode_type_2 = PushIfInactiveMode.from_dict(data)

                return componentsschemas_notification_mode_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_notification_mode_type_3 = PushIfUnreadMode.from_dict(data)

                return componentsschemas_notification_mode_type_3
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            componentsschemas_notification_mode_type_4 = EscalateMode.from_dict(data)

            return componentsschemas_notification_mode_type_4

        mode = _parse_mode(d.pop("mode"))

        locked = d.pop("locked")

        updated_by = d.pop("updatedBy")

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        workspace_default = cls(
            id=id,
            type_=type_,
            relationship=relationship,
            mode=mode,
            locked=locked,
            updated_by=updated_by,
            updated_at=updated_at,
            version=version,
        )

        workspace_default.additional_properties = d
        return workspace_default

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
