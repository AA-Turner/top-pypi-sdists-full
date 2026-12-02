from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTrialGuardUpdate")


@_attrs_define
class AdminTrialGuardUpdate:
    """
    Attributes:
        enabled (bool | Unset):
        proof_org_ids (list[UUID] | Unset):
        note (str | Unset):
    """

    enabled: bool | Unset = UNSET
    proof_org_ids: list[UUID] | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        proof_org_ids: list[str] | Unset = UNSET
        if not isinstance(self.proof_org_ids, Unset):
            proof_org_ids = []
            for proof_org_ids_item_data in self.proof_org_ids:
                proof_org_ids_item = str(proof_org_ids_item_data)
                proof_org_ids.append(proof_org_ids_item)

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if proof_org_ids is not UNSET:
            field_dict["proof_org_ids"] = proof_org_ids
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        _proof_org_ids = d.pop("proof_org_ids", UNSET)
        proof_org_ids: list[UUID] | Unset = UNSET
        if _proof_org_ids is not UNSET:
            proof_org_ids = []
            for proof_org_ids_item_data in _proof_org_ids:
                proof_org_ids_item = UUID(proof_org_ids_item_data)

                proof_org_ids.append(proof_org_ids_item)

        note = d.pop("note", UNSET)

        admin_trial_guard_update = cls(
            enabled=enabled,
            proof_org_ids=proof_org_ids,
            note=note,
        )

        admin_trial_guard_update.additional_properties = d
        return admin_trial_guard_update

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
