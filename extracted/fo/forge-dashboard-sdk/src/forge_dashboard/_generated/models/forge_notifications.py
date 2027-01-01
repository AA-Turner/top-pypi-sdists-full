from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge_notifications_forgejo import ForgeNotificationsForgejo
from typing import cast

if TYPE_CHECKING:
  from ..models.forge_notification import ForgeNotification





T = TypeVar("T", bound="ForgeNotifications")



@_attrs_define
class ForgeNotifications:
    """ 
        Attributes:
            forgejo (ForgeNotificationsForgejo): `on` when the list was read. `off` when the linked account did not
                grant `read:notification`, or no Forgejo is connected.
                `unavailable` when Forgejo refuses to list them.
            notifications (list[ForgeNotification]):
     """

    forgejo: ForgeNotificationsForgejo
    notifications: list[ForgeNotification]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.forge_notification import ForgeNotification # noqa: PLC0415
        forgejo = self.forgejo.value

        notifications = []
        for notifications_item_data in self.notifications:
            notifications_item = notifications_item_data.to_dict()
            notifications.append(notifications_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forgejo": forgejo,
            "notifications": notifications,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.forge_notification import ForgeNotification # noqa: PLC0415
        d = dict(src_dict)
        forgejo = ForgeNotificationsForgejo(d.pop("forgejo"))




        notifications = []
        _notifications = d.pop("notifications")
        for notifications_item_data in (_notifications):
            notifications_item = ForgeNotification.from_dict(notifications_item_data)



            notifications.append(notifications_item)


        forge_notifications = cls(
            forgejo=forgejo,
            notifications=notifications,
        )


        forge_notifications.additional_properties = d
        return forge_notifications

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
