from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.accelerate_wp import AccelerateWp
    from ..models.site_stack_state import SiteStackState


T = TypeVar("T", bound="SitePerformance")


@_attrs_define
class SitePerformance:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        stack_supported (bool): Whether **we** configure this site's web stack, so the controls below can take effect at
            all.

            Every control on this resource is applied over our **own** CloudLinux + LiteSpeed fleet. A site on a resold
            hosting package sits on a machine we do not configure, so the write used to succeed, the row changed, the tab
            re-rendered showing the cache on, and nothing reached the server. `PUT` now refuses with `STACK_NOT_OPERATED`,
            and clients hide the controls entirely.

            ⛔ A **capability**, never a health reading. `false` means *this site's stack is not ours to configure*; it does
            **not** mean the cache is broken, and a client that renders it as a fault says the opposite of the truth. The
            fields below stay present and keep reporting the stored row — staff read them, and an absent field is
            indistinguishable from one we failed to compute (§2.44).
        lscache_enabled (bool): LiteSpeed LSCache full-page cache. Free, native to the fleet.
        object_cache_enabled (bool): Redis per-site object cache. Free.
        object_cache_max_ttl (int): How long an object-cache entry may live, in seconds. `0` uses the plugin's own
            default.
        wp_memory_limit (str): `WP_MEMORY_LIMIT` for this site, e.g. `256M`; blank leaves WordPress's default. This is
            the per-site memory control: Redis has no per-user memory quota, so a shared instance cannot cap one site's
            footprint — what is genuinely per-site is the PHP memory WordPress may use.
        stack (SiteStackState): What the site's SERVER actually has, read back from it — never what was requested. The
            fields above this one are desired state: both cache flags default to true, so a surface that renders them as
            fact agrees with itself whatever the server is running. That is exactly how a live site came to show "full-page
            cache: on, object cache: on" with neither installed.
        accelerate_wp (AccelerateWp):
    """

    site_id: UUID
    stack_supported: bool
    lscache_enabled: bool
    object_cache_enabled: bool
    object_cache_max_ttl: int
    wp_memory_limit: str
    stack: SiteStackState
    accelerate_wp: AccelerateWp
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        stack_supported = self.stack_supported

        lscache_enabled = self.lscache_enabled

        object_cache_enabled = self.object_cache_enabled

        object_cache_max_ttl = self.object_cache_max_ttl

        wp_memory_limit = self.wp_memory_limit

        stack = self.stack.to_dict()

        accelerate_wp = self.accelerate_wp.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "stack_supported": stack_supported,
                "lscache_enabled": lscache_enabled,
                "object_cache_enabled": object_cache_enabled,
                "object_cache_max_ttl": object_cache_max_ttl,
                "wp_memory_limit": wp_memory_limit,
                "stack": stack,
                "accelerate_wp": accelerate_wp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.accelerate_wp import AccelerateWp  # noqa: PLC0415
        from ..models.site_stack_state import SiteStackState  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        stack_supported = d.pop("stack_supported")

        lscache_enabled = d.pop("lscache_enabled")

        object_cache_enabled = d.pop("object_cache_enabled")

        object_cache_max_ttl = d.pop("object_cache_max_ttl")

        wp_memory_limit = d.pop("wp_memory_limit")

        stack = SiteStackState.from_dict(d.pop("stack"))

        accelerate_wp = AccelerateWp.from_dict(d.pop("accelerate_wp"))

        site_performance = cls(
            site_id=site_id,
            stack_supported=stack_supported,
            lscache_enabled=lscache_enabled,
            object_cache_enabled=object_cache_enabled,
            object_cache_max_ttl=object_cache_max_ttl,
            wp_memory_limit=wp_memory_limit,
            stack=stack,
            accelerate_wp=accelerate_wp,
        )

        site_performance.additional_properties = d
        return site_performance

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
