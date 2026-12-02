from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_ticket_plugin_contact_linked_user_type_0 import AdminTicketPluginContactLinkedUserType0


T = TypeVar("T", bound="AdminTicketPluginContact")


@_attrs_define
class AdminTicketPluginContact:
    """
    Attributes:
        id (UUID):
        email (str):
        name (str):
        locale (str):
        linked_user (AdminTicketPluginContactLinkedUserType0 | None): A platform user who has VERIFIED this address —
            shown so staff can move the conversation by hand. It grants nothing; the ticket stays in plugin support.
    """

    id: UUID
    email: str
    name: str
    locale: str
    linked_user: AdminTicketPluginContactLinkedUserType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_ticket_plugin_contact_linked_user_type_0 import AdminTicketPluginContactLinkedUserType0  # noqa: PLC0415

        id = str(self.id)

        email = self.email

        name = self.name

        locale = self.locale

        linked_user: dict[str, Any] | None
        if isinstance(self.linked_user, AdminTicketPluginContactLinkedUserType0):
            linked_user = self.linked_user.to_dict()
        else:
            linked_user = self.linked_user

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "name": name,
                "locale": locale,
                "linked_user": linked_user,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ticket_plugin_contact_linked_user_type_0 import AdminTicketPluginContactLinkedUserType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        name = d.pop("name")

        locale = d.pop("locale")

        def _parse_linked_user(data: object) -> AdminTicketPluginContactLinkedUserType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                linked_user_type_0 = AdminTicketPluginContactLinkedUserType0.from_dict(data)

                return linked_user_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminTicketPluginContactLinkedUserType0 | None, data)

        linked_user = _parse_linked_user(d.pop("linked_user"))

        admin_ticket_plugin_contact = cls(
            id=id,
            email=email,
            name=name,
            locale=locale,
            linked_user=linked_user,
        )

        admin_ticket_plugin_contact.additional_properties = d
        return admin_ticket_plugin_contact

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
