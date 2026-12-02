from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTierAlternativeType0")


@_attrs_define
class ComputeTierAlternativeType0:
    """On a sold-out plan, the closest plan a customer can order right now instead (same product line, GPU only for GPU,
    the same range first); null otherwise.

        Attributes:
            deploy_target (str):
            plan_code (str):
            name (str):
    """

    deploy_target: str
    plan_code: str
    name: str

    def to_dict(self) -> dict[str, Any]:
        deploy_target = self.deploy_target

        plan_code = self.plan_code

        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "deploy_target": deploy_target,
                "plan_code": plan_code,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        deploy_target = d.pop("deploy_target")

        plan_code = d.pop("plan_code")

        name = d.pop("name")

        compute_tier_alternative_type_0 = cls(
            deploy_target=deploy_target,
            plan_code=plan_code,
            name=name,
        )

        return compute_tier_alternative_type_0
