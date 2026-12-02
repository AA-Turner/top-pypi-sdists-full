from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CiHostInventoryAcceptedData")


@_attrs_define
class CiHostInventoryAcceptedData:
    """
    Attributes:
        accepted (bool):
        recorded (int): Components stored this run.
        changed (int): Components whose installed version actually moved (the "when last updated" half).
    """

    accepted: bool
    recorded: int
    changed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        recorded = self.recorded

        changed = self.changed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
                "recorded": recorded,
                "changed": changed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted")

        recorded = d.pop("recorded")

        changed = d.pop("changed")

        ci_host_inventory_accepted_data = cls(
            accepted=accepted,
            recorded=recorded,
            changed=changed,
        )

        ci_host_inventory_accepted_data.additional_properties = d
        return ci_host_inventory_accepted_data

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
