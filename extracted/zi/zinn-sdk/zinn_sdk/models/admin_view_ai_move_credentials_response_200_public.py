from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_view_ai_move_credentials_response_200_public_additional_property import (
        AdminViewAiMoveCredentialsResponse200PublicAdditionalProperty,
    )


T = TypeVar("T", bound="AdminViewAiMoveCredentialsResponse200Public")


@_attrs_define
class AdminViewAiMoveCredentialsResponse200Public:
    additional_properties: dict[str, AdminViewAiMoveCredentialsResponse200PublicAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_view_ai_move_credentials_response_200_public_additional_property import (
            AdminViewAiMoveCredentialsResponse200PublicAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        admin_view_ai_move_credentials_response_200_public = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = AdminViewAiMoveCredentialsResponse200PublicAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        admin_view_ai_move_credentials_response_200_public.additional_properties = additional_properties
        return admin_view_ai_move_credentials_response_200_public

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> AdminViewAiMoveCredentialsResponse200PublicAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: AdminViewAiMoveCredentialsResponse200PublicAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
