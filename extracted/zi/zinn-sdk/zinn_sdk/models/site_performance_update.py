from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.accelerate_wp_tier import AccelerateWpTier
from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePerformanceUpdate")


@_attrs_define
class SitePerformanceUpdate:
    """Merge semantics — send only what changed. An absent field is left alone, never reset, so switching on AccelerateWP
    cannot silently disable LSCache.

        Attributes:
            lscache_enabled (bool | Unset):
            object_cache_enabled (bool | Unset):
            object_cache_max_ttl (int | Unset):
            wp_memory_limit (str | Unset): A PHP memory shorthand (`256M`, `1G`) or blank to clear the override. Anything
                PHP cannot parse is rejected with `INVALID_MEMORY_LIMIT` rather than normalised — PHP treats an unparseable
                value as bytes-or-zero and falls back to its own default, so a bad value would show on screen and do nothing.
            accelerate_wp_tier (AccelerateWpTier | Unset): The AccelerateWP tier. `free` is the absence of the upsell, not a
                tier of it — the free cache layers are separate booleans on `SitePerformance`.
    """

    lscache_enabled: bool | Unset = UNSET
    object_cache_enabled: bool | Unset = UNSET
    object_cache_max_ttl: int | Unset = UNSET
    wp_memory_limit: str | Unset = UNSET
    accelerate_wp_tier: AccelerateWpTier | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        lscache_enabled = self.lscache_enabled

        object_cache_enabled = self.object_cache_enabled

        object_cache_max_ttl = self.object_cache_max_ttl

        wp_memory_limit = self.wp_memory_limit

        accelerate_wp_tier: str | Unset = UNSET
        if not isinstance(self.accelerate_wp_tier, Unset):
            accelerate_wp_tier = self.accelerate_wp_tier.value

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if lscache_enabled is not UNSET:
            field_dict["lscache_enabled"] = lscache_enabled
        if object_cache_enabled is not UNSET:
            field_dict["object_cache_enabled"] = object_cache_enabled
        if object_cache_max_ttl is not UNSET:
            field_dict["object_cache_max_ttl"] = object_cache_max_ttl
        if wp_memory_limit is not UNSET:
            field_dict["wp_memory_limit"] = wp_memory_limit
        if accelerate_wp_tier is not UNSET:
            field_dict["accelerate_wp_tier"] = accelerate_wp_tier

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        lscache_enabled = d.pop("lscache_enabled", UNSET)

        object_cache_enabled = d.pop("object_cache_enabled", UNSET)

        object_cache_max_ttl = d.pop("object_cache_max_ttl", UNSET)

        wp_memory_limit = d.pop("wp_memory_limit", UNSET)

        _accelerate_wp_tier = d.pop("accelerate_wp_tier", UNSET)
        accelerate_wp_tier: AccelerateWpTier | Unset
        if isinstance(_accelerate_wp_tier, Unset):
            accelerate_wp_tier = UNSET
        else:
            accelerate_wp_tier = AccelerateWpTier(_accelerate_wp_tier)

        site_performance_update = cls(
            lscache_enabled=lscache_enabled,
            object_cache_enabled=object_cache_enabled,
            object_cache_max_ttl=object_cache_max_ttl,
            wp_memory_limit=wp_memory_limit,
            accelerate_wp_tier=accelerate_wp_tier,
        )

        return site_performance_update
