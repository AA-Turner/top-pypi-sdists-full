from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DeleteEmailMarketingListResponse200")


@_attrs_define
class DeleteEmailMarketingListResponse200:
    """
    Attributes:
        id (UUID):
        members_removed (int):
        campaigns_detached (int):
        contacts_deleted (int):
        contacts_kept_suppressed (int):
    """

    id: UUID
    members_removed: int
    campaigns_detached: int
    contacts_deleted: int
    contacts_kept_suppressed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        members_removed = self.members_removed

        campaigns_detached = self.campaigns_detached

        contacts_deleted = self.contacts_deleted

        contacts_kept_suppressed = self.contacts_kept_suppressed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "members_removed": members_removed,
                "campaigns_detached": campaigns_detached,
                "contacts_deleted": contacts_deleted,
                "contacts_kept_suppressed": contacts_kept_suppressed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        members_removed = d.pop("members_removed")

        campaigns_detached = d.pop("campaigns_detached")

        contacts_deleted = d.pop("contacts_deleted")

        contacts_kept_suppressed = d.pop("contacts_kept_suppressed")

        delete_email_marketing_list_response_200 = cls(
            id=id,
            members_removed=members_removed,
            campaigns_detached=campaigns_detached,
            contacts_deleted=contacts_deleted,
            contacts_kept_suppressed=contacts_kept_suppressed,
        )

        delete_email_marketing_list_response_200.additional_properties = d
        return delete_email_marketing_list_response_200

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
