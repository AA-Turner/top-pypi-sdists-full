from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_ticket_plugin_contact_linked_user_type_0_orgs_item import (
        AdminTicketPluginContactLinkedUserType0OrgsItem,
    )


T = TypeVar("T", bound="AdminTicketPluginContactLinkedUserType0")


@_attrs_define
class AdminTicketPluginContactLinkedUserType0:
    """
    Attributes:
        id (UUID):
        name (str):
        email (str):
        orgs (list[AdminTicketPluginContactLinkedUserType0OrgsItem]):
    """

    id: UUID
    name: str
    email: str
    orgs: list[AdminTicketPluginContactLinkedUserType0OrgsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        email = self.email

        orgs = []
        for orgs_item_data in self.orgs:
            orgs_item = orgs_item_data.to_dict()
            orgs.append(orgs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "email": email,
                "orgs": orgs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ticket_plugin_contact_linked_user_type_0_orgs_item import (
            AdminTicketPluginContactLinkedUserType0OrgsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        email = d.pop("email")

        orgs = []
        _orgs = d.pop("orgs")
        for orgs_item_data in _orgs:
            orgs_item = AdminTicketPluginContactLinkedUserType0OrgsItem.from_dict(orgs_item_data)

            orgs.append(orgs_item)

        admin_ticket_plugin_contact_linked_user_type_0 = cls(
            id=id,
            name=name,
            email=email,
            orgs=orgs,
        )

        admin_ticket_plugin_contact_linked_user_type_0.additional_properties = d
        return admin_ticket_plugin_contact_linked_user_type_0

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
