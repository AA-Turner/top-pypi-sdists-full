from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_region import ComputeRegion
    from ..models.compute_region_option import ComputeRegionOption


T = TypeVar("T", bound="ComputeRegionList")


@_attrs_define
class ComputeRegionList:
    """
    Attributes:
        data (list[ComputeRegion]):
        closest (ComputeRegionOption | None | Unset): The available region nearest the customer (`country`, `CF-
            IPCountry`, else the organisation's stored location), or `null` when that is unknown or nothing is available.
    """

    data: list[ComputeRegion]
    closest: ComputeRegionOption | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_region_option import ComputeRegionOption  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        closest: dict[str, Any] | None | Unset
        if isinstance(self.closest, Unset):
            closest = UNSET
        elif isinstance(self.closest, ComputeRegionOption):
            closest = self.closest.to_dict()
        else:
            closest = self.closest

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )
        if closest is not UNSET:
            field_dict["closest"] = closest

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_region import ComputeRegion  # noqa: PLC0415
        from ..models.compute_region_option import ComputeRegionOption  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeRegion.from_dict(data_item_data)

            data.append(data_item)

        def _parse_closest(data: object) -> ComputeRegionOption | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                closest_type_0 = ComputeRegionOption.from_dict(data)

                return closest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeRegionOption | None | Unset, data)

        closest = _parse_closest(d.pop("closest", UNSET))

        compute_region_list = cls(
            data=data,
            closest=closest,
        )

        compute_region_list.additional_properties = d
        return compute_region_list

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
