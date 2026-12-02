from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_imported_plan_state import AdsImportedPlanState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_imported_plan_decided_by import AdsImportedPlanDecidedBy
    from ..models.ads_imported_plan_item import AdsImportedPlanItem
    from ..models.ads_imported_plan_keep import AdsImportedPlanKeep


T = TypeVar("T", bound="AdsImportedPlan")


@_attrs_define
class AdsImportedPlan:
    """za-265: the imported account's plan from its own history. `state` is `ok`, `notEnoughHistory` or `noConversions` (no
    waste is judged on a thin or conversion-less history — `decided_by` carries the counts and the bars that decided it)
    or `paused` (the org is not in good standing). Money in integer micros; conversions in thousandths.

        Attributes:
            state (AdsImportedPlanState):
            built_at (datetime.datetime):
            decided_by (AdsImportedPlanDecidedBy | Unset):
            keep (AdsImportedPlanKeep | Unset):
            waste (list[AdsImportedPlanItem] | Unset):
            structural (list[AdsImportedPlanItem] | Unset):
    """

    state: AdsImportedPlanState
    built_at: datetime.datetime
    decided_by: AdsImportedPlanDecidedBy | Unset = UNSET
    keep: AdsImportedPlanKeep | Unset = UNSET
    waste: list[AdsImportedPlanItem] | Unset = UNSET
    structural: list[AdsImportedPlanItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        built_at = self.built_at.isoformat()

        decided_by: dict[str, Any] | Unset = UNSET
        if not isinstance(self.decided_by, Unset):
            decided_by = self.decided_by.to_dict()

        keep: dict[str, Any] | Unset = UNSET
        if not isinstance(self.keep, Unset):
            keep = self.keep.to_dict()

        waste: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.waste, Unset):
            waste = []
            for waste_item_data in self.waste:
                waste_item = waste_item_data.to_dict()
                waste.append(waste_item)

        structural: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.structural, Unset):
            structural = []
            for structural_item_data in self.structural:
                structural_item = structural_item_data.to_dict()
                structural.append(structural_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "built_at": built_at,
            }
        )
        if decided_by is not UNSET:
            field_dict["decided_by"] = decided_by
        if keep is not UNSET:
            field_dict["keep"] = keep
        if waste is not UNSET:
            field_dict["waste"] = waste
        if structural is not UNSET:
            field_dict["structural"] = structural

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_imported_plan_decided_by import AdsImportedPlanDecidedBy  # noqa: PLC0415
        from ..models.ads_imported_plan_item import AdsImportedPlanItem  # noqa: PLC0415
        from ..models.ads_imported_plan_keep import AdsImportedPlanKeep  # noqa: PLC0415

        d = dict(src_dict)
        state = AdsImportedPlanState(d.pop("state"))

        built_at = datetime.datetime.fromisoformat(d.pop("built_at"))

        _decided_by = d.pop("decided_by", UNSET)
        decided_by: AdsImportedPlanDecidedBy | Unset
        if isinstance(_decided_by, Unset):
            decided_by = UNSET
        else:
            decided_by = AdsImportedPlanDecidedBy.from_dict(_decided_by)

        _keep = d.pop("keep", UNSET)
        keep: AdsImportedPlanKeep | Unset
        if isinstance(_keep, Unset):
            keep = UNSET
        else:
            keep = AdsImportedPlanKeep.from_dict(_keep)

        _waste = d.pop("waste", UNSET)
        waste: list[AdsImportedPlanItem] | Unset = UNSET
        if _waste is not UNSET:
            waste = []
            for waste_item_data in _waste:
                waste_item = AdsImportedPlanItem.from_dict(waste_item_data)

                waste.append(waste_item)

        _structural = d.pop("structural", UNSET)
        structural: list[AdsImportedPlanItem] | Unset = UNSET
        if _structural is not UNSET:
            structural = []
            for structural_item_data in _structural:
                structural_item = AdsImportedPlanItem.from_dict(structural_item_data)

                structural.append(structural_item)

        ads_imported_plan = cls(
            state=state,
            built_at=built_at,
            decided_by=decided_by,
            keep=keep,
            waste=waste,
            structural=structural,
        )

        ads_imported_plan.additional_properties = d
        return ads_imported_plan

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
