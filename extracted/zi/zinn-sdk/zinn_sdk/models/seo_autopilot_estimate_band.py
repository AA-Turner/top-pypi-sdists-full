from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_estimate_band_basis import SeoAutopilotEstimateBandBasis

T = TypeVar("T", bound="SeoAutopilotEstimateBand")


@_attrs_define
class SeoAutopilotEstimateBand:
    """
    Attributes:
        dr_low (int):
        dr_high (int):
        links (int):
        unit_cost_minor (int): USD minor units.
        basis (SeoAutopilotEstimateBandBasis): `measured` = the median of real vendor prices; `default` = no priced
            vendor yet.
    """

    dr_low: int
    dr_high: int
    links: int
    unit_cost_minor: int
    basis: SeoAutopilotEstimateBandBasis
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dr_low = self.dr_low

        dr_high = self.dr_high

        links = self.links

        unit_cost_minor = self.unit_cost_minor

        basis = self.basis.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dr_low": dr_low,
                "dr_high": dr_high,
                "links": links,
                "unit_cost_minor": unit_cost_minor,
                "basis": basis,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        dr_low = d.pop("dr_low")

        dr_high = d.pop("dr_high")

        links = d.pop("links")

        unit_cost_minor = d.pop("unit_cost_minor")

        basis = SeoAutopilotEstimateBandBasis(d.pop("basis"))

        seo_autopilot_estimate_band = cls(
            dr_low=dr_low,
            dr_high=dr_high,
            links=links,
            unit_cost_minor=unit_cost_minor,
            basis=basis,
        )

        seo_autopilot_estimate_band.additional_properties = d
        return seo_autopilot_estimate_band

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
