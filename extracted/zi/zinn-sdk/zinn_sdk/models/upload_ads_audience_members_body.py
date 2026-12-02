from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.upload_ads_audience_members_body_mode import UploadAdsAudienceMembersBodyMode

if TYPE_CHECKING:
    from ..models.upload_ads_audience_members_body_members_item import UploadAdsAudienceMembersBodyMembersItem


T = TypeVar("T", bound="UploadAdsAudienceMembersBody")


@_attrs_define
class UploadAdsAudienceMembersBody:
    """
    Attributes:
        mode (UploadAdsAudienceMembersBodyMode):
        members (list[UploadAdsAudienceMembersBodyMembersItem]):
    """

    mode: UploadAdsAudienceMembersBodyMode
    members: list[UploadAdsAudienceMembersBodyMembersItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        members = []
        for members_item_data in self.members:
            members_item = members_item_data.to_dict()
            members.append(members_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "members": members,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.upload_ads_audience_members_body_members_item import UploadAdsAudienceMembersBodyMembersItem  # noqa: PLC0415

        d = dict(src_dict)
        mode = UploadAdsAudienceMembersBodyMode(d.pop("mode"))

        members = []
        _members = d.pop("members")
        for members_item_data in _members:
            members_item = UploadAdsAudienceMembersBodyMembersItem.from_dict(members_item_data)

            members.append(members_item)

        upload_ads_audience_members_body = cls(
            mode=mode,
            members=members,
        )

        upload_ads_audience_members_body.additional_properties = d
        return upload_ads_audience_members_body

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
