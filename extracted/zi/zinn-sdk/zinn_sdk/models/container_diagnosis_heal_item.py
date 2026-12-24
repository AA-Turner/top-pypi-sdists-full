from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_diagnosis_heal_item_action import ContainerDiagnosisHealItemAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerDiagnosisHealItem")


@_attrs_define
class ContainerDiagnosisHealItem:
    """
    Attributes:
        action (ContainerDiagnosisHealItemAction):
        how (str):
        release (int | Unset):
    """

    action: ContainerDiagnosisHealItemAction
    how: str
    release: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        how = self.how

        release = self.release

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "how": how,
            }
        )
        if release is not UNSET:
            field_dict["release"] = release

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = ContainerDiagnosisHealItemAction(d.pop("action"))

        how = d.pop("how")

        release = d.pop("release", UNSET)

        container_diagnosis_heal_item = cls(
            action=action,
            how=how,
            release=release,
        )

        container_diagnosis_heal_item.additional_properties = d
        return container_diagnosis_heal_item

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
