from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.escalate_mode import EscalateMode
    from ..models.inbox_mode import InboxMode
    from ..models.none_mode import NoneMode
    from ..models.push_if_inactive_mode import PushIfInactiveMode
    from ..models.push_if_unread_mode import PushIfUnreadMode


T = TypeVar("T", bound="RelationshipModes")


@_attrs_define
class RelationshipModes:
    """The default mode of each relationship a type uses: `member`'s always.

    Attributes:
        member (EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode): What a person picks for a
            type and relationship.
        owner (EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset): What a person picks
            for a type and relationship.
        requester (EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset): What a person
            picks for a type and relationship.
        watcher (EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset): What a person
            picks for a type and relationship.
    """

    member: EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode
    owner: EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset = (
        UNSET
    )
    requester: (
        EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset
    ) = UNSET
    watcher: EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset = (
        UNSET
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.escalate_mode import EscalateMode  # noqa: PLC0415
        from ..models.inbox_mode import InboxMode  # noqa: PLC0415
        from ..models.none_mode import NoneMode  # noqa: PLC0415
        from ..models.push_if_inactive_mode import PushIfInactiveMode  # noqa: PLC0415
        from ..models.push_if_unread_mode import PushIfUnreadMode  # noqa: PLC0415

        member: dict[str, Any]
        if isinstance(self.member, NoneMode):
            member = self.member.to_dict()
        elif isinstance(self.member, InboxMode):
            member = self.member.to_dict()
        elif isinstance(self.member, PushIfInactiveMode):
            member = self.member.to_dict()
        elif isinstance(self.member, PushIfUnreadMode):
            member = self.member.to_dict()
        else:
            member = self.member.to_dict()

        owner: dict[str, Any] | Unset
        if isinstance(self.owner, Unset):
            owner = UNSET
        elif isinstance(self.owner, NoneMode):
            owner = self.owner.to_dict()
        elif isinstance(self.owner, InboxMode):
            owner = self.owner.to_dict()
        elif isinstance(self.owner, PushIfInactiveMode):
            owner = self.owner.to_dict()
        elif isinstance(self.owner, PushIfUnreadMode):
            owner = self.owner.to_dict()
        else:
            owner = self.owner.to_dict()

        requester: dict[str, Any] | Unset
        if isinstance(self.requester, Unset):
            requester = UNSET
        elif isinstance(self.requester, NoneMode):
            requester = self.requester.to_dict()
        elif isinstance(self.requester, InboxMode):
            requester = self.requester.to_dict()
        elif isinstance(self.requester, PushIfInactiveMode):
            requester = self.requester.to_dict()
        elif isinstance(self.requester, PushIfUnreadMode):
            requester = self.requester.to_dict()
        else:
            requester = self.requester.to_dict()

        watcher: dict[str, Any] | Unset
        if isinstance(self.watcher, Unset):
            watcher = UNSET
        elif isinstance(self.watcher, NoneMode):
            watcher = self.watcher.to_dict()
        elif isinstance(self.watcher, InboxMode):
            watcher = self.watcher.to_dict()
        elif isinstance(self.watcher, PushIfInactiveMode):
            watcher = self.watcher.to_dict()
        elif isinstance(self.watcher, PushIfUnreadMode):
            watcher = self.watcher.to_dict()
        else:
            watcher = self.watcher.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "member": member,
            }
        )
        if owner is not UNSET:
            field_dict["owner"] = owner
        if requester is not UNSET:
            field_dict["requester"] = requester
        if watcher is not UNSET:
            field_dict["watcher"] = watcher

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.escalate_mode import EscalateMode  # noqa: PLC0415
        from ..models.inbox_mode import InboxMode  # noqa: PLC0415
        from ..models.none_mode import NoneMode  # noqa: PLC0415
        from ..models.push_if_inactive_mode import PushIfInactiveMode  # noqa: PLC0415
        from ..models.push_if_unread_mode import PushIfUnreadMode  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_member(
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

        member = _parse_member(d.pop("member"))

        def _parse_owner(
            data: object,
        ) -> EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset:
            if isinstance(data, Unset):
                return data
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

        owner = _parse_owner(d.pop("owner", UNSET))

        def _parse_requester(
            data: object,
        ) -> EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset:
            if isinstance(data, Unset):
                return data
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

        requester = _parse_requester(d.pop("requester", UNSET))

        def _parse_watcher(
            data: object,
        ) -> EscalateMode | InboxMode | NoneMode | PushIfInactiveMode | PushIfUnreadMode | Unset:
            if isinstance(data, Unset):
                return data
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

        watcher = _parse_watcher(d.pop("watcher", UNSET))

        relationship_modes = cls(
            member=member,
            owner=owner,
            requester=requester,
            watcher=watcher,
        )

        relationship_modes.additional_properties = d
        return relationship_modes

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
