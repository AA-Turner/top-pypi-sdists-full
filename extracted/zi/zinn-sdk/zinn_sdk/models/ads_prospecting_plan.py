from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_prospecting_plan_status import AdsProspectingPlanStatus

if TYPE_CHECKING:
    from ..models.ads_prospecting_plan_campaign import AdsProspectingPlanCampaign
    from ..models.ads_prospecting_plan_groups_item import AdsProspectingPlanGroupsItem
    from ..models.ads_prospecting_plan_negatives_item import AdsProspectingPlanNegativesItem
    from ..models.ads_prospecting_plan_refused_type_0 import AdsProspectingPlanRefusedType0


T = TypeVar("T", bound="AdsProspectingPlan")


@_attrs_define
class AdsProspectingPlan:
    """
    Attributes:
        status (AdsProspectingPlanStatus):
        change_id (None | str):
        campaign (AdsProspectingPlanCampaign):
        business_type (str):
        paid (bool):
        free_seeker (bool):
        groups (list[AdsProspectingPlanGroupsItem]):
        negatives (list[AdsProspectingPlanNegativesItem]):
        refused (AdsProspectingPlanRefusedType0 | None):
    """

    status: AdsProspectingPlanStatus
    change_id: None | str
    campaign: AdsProspectingPlanCampaign
    business_type: str
    paid: bool
    free_seeker: bool
    groups: list[AdsProspectingPlanGroupsItem]
    negatives: list[AdsProspectingPlanNegativesItem]
    refused: AdsProspectingPlanRefusedType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_prospecting_plan_refused_type_0 import AdsProspectingPlanRefusedType0  # noqa: PLC0415

        status = self.status.value

        change_id: None | str
        change_id = self.change_id

        campaign = self.campaign.to_dict()

        business_type = self.business_type

        paid = self.paid

        free_seeker = self.free_seeker

        groups = []
        for groups_item_data in self.groups:
            groups_item = groups_item_data.to_dict()
            groups.append(groups_item)

        negatives = []
        for negatives_item_data in self.negatives:
            negatives_item = negatives_item_data.to_dict()
            negatives.append(negatives_item)

        refused: dict[str, Any] | None
        if isinstance(self.refused, AdsProspectingPlanRefusedType0):
            refused = self.refused.to_dict()
        else:
            refused = self.refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "change_id": change_id,
                "campaign": campaign,
                "business_type": business_type,
                "paid": paid,
                "free_seeker": free_seeker,
                "groups": groups,
                "negatives": negatives,
                "refused": refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_prospecting_plan_campaign import AdsProspectingPlanCampaign  # noqa: PLC0415
        from ..models.ads_prospecting_plan_groups_item import AdsProspectingPlanGroupsItem  # noqa: PLC0415
        from ..models.ads_prospecting_plan_negatives_item import AdsProspectingPlanNegativesItem  # noqa: PLC0415
        from ..models.ads_prospecting_plan_refused_type_0 import AdsProspectingPlanRefusedType0  # noqa: PLC0415

        d = dict(src_dict)
        status = AdsProspectingPlanStatus(d.pop("status"))

        def _parse_change_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        change_id = _parse_change_id(d.pop("change_id"))

        campaign = AdsProspectingPlanCampaign.from_dict(d.pop("campaign"))

        business_type = d.pop("business_type")

        paid = d.pop("paid")

        free_seeker = d.pop("free_seeker")

        groups = []
        _groups = d.pop("groups")
        for groups_item_data in _groups:
            groups_item = AdsProspectingPlanGroupsItem.from_dict(groups_item_data)

            groups.append(groups_item)

        negatives = []
        _negatives = d.pop("negatives")
        for negatives_item_data in _negatives:
            negatives_item = AdsProspectingPlanNegativesItem.from_dict(negatives_item_data)

            negatives.append(negatives_item)

        def _parse_refused(data: object) -> AdsProspectingPlanRefusedType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refused_type_0 = AdsProspectingPlanRefusedType0.from_dict(data)

                return refused_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsProspectingPlanRefusedType0 | None, data)

        refused = _parse_refused(d.pop("refused"))

        ads_prospecting_plan = cls(
            status=status,
            change_id=change_id,
            campaign=campaign,
            business_type=business_type,
            paid=paid,
            free_seeker=free_seeker,
            groups=groups,
            negatives=negatives,
            refused=refused,
        )

        ads_prospecting_plan.additional_properties = d
        return ads_prospecting_plan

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
