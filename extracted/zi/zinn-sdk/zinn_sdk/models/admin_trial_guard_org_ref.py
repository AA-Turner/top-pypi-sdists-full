from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTrialGuardOrgRef")


@_attrs_define
class AdminTrialGuardOrgRef:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str | Unset):
        status (str | Unset): The account status
        internal (bool | Unset):
        exists (bool | Unset):
    """

    id: UUID
    name: str | Unset = UNSET
    status: str | Unset = UNSET
    internal: bool | Unset = UNSET
    exists: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        status = self.status

        internal = self.internal

        exists = self.exists

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if status is not UNSET:
            field_dict["status"] = status
        if internal is not UNSET:
            field_dict["internal"] = internal
        if exists is not UNSET:
            field_dict["exists"] = exists

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name", UNSET)

        status = d.pop("status", UNSET)

        internal = d.pop("internal", UNSET)

        exists = d.pop("exists", UNSET)

        admin_trial_guard_org_ref = cls(
            id=id,
            name=name,
            status=status,
            internal=internal,
            exists=exists,
        )

        admin_trial_guard_org_ref.additional_properties = d
        return admin_trial_guard_org_ref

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
