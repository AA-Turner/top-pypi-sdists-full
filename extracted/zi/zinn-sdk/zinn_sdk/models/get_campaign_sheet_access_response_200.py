from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetCampaignSheetAccessResponse200")


@_attrs_define
class GetCampaignSheetAccessResponse200:
    """
    Attributes:
        share_with (str):
        your_email (str):
        email_verified (bool):
    """

    share_with: str
    your_email: str
    email_verified: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        share_with = self.share_with

        your_email = self.your_email

        email_verified = self.email_verified

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "share_with": share_with,
                "your_email": your_email,
                "email_verified": email_verified,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        share_with = d.pop("share_with")

        your_email = d.pop("your_email")

        email_verified = d.pop("email_verified")

        get_campaign_sheet_access_response_200 = cls(
            share_with=share_with,
            your_email=your_email,
            email_verified=email_verified,
        )

        get_campaign_sheet_access_response_200.additional_properties = d
        return get_campaign_sheet_access_response_200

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
