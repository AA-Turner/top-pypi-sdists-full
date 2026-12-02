from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_hosting_slot_replaceable_sites_item_replaceable_reason import (
    PartnerHostingSlotReplaceableSitesItemReplaceableReason,
)

T = TypeVar("T", bound="PartnerHostingSlotReplaceableSitesItem")


@_attrs_define
class PartnerHostingSlotReplaceableSitesItem:
    """
    Attributes:
        site_id (UUID):
        hostname (str):
        replaceable (bool):
        replaceable_reason (PartnerHostingSlotReplaceableSitesItemReplaceableReason):
    """

    site_id: UUID
    hostname: str
    replaceable: bool
    replaceable_reason: PartnerHostingSlotReplaceableSitesItemReplaceableReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        hostname = self.hostname

        replaceable = self.replaceable

        replaceable_reason = self.replaceable_reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "hostname": hostname,
                "replaceable": replaceable,
                "replaceable_reason": replaceable_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        hostname = d.pop("hostname")

        replaceable = d.pop("replaceable")

        replaceable_reason = PartnerHostingSlotReplaceableSitesItemReplaceableReason(d.pop("replaceable_reason"))

        partner_hosting_slot_replaceable_sites_item = cls(
            site_id=site_id,
            hostname=hostname,
            replaceable=replaceable,
            replaceable_reason=replaceable_reason,
        )

        partner_hosting_slot_replaceable_sites_item.additional_properties = d
        return partner_hosting_slot_replaceable_sites_item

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
