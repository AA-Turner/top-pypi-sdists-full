from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DescribeNotificationConfirmationResponse200")


@_attrs_define
class DescribeNotificationConfirmationResponse200:
    """
    Attributes:
        valid (bool | Unset):
        email (str | Unset):
        organisation (str | Unset):
    """

    valid: bool | Unset = UNSET
    email: str | Unset = UNSET
    organisation: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        valid = self.valid

        email = self.email

        organisation = self.organisation

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if valid is not UNSET:
            field_dict["valid"] = valid
        if email is not UNSET:
            field_dict["email"] = email
        if organisation is not UNSET:
            field_dict["organisation"] = organisation

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        valid = d.pop("valid", UNSET)

        email = d.pop("email", UNSET)

        organisation = d.pop("organisation", UNSET)

        describe_notification_confirmation_response_200 = cls(
            valid=valid,
            email=email,
            organisation=organisation,
        )

        describe_notification_confirmation_response_200.additional_properties = d
        return describe_notification_confirmation_response_200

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
