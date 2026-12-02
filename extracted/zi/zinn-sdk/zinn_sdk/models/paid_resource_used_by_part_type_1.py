from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.paid_resource_used_by_part_type_1_params import PaidResourceUsedByPartType1Params


T = TypeVar("T", bound="PaidResourceUsedByPartType1")


@_attrs_define
class PaidResourceUsedByPartType1:
    """
    Attributes:
        code (str): A TEMPLATES key
        params (PaidResourceUsedByPartType1Params): The template's placeholders (a server label, a cluster and node
            role, a date).
        text (str):
    """

    code: str
    params: PaidResourceUsedByPartType1Params
    text: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        params = self.params.to_dict()

        text = self.text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "params": params,
                "text": text,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.paid_resource_used_by_part_type_1_params import PaidResourceUsedByPartType1Params  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        params = PaidResourceUsedByPartType1Params.from_dict(d.pop("params"))

        text = d.pop("text")

        paid_resource_used_by_part_type_1 = cls(
            code=code,
            params=params,
            text=text,
        )

        paid_resource_used_by_part_type_1.additional_properties = d
        return paid_resource_used_by_part_type_1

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
