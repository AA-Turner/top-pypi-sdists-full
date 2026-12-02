from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteCdnTieredCache")


@_attrs_define
class SiteCdnTieredCache:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        supported (bool): A fact about the **driver** — whether this provider has the feature at all. Example: True.
        tiered_cache (bool):  Example: False.
        tiered_cache_editable (bool): A fact about the **zone's plan**, reported separately from `supported`. A free
            zone answers `false` and the control must be disabled rather than offering a save the provider will refuse.
            Example: False.
        smart_routing (bool | None): `null` — never `false` — when the provider refuses to report it. `false` would tell
            a customer that a paid feature they are not buying is switched off.
        smart_routing_editable (bool):  Example: False.
    """

    site_id: UUID
    supported: bool
    tiered_cache: bool
    tiered_cache_editable: bool
    smart_routing: bool | None
    smart_routing_editable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        tiered_cache = self.tiered_cache

        tiered_cache_editable = self.tiered_cache_editable

        smart_routing: bool | None
        smart_routing = self.smart_routing

        smart_routing_editable = self.smart_routing_editable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "tiered_cache": tiered_cache,
                "tiered_cache_editable": tiered_cache_editable,
                "smart_routing": smart_routing,
                "smart_routing_editable": smart_routing_editable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        tiered_cache = d.pop("tiered_cache")

        tiered_cache_editable = d.pop("tiered_cache_editable")

        def _parse_smart_routing(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        smart_routing = _parse_smart_routing(d.pop("smart_routing"))

        smart_routing_editable = d.pop("smart_routing_editable")

        site_cdn_tiered_cache = cls(
            site_id=site_id,
            supported=supported,
            tiered_cache=tiered_cache,
            tiered_cache_editable=tiered_cache_editable,
            smart_routing=smart_routing,
            smart_routing_editable=smart_routing_editable,
        )

        site_cdn_tiered_cache.additional_properties = d
        return site_cdn_tiered_cache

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
