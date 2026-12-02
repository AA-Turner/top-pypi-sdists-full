from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_placement_goal_report_type_0_proposals_item_kind import AdsPlacementGoalReportType0ProposalsItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsPlacementGoalReportType0ProposalsItem")


@_attrs_define
class AdsPlacementGoalReportType0ProposalsItem:
    """
    Attributes:
        step (int):
        kind (AdsPlacementGoalReportType0ProposalsItemKind):
        fix (str):
        placement (str | Unset):
        share_pct (int | Unset):
        cap_micros (int | Unset):
        from_micros (int | Unset):
        to_micros (int | Unset):
    """

    step: int
    kind: AdsPlacementGoalReportType0ProposalsItemKind
    fix: str
    placement: str | Unset = UNSET
    share_pct: int | Unset = UNSET
    cap_micros: int | Unset = UNSET
    from_micros: int | Unset = UNSET
    to_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        step = self.step

        kind = self.kind.value

        fix = self.fix

        placement = self.placement

        share_pct = self.share_pct

        cap_micros = self.cap_micros

        from_micros = self.from_micros

        to_micros = self.to_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "step": step,
                "kind": kind,
                "fix": fix,
            }
        )
        if placement is not UNSET:
            field_dict["placement"] = placement
        if share_pct is not UNSET:
            field_dict["share_pct"] = share_pct
        if cap_micros is not UNSET:
            field_dict["cap_micros"] = cap_micros
        if from_micros is not UNSET:
            field_dict["from_micros"] = from_micros
        if to_micros is not UNSET:
            field_dict["to_micros"] = to_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        step = d.pop("step")

        kind = AdsPlacementGoalReportType0ProposalsItemKind(d.pop("kind"))

        fix = d.pop("fix")

        placement = d.pop("placement", UNSET)

        share_pct = d.pop("share_pct", UNSET)

        cap_micros = d.pop("cap_micros", UNSET)

        from_micros = d.pop("from_micros", UNSET)

        to_micros = d.pop("to_micros", UNSET)

        ads_placement_goal_report_type_0_proposals_item = cls(
            step=step,
            kind=kind,
            fix=fix,
            placement=placement,
            share_pct=share_pct,
            cap_micros=cap_micros,
            from_micros=from_micros,
            to_micros=to_micros,
        )

        ads_placement_goal_report_type_0_proposals_item.additional_properties = d
        return ads_placement_goal_report_type_0_proposals_item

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
