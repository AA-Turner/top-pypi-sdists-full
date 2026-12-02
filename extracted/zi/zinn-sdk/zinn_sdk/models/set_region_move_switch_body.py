from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetRegionMoveSwitchBody")


@_attrs_define
class SetRegionMoveSwitchBody:
    """
    Attributes:
        enabled (bool):
        proof_org_ids (list[UUID] | Unset):
    """

    enabled: bool
    proof_org_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        proof_org_ids: list[str] | Unset = UNSET
        if not isinstance(self.proof_org_ids, Unset):
            proof_org_ids = []
            for proof_org_ids_item_data in self.proof_org_ids:
                proof_org_ids_item = str(proof_org_ids_item_data)
                proof_org_ids.append(proof_org_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if proof_org_ids is not UNSET:
            field_dict["proof_org_ids"] = proof_org_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        _proof_org_ids = d.pop("proof_org_ids", UNSET)
        proof_org_ids: list[UUID] | Unset = UNSET
        if _proof_org_ids is not UNSET:
            proof_org_ids = []
            for proof_org_ids_item_data in _proof_org_ids:
                proof_org_ids_item = UUID(proof_org_ids_item_data)

                proof_org_ids.append(proof_org_ids_item)

        set_region_move_switch_body = cls(
            enabled=enabled,
            proof_org_ids=proof_org_ids,
        )

        set_region_move_switch_body.additional_properties = d
        return set_region_move_switch_body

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
