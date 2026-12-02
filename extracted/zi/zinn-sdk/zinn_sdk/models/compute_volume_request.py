from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeVolumeRequest")


@_attrs_define
class ComputeVolumeRequest:
    """
    Attributes:
        size_gib (int):
        label (str | Unset):
    """

    size_gib: int
    label: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        size_gib = self.size_gib

        label = self.label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "size_gib": size_gib,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        size_gib = d.pop("size_gib")

        label = d.pop("label", UNSET)

        compute_volume_request = cls(
            size_gib=size_gib,
            label=label,
        )

        return compute_volume_request
