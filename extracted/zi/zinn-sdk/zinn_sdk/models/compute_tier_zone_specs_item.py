from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTierZoneSpecsItem")


@_attrs_define
class ComputeTierZoneSpecsItem:
    """
    Attributes:
        zone (str): The data centre, as in `zone_prices`.
        spec (str): The supplier machine built there now.
        traffic_tb (float | None): Terabytes of traffic that machine includes per month there: the customer's allowance,
            90 % of the provider's figure (gap 13).
    """

    zone: str
    spec: str
    traffic_tb: float | None

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        spec = self.spec

        traffic_tb: float | None
        traffic_tb = self.traffic_tb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "zone": zone,
                "spec": spec,
                "traffic_tb": traffic_tb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone = d.pop("zone")

        spec = d.pop("spec")

        def _parse_traffic_tb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        traffic_tb = _parse_traffic_tb(d.pop("traffic_tb"))

        compute_tier_zone_specs_item = cls(
            zone=zone,
            spec=spec,
            traffic_tb=traffic_tb,
        )

        return compute_tier_zone_specs_item
