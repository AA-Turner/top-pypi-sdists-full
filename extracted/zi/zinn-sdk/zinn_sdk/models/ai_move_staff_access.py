from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_move_staff_access_additional_property import AiMoveStaffAccessAdditionalProperty


T = TypeVar("T", bound="AiMoveStaffAccess")


@_attrs_define
class AiMoveStaffAccess:
    """Hosts and ports only — never a secret."""

    additional_properties: dict[str, AiMoveStaffAccessAdditionalProperty] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_move_staff_access_additional_property import AiMoveStaffAccessAdditionalProperty  # noqa: PLC0415

        d = dict(src_dict)
        ai_move_staff_access = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = AiMoveStaffAccessAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        ai_move_staff_access.additional_properties = additional_properties
        return ai_move_staff_access

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> AiMoveStaffAccessAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: AiMoveStaffAccessAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
