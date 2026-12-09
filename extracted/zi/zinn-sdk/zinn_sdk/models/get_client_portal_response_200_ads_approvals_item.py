from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetClientPortalResponse200AdsApprovalsItem")


@_attrs_define
class GetClientPortalResponse200AdsApprovalsItem:
    """
    Attributes:
        org_id (str):
        org_name (str):
        pending_count (int):
    """

    org_id: str
    org_name: str
    pending_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = self.org_id

        org_name = self.org_name

        pending_count = self.pending_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
                "pending_count": pending_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = d.pop("org_id")

        org_name = d.pop("org_name")

        pending_count = d.pop("pending_count")

        get_client_portal_response_200_ads_approvals_item = cls(
            org_id=org_id,
            org_name=org_name,
            pending_count=pending_count,
        )

        get_client_portal_response_200_ads_approvals_item.additional_properties = d
        return get_client_portal_response_200_ads_approvals_item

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
