from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_view_ai_move_credentials_response_200_access import AdminViewAiMoveCredentialsResponse200Access
    from ..models.admin_view_ai_move_credentials_response_200_public import AdminViewAiMoveCredentialsResponse200Public


T = TypeVar("T", bound="AdminViewAiMoveCredentialsResponse200")


@_attrs_define
class AdminViewAiMoveCredentialsResponse200:
    """
    Attributes:
        held (bool):
        access (AdminViewAiMoveCredentialsResponse200Access):
        public (AdminViewAiMoveCredentialsResponse200Public | Unset):
    """

    held: bool
    access: AdminViewAiMoveCredentialsResponse200Access
    public: AdminViewAiMoveCredentialsResponse200Public | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        held = self.held

        access = self.access.to_dict()

        public: dict[str, Any] | Unset = UNSET
        if not isinstance(self.public, Unset):
            public = self.public.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "held": held,
                "access": access,
            }
        )
        if public is not UNSET:
            field_dict["public"] = public

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_view_ai_move_credentials_response_200_access import (
            AdminViewAiMoveCredentialsResponse200Access,  # noqa: PLC0415
        )
        from ..models.admin_view_ai_move_credentials_response_200_public import (
            AdminViewAiMoveCredentialsResponse200Public,  # noqa: PLC0415
        )

        d = dict(src_dict)
        held = d.pop("held")

        access = AdminViewAiMoveCredentialsResponse200Access.from_dict(d.pop("access"))

        _public = d.pop("public", UNSET)
        public: AdminViewAiMoveCredentialsResponse200Public | Unset
        if isinstance(_public, Unset):
            public = UNSET
        else:
            public = AdminViewAiMoveCredentialsResponse200Public.from_dict(_public)

        admin_view_ai_move_credentials_response_200 = cls(
            held=held,
            access=access,
            public=public,
        )

        admin_view_ai_move_credentials_response_200.additional_properties = d
        return admin_view_ai_move_credentials_response_200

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
