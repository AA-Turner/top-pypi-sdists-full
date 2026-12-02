from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sla_policy_exclusions_item import SlaPolicyExclusionsItem

if TYPE_CHECKING:
    from ..models.sla_policy_tiers_item import SlaPolicyTiersItem


T = TypeVar("T", bound="SlaPolicy")


@_attrs_define
class SlaPolicy:
    """
    Attributes:
        uptime_target_percent (str): The published monthly commitment, e.g. `"99.9"`. A string, not a number, so a
            client renders exactly what we publish rather than a float's idea of it. Example: 99.9.
        claim_window_days (int): Days after a month ends during which it may still be claimed. Example: 30.
        min_coverage_percent (str): The share of a month we must have measured for the reading to adjudicate. Below it
            the month is `unadjudicable` and the customer's claimed tier stands — our coverage gap is ours to carry, because
            they cannot audit it and we can. Example: 95.
        exclusions (list[SlaPolicyExclusionsItem]): What is not credited. ⛔ There is deliberately **no upstream-provider
            exclusion**: a hosting customer bought hosting from Zinn Digital® and never chose our suppliers, so whose
            hardware failed is our problem by construction (`CLAUDE.md` §2.57).
        tiers (list[SlaPolicyTiersItem]):
    """

    uptime_target_percent: str
    claim_window_days: int
    min_coverage_percent: str
    exclusions: list[SlaPolicyExclusionsItem]
    tiers: list[SlaPolicyTiersItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        uptime_target_percent = self.uptime_target_percent

        claim_window_days = self.claim_window_days

        min_coverage_percent = self.min_coverage_percent

        exclusions = []
        for exclusions_item_data in self.exclusions:
            exclusions_item = exclusions_item_data.value
            exclusions.append(exclusions_item)

        tiers = []
        for tiers_item_data in self.tiers:
            tiers_item = tiers_item_data.to_dict()
            tiers.append(tiers_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "uptime_target_percent": uptime_target_percent,
                "claim_window_days": claim_window_days,
                "min_coverage_percent": min_coverage_percent,
                "exclusions": exclusions,
                "tiers": tiers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sla_policy_tiers_item import SlaPolicyTiersItem  # noqa: PLC0415

        d = dict(src_dict)
        uptime_target_percent = d.pop("uptime_target_percent")

        claim_window_days = d.pop("claim_window_days")

        min_coverage_percent = d.pop("min_coverage_percent")

        exclusions = []
        _exclusions = d.pop("exclusions")
        for exclusions_item_data in _exclusions:
            exclusions_item = SlaPolicyExclusionsItem(exclusions_item_data)

            exclusions.append(exclusions_item)

        tiers = []
        _tiers = d.pop("tiers")
        for tiers_item_data in _tiers:
            tiers_item = SlaPolicyTiersItem.from_dict(tiers_item_data)

            tiers.append(tiers_item)

        sla_policy = cls(
            uptime_target_percent=uptime_target_percent,
            claim_window_days=claim_window_days,
            min_coverage_percent=min_coverage_percent,
            exclusions=exclusions,
            tiers=tiers,
        )

        sla_policy.additional_properties = d
        return sla_policy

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
