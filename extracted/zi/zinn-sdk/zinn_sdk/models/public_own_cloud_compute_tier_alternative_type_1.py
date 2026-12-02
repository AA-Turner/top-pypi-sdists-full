from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PublicOwnCloudComputeTierAlternativeType1")


@_attrs_define
class PublicOwnCloudComputeTierAlternativeType1:
    """
    Attributes:
        plan_code (str):
        name (str):
    """

    plan_code: str
    name: str

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        name = d.pop("name")

        public_own_cloud_compute_tier_alternative_type_1 = cls(
            plan_code=plan_code,
            name=name,
        )

        return public_own_cloud_compute_tier_alternative_type_1
