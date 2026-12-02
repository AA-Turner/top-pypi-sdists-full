from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plan_ads_launch_brief_body_networks_item_type_0 import PlanAdsLaunchBriefBodyNetworksItemType0
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plan_ads_launch_brief_body_networks_item_type_1 import PlanAdsLaunchBriefBodyNetworksItemType1
    from ..models.plan_ads_launch_brief_body_split import PlanAdsLaunchBriefBodySplit


T = TypeVar("T", bound="PlanAdsLaunchBriefBody")


@_attrs_define
class PlanAdsLaunchBriefBody:
    """
    Attributes:
        networks (list[PlanAdsLaunchBriefBodyNetworksItemType0 | PlanAdsLaunchBriefBodyNetworksItemType1]):
        split (PlanAdsLaunchBriefBodySplit | Unset):
    """

    networks: list[PlanAdsLaunchBriefBodyNetworksItemType0 | PlanAdsLaunchBriefBodyNetworksItemType1]
    split: PlanAdsLaunchBriefBodySplit | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        networks = []
        for networks_item_data in self.networks:
            networks_item: dict[str, Any] | str
            if isinstance(networks_item_data, PlanAdsLaunchBriefBodyNetworksItemType0):
                networks_item = networks_item_data.value
            else:
                networks_item = networks_item_data.to_dict()

            networks.append(networks_item)

        split: dict[str, Any] | Unset = UNSET
        if not isinstance(self.split, Unset):
            split = self.split.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "networks": networks,
            }
        )
        if split is not UNSET:
            field_dict["split"] = split

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plan_ads_launch_brief_body_networks_item_type_1 import PlanAdsLaunchBriefBodyNetworksItemType1  # noqa: PLC0415
        from ..models.plan_ads_launch_brief_body_split import PlanAdsLaunchBriefBodySplit  # noqa: PLC0415

        d = dict(src_dict)
        networks = []
        _networks = d.pop("networks")
        for networks_item_data in _networks:

            def _parse_networks_item(
                data: object,
            ) -> PlanAdsLaunchBriefBodyNetworksItemType0 | PlanAdsLaunchBriefBodyNetworksItemType1:
                try:
                    if not isinstance(data, str):
                        raise TypeError()
                    networks_item_type_0 = PlanAdsLaunchBriefBodyNetworksItemType0(data)

                    return networks_item_type_0
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                if not isinstance(data, dict):
                    raise TypeError()
                networks_item_type_1 = PlanAdsLaunchBriefBodyNetworksItemType1.from_dict(data)

                return networks_item_type_1

            networks_item = _parse_networks_item(networks_item_data)

            networks.append(networks_item)

        _split = d.pop("split", UNSET)
        split: PlanAdsLaunchBriefBodySplit | Unset
        if isinstance(_split, Unset):
            split = UNSET
        else:
            split = PlanAdsLaunchBriefBodySplit.from_dict(_split)

        plan_ads_launch_brief_body = cls(
            networks=networks,
            split=split,
        )

        plan_ads_launch_brief_body.additional_properties = d
        return plan_ads_launch_brief_body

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
