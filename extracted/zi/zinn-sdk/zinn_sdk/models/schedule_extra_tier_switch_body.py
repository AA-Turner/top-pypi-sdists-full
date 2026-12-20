from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ScheduleExtraTierSwitchBody")


@_attrs_define
class ScheduleExtraTierSwitchBody:
    """
    Attributes:
        org_id (UUID | Unset): The organisation, when the caller can act for several.
        site_id (UUID | Unset): The site of a site-scoped ladder (Premium CDN), as the `site_id` query parameter.
        mailbox_id (UUID | Unset): The mailbox of the mailbox-size ladder, as the `mailbox_id` query parameter.
    """

    org_id: UUID | Unset = UNSET
    site_id: UUID | Unset = UNSET
    mailbox_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        mailbox_id: str | Unset = UNSET
        if not isinstance(self.mailbox_id, Unset):
            mailbox_id = str(self.mailbox_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if mailbox_id is not UNSET:
            field_dict["mailbox_id"] = mailbox_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _mailbox_id = d.pop("mailbox_id", UNSET)
        mailbox_id: UUID | Unset
        if isinstance(_mailbox_id, Unset):
            mailbox_id = UNSET
        else:
            mailbox_id = UUID(_mailbox_id)

        schedule_extra_tier_switch_body = cls(
            org_id=org_id,
            site_id=site_id,
            mailbox_id=mailbox_id,
        )

        schedule_extra_tier_switch_body.additional_properties = d
        return schedule_extra_tier_switch_body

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
