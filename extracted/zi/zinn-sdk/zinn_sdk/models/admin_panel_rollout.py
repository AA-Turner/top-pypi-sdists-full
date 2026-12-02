from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_panel_rollout_locales_item import AdminPanelRolloutLocalesItem
    from ..models.admin_panel_rollout_versions_item import AdminPanelRolloutVersionsItem


T = TypeVar("T", bound="AdminPanelRollout")


@_attrs_define
class AdminPanelRollout:
    """How far the must-use plugin has actually reached, **counted from sites that asked us** rather than from what we
    published.

        Attributes:
            sites_seen (int): Sites that have ever fetched a panel — "has run the plugin".
            seen_last_24h (int): Sites that fetched one in the last day — "is running it now". ⛔ Reported beside the total
                rather than instead of it: a site whose customer has not opened wp-admin for a month is absent from this and is
                perfectly healthy.
            versions (list[AdminPanelRolloutVersionsItem]): How many sites report each plugin version. This is the rollout
                curve.
            locales (list[AdminPanelRolloutLocalesItem]): How many sites render in each language — what says whether the 57
                translations are reaching anybody rather than merely existing.
    """

    sites_seen: int
    seen_last_24h: int
    versions: list[AdminPanelRolloutVersionsItem]
    locales: list[AdminPanelRolloutLocalesItem]

    def to_dict(self) -> dict[str, Any]:
        sites_seen = self.sites_seen

        seen_last_24h = self.seen_last_24h

        versions = []
        for versions_item_data in self.versions:
            versions_item = versions_item_data.to_dict()
            versions.append(versions_item)

        locales = []
        for locales_item_data in self.locales:
            locales_item = locales_item_data.to_dict()
            locales.append(locales_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "sites_seen": sites_seen,
                "seen_last_24h": seen_last_24h,
                "versions": versions,
                "locales": locales,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_panel_rollout_locales_item import AdminPanelRolloutLocalesItem  # noqa: PLC0415
        from ..models.admin_panel_rollout_versions_item import AdminPanelRolloutVersionsItem  # noqa: PLC0415

        d = dict(src_dict)
        sites_seen = d.pop("sites_seen")

        seen_last_24h = d.pop("seen_last_24h")

        versions = []
        _versions = d.pop("versions")
        for versions_item_data in _versions:
            versions_item = AdminPanelRolloutVersionsItem.from_dict(versions_item_data)

            versions.append(versions_item)

        locales = []
        _locales = d.pop("locales")
        for locales_item_data in _locales:
            locales_item = AdminPanelRolloutLocalesItem.from_dict(locales_item_data)

            locales.append(locales_item)

        admin_panel_rollout = cls(
            sites_seen=sites_seen,
            seen_last_24h=seen_last_24h,
            versions=versions,
            locales=locales,
        )

        return admin_panel_rollout
