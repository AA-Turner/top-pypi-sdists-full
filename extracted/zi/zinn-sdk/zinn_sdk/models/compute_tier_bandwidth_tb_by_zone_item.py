from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTierBandwidthTbByZoneItem")


@_attrs_define
class ComputeTierBandwidthTbByZoneItem:
    """
    Attributes:
        zone (str): The data centre, as in `zone_prices`.
        tb (float): Terabytes included per month.
    """

    zone: str
    tb: float

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        tb = self.tb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "zone": zone,
                "tb": tb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone = d.pop("zone")

        tb = d.pop("tb")

        compute_tier_bandwidth_tb_by_zone_item = cls(
            zone=zone,
            tb=tb,
        )

        return compute_tier_bandwidth_tb_by_zone_item
