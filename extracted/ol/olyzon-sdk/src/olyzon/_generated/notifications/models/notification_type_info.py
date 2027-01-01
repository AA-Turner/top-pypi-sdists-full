from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mode_name import ModeName
from ..models.notification_level import NotificationLevel
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.relationship_modes import RelationshipModes
    from ..models.text import Text


T = TypeVar("T", bound="NotificationTypeInfo")


@_attrs_define
class NotificationTypeInfo:
    """A sender's type, as the preferences screen shows it.

    Attributes:
        type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
            service's registry name, then its ID in that service's catalog.
        service (str):
        category (str): Groups types on the screen: `delivery`.
        level (NotificationLevel): How urgent a type is: `critical` is pushed even to an active person.
        title (Text): A text in each language: `en` always.
        description (Text): A text in each language: `en` always.
        defaults (RelationshipModes): The default mode of each relationship a type uses: `member`'s always.
        allowed (list[ModeName]): The modes people may pick: a critical type never allows `none`.
    """

    type_: str
    service: str
    category: str
    level: NotificationLevel
    title: Text
    description: Text
    defaults: RelationshipModes
    allowed: list[ModeName]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.relationship_modes import RelationshipModes  # noqa: PLC0415
        from ..models.text import Text  # noqa: PLC0415

        type_ = self.type_

        service = self.service

        category = self.category

        level = self.level.value

        title = self.title.to_dict()

        description = self.description.to_dict()

        defaults = self.defaults.to_dict()

        allowed = []
        for allowed_item_data in self.allowed:
            allowed_item = allowed_item_data.value
            allowed.append(allowed_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "service": service,
                "category": category,
                "level": level,
                "title": title,
                "description": description,
                "defaults": defaults,
                "allowed": allowed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.relationship_modes import RelationshipModes  # noqa: PLC0415
        from ..models.text import Text  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type")

        service = d.pop("service")

        category = d.pop("category")

        level = NotificationLevel(d.pop("level"))

        title = Text.from_dict(d.pop("title"))

        description = Text.from_dict(d.pop("description"))

        defaults = RelationshipModes.from_dict(d.pop("defaults"))

        allowed = []
        _allowed = d.pop("allowed")
        for allowed_item_data in _allowed:
            allowed_item = ModeName(allowed_item_data)

            allowed.append(allowed_item)

        notification_type_info = cls(
            type_=type_,
            service=service,
            category=category,
            level=level,
            title=title,
            description=description,
            defaults=defaults,
            allowed=allowed,
        )

        notification_type_info.additional_properties = d
        return notification_type_info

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
