from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_objective_targets_objective import AdsObjectiveTargetsObjective
from ..models.ads_objective_targets_placement import AdsObjectiveTargetsPlacement
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsObjectiveTargets")


@_attrs_define
class AdsObjectiveTargets:
    """A campaign objective and its targets (za-184, docs/1006 §43). Only the fields the objective uses are kept. Money is
    integer micros of the account's currency (§2.8).

        Attributes:
            objective (AdsObjectiveTargetsObjective):
            target_cpa_micros (int | Unset):
            target_roas_pct (int | Unset): 400 = a 4.00x return.
            margin_pct (int | Unset):
            share_pct (int | Unset):
            placement (AdsObjectiveTargetsPlacement | Unset):
            max_cpc_micros (int | Unset): The max-CPC limit; never sent above 3x the campaign's own 30-day average cost per
                click.
            max_cpm_micros (int | Unset): Reach only (za-201): the most 1,000 people reached may cost; 0 is no limit.
    """

    objective: AdsObjectiveTargetsObjective
    target_cpa_micros: int | Unset = UNSET
    target_roas_pct: int | Unset = UNSET
    margin_pct: int | Unset = UNSET
    share_pct: int | Unset = UNSET
    placement: AdsObjectiveTargetsPlacement | Unset = UNSET
    max_cpc_micros: int | Unset = UNSET
    max_cpm_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        objective = self.objective.value

        target_cpa_micros = self.target_cpa_micros

        target_roas_pct = self.target_roas_pct

        margin_pct = self.margin_pct

        share_pct = self.share_pct

        placement: str | Unset = UNSET
        if not isinstance(self.placement, Unset):
            placement = self.placement.value

        max_cpc_micros = self.max_cpc_micros

        max_cpm_micros = self.max_cpm_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "objective": objective,
            }
        )
        if target_cpa_micros is not UNSET:
            field_dict["target_cpa_micros"] = target_cpa_micros
        if target_roas_pct is not UNSET:
            field_dict["target_roas_pct"] = target_roas_pct
        if margin_pct is not UNSET:
            field_dict["margin_pct"] = margin_pct
        if share_pct is not UNSET:
            field_dict["share_pct"] = share_pct
        if placement is not UNSET:
            field_dict["placement"] = placement
        if max_cpc_micros is not UNSET:
            field_dict["max_cpc_micros"] = max_cpc_micros
        if max_cpm_micros is not UNSET:
            field_dict["max_cpm_micros"] = max_cpm_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        objective = AdsObjectiveTargetsObjective(d.pop("objective"))

        target_cpa_micros = d.pop("target_cpa_micros", UNSET)

        target_roas_pct = d.pop("target_roas_pct", UNSET)

        margin_pct = d.pop("margin_pct", UNSET)

        share_pct = d.pop("share_pct", UNSET)

        _placement = d.pop("placement", UNSET)
        placement: AdsObjectiveTargetsPlacement | Unset
        if isinstance(_placement, Unset):
            placement = UNSET
        else:
            placement = AdsObjectiveTargetsPlacement(_placement)

        max_cpc_micros = d.pop("max_cpc_micros", UNSET)

        max_cpm_micros = d.pop("max_cpm_micros", UNSET)

        ads_objective_targets = cls(
            objective=objective,
            target_cpa_micros=target_cpa_micros,
            target_roas_pct=target_roas_pct,
            margin_pct=margin_pct,
            share_pct=share_pct,
            placement=placement,
            max_cpc_micros=max_cpc_micros,
            max_cpm_micros=max_cpm_micros,
        )

        ads_objective_targets.additional_properties = d
        return ads_objective_targets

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
