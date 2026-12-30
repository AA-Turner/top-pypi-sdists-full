from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.launch_confirm_owned_by import LaunchConfirmOwnedBy
from ..types import UNSET, Unset

T = TypeVar("T", bound="LaunchConfirm")


@_attrs_define
class LaunchConfirm:
    """
    Attributes:
        agreed (bool):
        agreement_version (str):
        owned_by (LaunchConfirmOwnedBy):
        client_agreed (bool | Unset):
    """

    agreed: bool
    agreement_version: str
    owned_by: LaunchConfirmOwnedBy
    client_agreed: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        agreed = self.agreed

        agreement_version = self.agreement_version

        owned_by = self.owned_by.value

        client_agreed = self.client_agreed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "agreed": agreed,
                "agreement_version": agreement_version,
                "owned_by": owned_by,
            }
        )
        if client_agreed is not UNSET:
            field_dict["client_agreed"] = client_agreed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        agreed = d.pop("agreed")

        agreement_version = d.pop("agreement_version")

        owned_by = LaunchConfirmOwnedBy(d.pop("owned_by"))

        client_agreed = d.pop("client_agreed", UNSET)

        launch_confirm = cls(
            agreed=agreed,
            agreement_version=agreement_version,
            owned_by=owned_by,
            client_agreed=client_agreed,
        )

        launch_confirm.additional_properties = d
        return launch_confirm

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
