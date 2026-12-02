from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_floating_ip_request_family import ComputeFloatingIpRequestFamily

T = TypeVar("T", bound="ComputeFloatingIpRequest")


@_attrs_define
class ComputeFloatingIpRequest:
    """
    Attributes:
        family (ComputeFloatingIpRequestFamily):
    """

    family: ComputeFloatingIpRequestFamily

    def to_dict(self) -> dict[str, Any]:
        family = self.family.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "family": family,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        family = ComputeFloatingIpRequestFamily(d.pop("family"))

        compute_floating_ip_request = cls(
            family=family,
        )

        return compute_floating_ip_request
