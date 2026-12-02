from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeResizeRequest")


@_attrs_define
class ComputeResizeRequest:
    """The machine size to move to. Send `plan_code` on an own-account range (W43-48): several plans are built on one
    machine type there, so a type alone is refused when it is ambiguous. At least one of the two is required.

        Attributes:
            spec (str | Unset): The target size, as `getComputeCatalogue` reported it.
            plan_code (str | Unset): The plan to move to, as `getComputeCatalogue`'s `tiers[].plan_code`.
    """

    spec: str | Unset = UNSET
    plan_code: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        spec = self.spec

        plan_code = self.plan_code

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if spec is not UNSET:
            field_dict["spec"] = spec
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        spec = d.pop("spec", UNSET)

        plan_code = d.pop("plan_code", UNSET)

        compute_resize_request = cls(
            spec=spec,
            plan_code=plan_code,
        )

        return compute_resize_request
