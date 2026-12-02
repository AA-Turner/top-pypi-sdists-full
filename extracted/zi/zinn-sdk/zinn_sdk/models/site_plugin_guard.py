from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.plugin_guard_hit import PluginGuardHit
    from ..models.plugin_update_attempt import PluginUpdateAttempt
    from ..models.site_integrity_finding import SiteIntegrityFinding
    from ..models.site_plugin_update_hold import SitePluginUpdateHold


T = TypeVar("T", bound="SitePluginGuard")


@_attrs_define
class SitePluginGuard:
    """
    Attributes:
        hits (list[PluginGuardHit]):
        holds (list[SitePluginUpdateHold]): Plugin updates on hold for this site (its own and every site's), holding or
            released in the last 30 days.
        updates (list[PluginUpdateAttempt]): Plugin updates the platform applied or refused on this site in the last 90
            days, newest first.
        integrity (list[SiteIntegrityFinding]): Site integrity findings (WordPress core files that are not WordPress's
            own, a wrong site address, or what the daily intrusion deep check found - malware files, rogue administrators,
            injected content, attacker hooks), open or seen in the last 90 days.
    """

    hits: list[PluginGuardHit]
    holds: list[SitePluginUpdateHold]
    updates: list[PluginUpdateAttempt]
    integrity: list[SiteIntegrityFinding]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hits = []
        for hits_item_data in self.hits:
            hits_item = hits_item_data.to_dict()
            hits.append(hits_item)

        holds = []
        for holds_item_data in self.holds:
            holds_item = holds_item_data.to_dict()
            holds.append(holds_item)

        updates = []
        for updates_item_data in self.updates:
            updates_item = updates_item_data.to_dict()
            updates.append(updates_item)

        integrity = []
        for integrity_item_data in self.integrity:
            integrity_item = integrity_item_data.to_dict()
            integrity.append(integrity_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hits": hits,
                "holds": holds,
                "updates": updates,
                "integrity": integrity,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_guard_hit import PluginGuardHit  # noqa: PLC0415
        from ..models.plugin_update_attempt import PluginUpdateAttempt  # noqa: PLC0415
        from ..models.site_integrity_finding import SiteIntegrityFinding  # noqa: PLC0415
        from ..models.site_plugin_update_hold import SitePluginUpdateHold  # noqa: PLC0415

        d = dict(src_dict)
        hits = []
        _hits = d.pop("hits")
        for hits_item_data in _hits:
            hits_item = PluginGuardHit.from_dict(hits_item_data)

            hits.append(hits_item)

        holds = []
        _holds = d.pop("holds")
        for holds_item_data in _holds:
            holds_item = SitePluginUpdateHold.from_dict(holds_item_data)

            holds.append(holds_item)

        updates = []
        _updates = d.pop("updates")
        for updates_item_data in _updates:
            updates_item = PluginUpdateAttempt.from_dict(updates_item_data)

            updates.append(updates_item)

        integrity = []
        _integrity = d.pop("integrity")
        for integrity_item_data in _integrity:
            integrity_item = SiteIntegrityFinding.from_dict(integrity_item_data)

            integrity.append(integrity_item)

        site_plugin_guard = cls(
            hits=hits,
            holds=holds,
            updates=updates,
            integrity=integrity,
        )

        site_plugin_guard.additional_properties = d
        return site_plugin_guard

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
