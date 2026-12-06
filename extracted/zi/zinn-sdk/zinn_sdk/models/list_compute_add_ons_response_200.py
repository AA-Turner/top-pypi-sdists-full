from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_add_on_offer import ComputeAddOnOffer
    from ..models.compute_panel_lsws_tier import ComputePanelLswsTier


T = TypeVar("T", bound="ListComputeAddOnsResponse200")


@_attrs_define
class ListComputeAddOnsResponse200:
    """
    Attributes:
        data (list[ComputeAddOnOffer]):
        panel_lsws_tiers (list[ComputePanelLswsTier] | Unset): CP-LSWS r3: LiteSpeed Enterprise on a server ordered WITH
            the Zinn® panel is priced by the size's vCPU count, not the flat `litespeed` figure: one row per tier (vendor
            cost plus the editable markup row), in `currency`. Empty on another range, or when the tiers cannot be priced
            (the add-on is then refused on a panel order).
    """

    data: list[ComputeAddOnOffer]
    panel_lsws_tiers: list[ComputePanelLswsTier] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        panel_lsws_tiers: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.panel_lsws_tiers, Unset):
            panel_lsws_tiers = []
            for panel_lsws_tiers_item_data in self.panel_lsws_tiers:
                panel_lsws_tiers_item = panel_lsws_tiers_item_data.to_dict()
                panel_lsws_tiers.append(panel_lsws_tiers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )
        if panel_lsws_tiers is not UNSET:
            field_dict["panel_lsws_tiers"] = panel_lsws_tiers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_add_on_offer import ComputeAddOnOffer  # noqa: PLC0415
        from ..models.compute_panel_lsws_tier import ComputePanelLswsTier  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeAddOnOffer.from_dict(data_item_data)

            data.append(data_item)

        _panel_lsws_tiers = d.pop("panel_lsws_tiers", UNSET)
        panel_lsws_tiers: list[ComputePanelLswsTier] | Unset = UNSET
        if _panel_lsws_tiers is not UNSET:
            panel_lsws_tiers = []
            for panel_lsws_tiers_item_data in _panel_lsws_tiers:
                panel_lsws_tiers_item = ComputePanelLswsTier.from_dict(panel_lsws_tiers_item_data)

                panel_lsws_tiers.append(panel_lsws_tiers_item)

        list_compute_add_ons_response_200 = cls(
            data=data,
            panel_lsws_tiers=panel_lsws_tiers,
        )

        return list_compute_add_ons_response_200
