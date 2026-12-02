from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_own_vps_sizes_item_zones_item import SiteOwnVpsSizesItemZonesItem


T = TypeVar("T", bound="SiteOwnVpsSizesItem")


@_attrs_define
class SiteOwnVpsSizesItem:
    """
    Attributes:
        plan_code (str):
        name (str):
        cores (int | None):
        ram_gb (float | None):
        disk_gb (int | None):
        zones (list[SiteOwnVpsSizesItemZonesItem]):
    """

    plan_code: str
    name: str
    cores: int | None
    ram_gb: float | None
    disk_gb: int | None
    zones: list[SiteOwnVpsSizesItemZonesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        name = self.name

        cores: int | None
        cores = self.cores

        ram_gb: float | None
        ram_gb = self.ram_gb

        disk_gb: int | None
        disk_gb = self.disk_gb

        zones = []
        for zones_item_data in self.zones:
            zones_item = zones_item_data.to_dict()
            zones.append(zones_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "name": name,
                "cores": cores,
                "ram_gb": ram_gb,
                "disk_gb": disk_gb,
                "zones": zones,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_own_vps_sizes_item_zones_item import SiteOwnVpsSizesItemZonesItem  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        name = d.pop("name")

        def _parse_cores(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cores = _parse_cores(d.pop("cores"))

        def _parse_ram_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        ram_gb = _parse_ram_gb(d.pop("ram_gb"))

        def _parse_disk_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_gb = _parse_disk_gb(d.pop("disk_gb"))

        zones = []
        _zones = d.pop("zones")
        for zones_item_data in _zones:
            zones_item = SiteOwnVpsSizesItemZonesItem.from_dict(zones_item_data)

            zones.append(zones_item)

        site_own_vps_sizes_item = cls(
            plan_code=plan_code,
            name=name,
            cores=cores,
            ram_gb=ram_gb,
            disk_gb=disk_gb,
            zones=zones,
        )

        site_own_vps_sizes_item.additional_properties = d
        return site_own_vps_sizes_item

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
