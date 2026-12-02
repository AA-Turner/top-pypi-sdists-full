from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAutopilotOwnValues")


@_attrs_define
class AdsAutopilotOwnValues:
    """WASTEFIX r3 (za-79) — "Automatic actions, your values": each threshold the waste autopilot decides by, the
    customer's value beside the recommended one (the screen's "Recommended" label and "Reset to recommended"). Set
    through `updateAdsConnection` (`waste_threshold_minor`, `cluster_min_terms`, `modes.negatives`).

        Attributes:
            currency (str): The account currency (ISO 4217); empty before the first sync.
            waste_threshold_minor (int | None): The customer's own value; null = following the recommended one.
            waste_threshold_recommended_minor (int | None): What one conversion costs on this account (minor units); null
                while no spend is on record.
            cluster_min_terms (int | None): The customer's own value; null = following the recommended one.
            cluster_min_terms_recommended (int):
            negatives_auto_block (bool): True when the negatives mode is `auto` (clear waste is blocked with no person; Undo
                for 30 days).
            negatives_auto_block_recommended (bool):
    """

    currency: str
    waste_threshold_minor: int | None
    waste_threshold_recommended_minor: int | None
    cluster_min_terms: int | None
    cluster_min_terms_recommended: int
    negatives_auto_block: bool
    negatives_auto_block_recommended: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        waste_threshold_minor: int | None
        waste_threshold_minor = self.waste_threshold_minor

        waste_threshold_recommended_minor: int | None
        waste_threshold_recommended_minor = self.waste_threshold_recommended_minor

        cluster_min_terms: int | None
        cluster_min_terms = self.cluster_min_terms

        cluster_min_terms_recommended = self.cluster_min_terms_recommended

        negatives_auto_block = self.negatives_auto_block

        negatives_auto_block_recommended = self.negatives_auto_block_recommended

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "waste_threshold_minor": waste_threshold_minor,
                "waste_threshold_recommended_minor": waste_threshold_recommended_minor,
                "cluster_min_terms": cluster_min_terms,
                "cluster_min_terms_recommended": cluster_min_terms_recommended,
                "negatives_auto_block": negatives_auto_block,
                "negatives_auto_block_recommended": negatives_auto_block_recommended,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        def _parse_waste_threshold_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        waste_threshold_minor = _parse_waste_threshold_minor(d.pop("waste_threshold_minor"))

        def _parse_waste_threshold_recommended_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        waste_threshold_recommended_minor = _parse_waste_threshold_recommended_minor(
            d.pop("waste_threshold_recommended_minor")
        )

        def _parse_cluster_min_terms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cluster_min_terms = _parse_cluster_min_terms(d.pop("cluster_min_terms"))

        cluster_min_terms_recommended = d.pop("cluster_min_terms_recommended")

        negatives_auto_block = d.pop("negatives_auto_block")

        negatives_auto_block_recommended = d.pop("negatives_auto_block_recommended")

        ads_autopilot_own_values = cls(
            currency=currency,
            waste_threshold_minor=waste_threshold_minor,
            waste_threshold_recommended_minor=waste_threshold_recommended_minor,
            cluster_min_terms=cluster_min_terms,
            cluster_min_terms_recommended=cluster_min_terms_recommended,
            negatives_auto_block=negatives_auto_block,
            negatives_auto_block_recommended=negatives_auto_block_recommended,
        )

        ads_autopilot_own_values.additional_properties = d
        return ads_autopilot_own_values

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
