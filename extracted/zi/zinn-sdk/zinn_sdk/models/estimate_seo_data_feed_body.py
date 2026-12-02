from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.estimate_seo_data_feed_body_cadence_days import EstimateSeoDataFeedBodyCadenceDays
from ..types import UNSET, Unset

T = TypeVar("T", bound="EstimateSeoDataFeedBody")


@_attrs_define
class EstimateSeoDataFeedBody:
    """
    Attributes:
        metrics (list[str] | Unset):
        cadence_days (EstimateSeoDataFeedBodyCadenceDays | Unset):  Default:
            EstimateSeoDataFeedBodyCadenceDays.VALUE_30.
    """

    metrics: list[str] | Unset = UNSET
    cadence_days: EstimateSeoDataFeedBodyCadenceDays | Unset = EstimateSeoDataFeedBodyCadenceDays.VALUE_30
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        metrics: list[str] | Unset = UNSET
        if not isinstance(self.metrics, Unset):
            metrics = self.metrics

        cadence_days: int | Unset = UNSET
        if not isinstance(self.cadence_days, Unset):
            cadence_days = self.cadence_days.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if metrics is not UNSET:
            field_dict["metrics"] = metrics
        if cadence_days is not UNSET:
            field_dict["cadence_days"] = cadence_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        metrics = cast(list[str], d.pop("metrics", UNSET))

        _cadence_days = d.pop("cadence_days", UNSET)
        cadence_days: EstimateSeoDataFeedBodyCadenceDays | Unset
        if isinstance(_cadence_days, Unset):
            cadence_days = UNSET
        else:
            cadence_days = EstimateSeoDataFeedBodyCadenceDays(_cadence_days)

        estimate_seo_data_feed_body = cls(
            metrics=metrics,
            cadence_days=cadence_days,
        )

        estimate_seo_data_feed_body.additional_properties = d
        return estimate_seo_data_feed_body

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
