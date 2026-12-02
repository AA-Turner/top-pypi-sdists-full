from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAdsClientApprovalLinkBody")


@_attrs_define
class CreateAdsClientApprovalLinkBody:
    """
    Attributes:
        org_id (UUID):
        days (int | Unset):  Default: 14.
        label (str | Unset):
    """

    org_id: UUID
    days: int | Unset = 14
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        days = self.days

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
            }
        )
        if days is not UNSET:
            field_dict["days"] = days
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        days = d.pop("days", UNSET)

        label = d.pop("label", UNSET)

        create_ads_client_approval_link_body = cls(
            org_id=org_id,
            days=days,
            label=label,
        )

        create_ads_client_approval_link_body.additional_properties = d
        return create_ads_client_approval_link_body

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
