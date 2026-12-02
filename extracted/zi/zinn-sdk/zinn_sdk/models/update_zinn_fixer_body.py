from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.update_zinn_fixer_body_stages import UpdateZinnFixerBodyStages


T = TypeVar("T", bound="UpdateZinnFixerBody")


@_attrs_define
class UpdateZinnFixerBody:
    """
    Attributes:
        enabled (bool | Unset):
        stages (UpdateZinnFixerBodyStages | Unset):
    """

    enabled: bool | Unset = UNSET
    stages: UpdateZinnFixerBodyStages | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        stages: dict[str, Any] | Unset = UNSET
        if not isinstance(self.stages, Unset):
            stages = self.stages.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if stages is not UNSET:
            field_dict["stages"] = stages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.update_zinn_fixer_body_stages import UpdateZinnFixerBodyStages  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        _stages = d.pop("stages", UNSET)
        stages: UpdateZinnFixerBodyStages | Unset
        if isinstance(_stages, Unset):
            stages = UNSET
        else:
            stages = UpdateZinnFixerBodyStages.from_dict(_stages)

        update_zinn_fixer_body = cls(
            enabled=enabled,
            stages=stages,
        )

        update_zinn_fixer_body.additional_properties = d
        return update_zinn_fixer_body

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
