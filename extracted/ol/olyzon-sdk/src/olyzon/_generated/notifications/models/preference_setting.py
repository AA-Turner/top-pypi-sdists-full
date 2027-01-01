from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.preference_scope import PreferenceScope
from ..models.relationship import Relationship
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.escalate_mode import EscalateMode
    from ..models.inbox_mode import InboxMode
    from ..models.none_mode import NoneMode
    from ..models.push_if_inactive_mode import PushIfInactiveMode
    from ..models.push_if_unread_mode import PushIfUnreadMode


T = TypeVar("T", bound="PreferenceSetting")


@_attrs_define
class PreferenceSetting:
    """One of the signed-in person's settings in the session's workspace. Live
    (`@live`): each change is published to the person.

        Attributes:
            id (str): `<scope>:<target>:<relationship>`.
            scope (PreferenceScope): What a person's setting covers.
            target (str): The type (`campaigns.delivery.degraded`), the category (`campaigns.delivery`), or `*`.
            relationship (Relationship): Why a person is in a notification's audience, strongest first: `owner`
                and `requester` are stated by the sender, `member` is everyone else.
            mode (EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode): What a person picks for a
                type and relationship.
            updated_at (datetime.datetime):
            version (int):
    """

    id: str
    scope: PreferenceScope
    target: str
    relationship: Relationship
    mode: EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode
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

        scope = self.scope.value

        target = self.target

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

        updated_at = self.updated_at.isoformat()

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "scope": scope,
                "target": target,
                "relationship": relationship,
                "mode": mode,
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

        scope = PreferenceScope(d.pop("scope"))

        target = d.pop("target")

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

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        preference_setting = cls(
            id=id,
            scope=scope,
            target=target,
            relationship=relationship,
            mode=mode,
            updated_at=updated_at,
            version=version,
        )

        preference_setting.additional_properties = d
        return preference_setting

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
