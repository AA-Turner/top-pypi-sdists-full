from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UploadAdsAudienceMembersBodyMembersItem")


@_attrs_define
class UploadAdsAudienceMembersBodyMembersItem:
    """
    Attributes:
        email (str | Unset):
        phone (str | Unset):
        email_sha256 (str | Unset):
        phone_sha256 (str | Unset):
        first_name (str | Unset):
        last_name (str | Unset):
        country (str | Unset):
        postcode (str | Unset):
    """

    email: str | Unset = UNSET
    phone: str | Unset = UNSET
    email_sha256: str | Unset = UNSET
    phone_sha256: str | Unset = UNSET
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    country: str | Unset = UNSET
    postcode: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        phone = self.phone

        email_sha256 = self.email_sha256

        phone_sha256 = self.phone_sha256

        first_name = self.first_name

        last_name = self.last_name

        country = self.country

        postcode = self.postcode

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if email is not UNSET:
            field_dict["email"] = email
        if phone is not UNSET:
            field_dict["phone"] = phone
        if email_sha256 is not UNSET:
            field_dict["email_sha256"] = email_sha256
        if phone_sha256 is not UNSET:
            field_dict["phone_sha256"] = phone_sha256
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if country is not UNSET:
            field_dict["country"] = country
        if postcode is not UNSET:
            field_dict["postcode"] = postcode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email", UNSET)

        phone = d.pop("phone", UNSET)

        email_sha256 = d.pop("email_sha256", UNSET)

        phone_sha256 = d.pop("phone_sha256", UNSET)

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        country = d.pop("country", UNSET)

        postcode = d.pop("postcode", UNSET)

        upload_ads_audience_members_body_members_item = cls(
            email=email,
            phone=phone,
            email_sha256=email_sha256,
            phone_sha256=phone_sha256,
            first_name=first_name,
            last_name=last_name,
            country=country,
            postcode=postcode,
        )

        upload_ads_audience_members_body_members_item.additional_properties = d
        return upload_ads_audience_members_body_members_item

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
