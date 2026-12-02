from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_quality_segment_dimension import AdsQualitySegmentDimension
from ..models.ads_quality_segment_verdict import AdsQualitySegmentVerdict

T = TypeVar("T", bound="AdsQualitySegment")


@_attrs_define
class AdsQualitySegment:
    """
    Attributes:
        dimension (AdsQualitySegmentDimension):
        value (str):
        label (str):
        clicks (int):
        cost_micros (int):
        signups (float):
        activated (float):
        paid (float):
        verdict (AdsQualitySegmentVerdict):
        action (str): pause, bidDown, negative, or empty.
        outcome (str): queued, applied, held, failed, refused:<reason>, or empty.
        held (list[str]): The collision guard's reasons.
    """

    dimension: AdsQualitySegmentDimension
    value: str
    label: str
    clicks: int
    cost_micros: int
    signups: float
    activated: float
    paid: float
    verdict: AdsQualitySegmentVerdict
    action: str
    outcome: str
    held: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dimension = self.dimension.value

        value = self.value

        label = self.label

        clicks = self.clicks

        cost_micros = self.cost_micros

        signups = self.signups

        activated = self.activated

        paid = self.paid

        verdict = self.verdict.value

        action = self.action

        outcome = self.outcome

        held = self.held

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dimension": dimension,
                "value": value,
                "label": label,
                "clicks": clicks,
                "cost_micros": cost_micros,
                "signups": signups,
                "activated": activated,
                "paid": paid,
                "verdict": verdict,
                "action": action,
                "outcome": outcome,
                "held": held,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        dimension = AdsQualitySegmentDimension(d.pop("dimension"))

        value = d.pop("value")

        label = d.pop("label")

        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        signups = d.pop("signups")

        activated = d.pop("activated")

        paid = d.pop("paid")

        verdict = AdsQualitySegmentVerdict(d.pop("verdict"))

        action = d.pop("action")

        outcome = d.pop("outcome")

        held = cast(list[str], d.pop("held"))

        ads_quality_segment = cls(
            dimension=dimension,
            value=value,
            label=label,
            clicks=clicks,
            cost_micros=cost_micros,
            signups=signups,
            activated=activated,
            paid=paid,
            verdict=verdict,
            action=action,
            outcome=outcome,
            held=held,
        )

        ads_quality_segment.additional_properties = d
        return ads_quality_segment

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
