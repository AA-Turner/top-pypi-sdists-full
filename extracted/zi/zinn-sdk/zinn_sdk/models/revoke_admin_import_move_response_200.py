from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RevokeAdminImportMoveResponse200")


@_attrs_define
class RevokeAdminImportMoveResponse200:
    """
    Attributes:
        move_ref (str):
        revoked (int):
    """

    move_ref: str
    revoked: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        move_ref = self.move_ref

        revoked = self.revoked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "move_ref": move_ref,
                "revoked": revoked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        move_ref = d.pop("move_ref")

        revoked = d.pop("revoked")

        revoke_admin_import_move_response_200 = cls(
            move_ref=move_ref,
            revoked=revoked,
        )

        revoke_admin_import_move_response_200.additional_properties = d
        return revoke_admin_import_move_response_200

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
