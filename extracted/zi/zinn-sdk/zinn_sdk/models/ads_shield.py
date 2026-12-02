from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_shield_by_reason import AdsShieldByReason
    from ..models.ads_shield_estimate_sources import AdsShieldEstimateSources
    from ..models.ads_shield_estimated_wasted_item import AdsShieldEstimatedWastedItem
    from ..models.ads_shield_exclusions import AdsShieldExclusions
    from ..models.ads_shield_placement_guard_item import AdsShieldPlacementGuardItem


T = TypeVar("T", bound="AdsShield")


@_attrs_define
class AdsShield:
    """
    Attributes:
        org_id (UUID):
        enabled (bool):
        avg_cpc_minor (int):
        currency (str):
        conversion_paths (list[str]):
        period_days (int):
        clicks (int):
        suspected (int):
        converted (int):
        by_reason (AdsShieldByReason):
        estimated_wasted (list[AdsShieldEstimatedWastedItem]):
        suspect_at (int):
        reasons_known (list[str]):
        claim_window_days (int):
        retention_days (int):
        estimate_sources (AdsShieldEstimateSources | Unset): How many estimated costs came from Google's measured
            average CPC for the click's keyword (`keyword_day`) or campaign (`campaign_day`) that day, or from the
            organisation's own `avg_cpc` — every one is an estimate.
        exclusions_enabled (bool | Unset):
        placements_enabled (bool | Unset): The placement guard's switch (za-N18).
        placement_guard (list[AdsShieldPlacementGuardItem] | Unset): Per connection, what the placement guard's last
            pass read (za-N18).
        exclusions (AdsShieldExclusions | Unset): The organisation's shield exclusions counted by status.
    """

    org_id: UUID
    enabled: bool
    avg_cpc_minor: int
    currency: str
    conversion_paths: list[str]
    period_days: int
    clicks: int
    suspected: int
    converted: int
    by_reason: AdsShieldByReason
    estimated_wasted: list[AdsShieldEstimatedWastedItem]
    suspect_at: int
    reasons_known: list[str]
    claim_window_days: int
    retention_days: int
    estimate_sources: AdsShieldEstimateSources | Unset = UNSET
    exclusions_enabled: bool | Unset = UNSET
    placements_enabled: bool | Unset = UNSET
    placement_guard: list[AdsShieldPlacementGuardItem] | Unset = UNSET
    exclusions: AdsShieldExclusions | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        enabled = self.enabled

        avg_cpc_minor = self.avg_cpc_minor

        currency = self.currency

        conversion_paths = self.conversion_paths

        period_days = self.period_days

        clicks = self.clicks

        suspected = self.suspected

        converted = self.converted

        by_reason = self.by_reason.to_dict()

        estimated_wasted = []
        for estimated_wasted_item_data in self.estimated_wasted:
            estimated_wasted_item = estimated_wasted_item_data.to_dict()
            estimated_wasted.append(estimated_wasted_item)

        suspect_at = self.suspect_at

        reasons_known = self.reasons_known

        claim_window_days = self.claim_window_days

        retention_days = self.retention_days

        estimate_sources: dict[str, Any] | Unset = UNSET
        if not isinstance(self.estimate_sources, Unset):
            estimate_sources = self.estimate_sources.to_dict()

        exclusions_enabled = self.exclusions_enabled

        placements_enabled = self.placements_enabled

        placement_guard: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.placement_guard, Unset):
            placement_guard = []
            for placement_guard_item_data in self.placement_guard:
                placement_guard_item = placement_guard_item_data.to_dict()
                placement_guard.append(placement_guard_item)

        exclusions: dict[str, Any] | Unset = UNSET
        if not isinstance(self.exclusions, Unset):
            exclusions = self.exclusions.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "enabled": enabled,
                "avg_cpc_minor": avg_cpc_minor,
                "currency": currency,
                "conversion_paths": conversion_paths,
                "period_days": period_days,
                "clicks": clicks,
                "suspected": suspected,
                "converted": converted,
                "by_reason": by_reason,
                "estimated_wasted": estimated_wasted,
                "suspect_at": suspect_at,
                "reasons_known": reasons_known,
                "claim_window_days": claim_window_days,
                "retention_days": retention_days,
            }
        )
        if estimate_sources is not UNSET:
            field_dict["estimate_sources"] = estimate_sources
        if exclusions_enabled is not UNSET:
            field_dict["exclusions_enabled"] = exclusions_enabled
        if placements_enabled is not UNSET:
            field_dict["placements_enabled"] = placements_enabled
        if placement_guard is not UNSET:
            field_dict["placement_guard"] = placement_guard
        if exclusions is not UNSET:
            field_dict["exclusions"] = exclusions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_shield_by_reason import AdsShieldByReason  # noqa: PLC0415
        from ..models.ads_shield_estimate_sources import AdsShieldEstimateSources  # noqa: PLC0415
        from ..models.ads_shield_estimated_wasted_item import AdsShieldEstimatedWastedItem  # noqa: PLC0415
        from ..models.ads_shield_exclusions import AdsShieldExclusions  # noqa: PLC0415
        from ..models.ads_shield_placement_guard_item import AdsShieldPlacementGuardItem  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        enabled = d.pop("enabled")

        avg_cpc_minor = d.pop("avg_cpc_minor")

        currency = d.pop("currency")

        conversion_paths = cast(list[str], d.pop("conversion_paths"))

        period_days = d.pop("period_days")

        clicks = d.pop("clicks")

        suspected = d.pop("suspected")

        converted = d.pop("converted")

        by_reason = AdsShieldByReason.from_dict(d.pop("by_reason"))

        estimated_wasted = []
        _estimated_wasted = d.pop("estimated_wasted")
        for estimated_wasted_item_data in _estimated_wasted:
            estimated_wasted_item = AdsShieldEstimatedWastedItem.from_dict(estimated_wasted_item_data)

            estimated_wasted.append(estimated_wasted_item)

        suspect_at = d.pop("suspect_at")

        reasons_known = cast(list[str], d.pop("reasons_known"))

        claim_window_days = d.pop("claim_window_days")

        retention_days = d.pop("retention_days")

        _estimate_sources = d.pop("estimate_sources", UNSET)
        estimate_sources: AdsShieldEstimateSources | Unset
        if isinstance(_estimate_sources, Unset):
            estimate_sources = UNSET
        else:
            estimate_sources = AdsShieldEstimateSources.from_dict(_estimate_sources)

        exclusions_enabled = d.pop("exclusions_enabled", UNSET)

        placements_enabled = d.pop("placements_enabled", UNSET)

        _placement_guard = d.pop("placement_guard", UNSET)
        placement_guard: list[AdsShieldPlacementGuardItem] | Unset = UNSET
        if _placement_guard is not UNSET:
            placement_guard = []
            for placement_guard_item_data in _placement_guard:
                placement_guard_item = AdsShieldPlacementGuardItem.from_dict(placement_guard_item_data)

                placement_guard.append(placement_guard_item)

        _exclusions = d.pop("exclusions", UNSET)
        exclusions: AdsShieldExclusions | Unset
        if isinstance(_exclusions, Unset):
            exclusions = UNSET
        else:
            exclusions = AdsShieldExclusions.from_dict(_exclusions)

        ads_shield = cls(
            org_id=org_id,
            enabled=enabled,
            avg_cpc_minor=avg_cpc_minor,
            currency=currency,
            conversion_paths=conversion_paths,
            period_days=period_days,
            clicks=clicks,
            suspected=suspected,
            converted=converted,
            by_reason=by_reason,
            estimated_wasted=estimated_wasted,
            suspect_at=suspect_at,
            reasons_known=reasons_known,
            claim_window_days=claim_window_days,
            retention_days=retention_days,
            estimate_sources=estimate_sources,
            exclusions_enabled=exclusions_enabled,
            placements_enabled=placements_enabled,
            placement_guard=placement_guard,
            exclusions=exclusions,
        )

        ads_shield.additional_properties = d
        return ads_shield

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
