from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_vps_options import ComputeVpsOptions


T = TypeVar("T", bound="GetVpsAddonOptionsResponse200")


@_attrs_define
class GetVpsAddonOptionsResponse200:
    """
    Attributes:
        data (ComputeVpsOptions): The paid options a VPS of one size can carry, grouped by kind.
    """

    data: ComputeVpsOptions

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_vps_options import ComputeVpsOptions  # noqa: PLC0415

        d = dict(src_dict)
        data = ComputeVpsOptions.from_dict(d.pop("data"))

        get_vps_addon_options_response_200 = cls(
            data=data,
        )

        return get_vps_addon_options_response_200
