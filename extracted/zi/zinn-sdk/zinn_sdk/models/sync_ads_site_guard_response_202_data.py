from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_site_guard import AdsSiteGuard


T = TypeVar("T", bound="SyncAdsSiteGuardResponse202Data")


@_attrs_define
class SyncAdsSiteGuardResponse202Data:
    """
    Attributes:
        started (bool):
        guard (AdsSiteGuard): za-N1 (docs/1006 §91): an uptime monitor guarding an ad account. `state` is `watching`
            (nothing held) or `holding` (campaigns paused by the guard, listed in `held`).
    """

    started: bool
    guard: AdsSiteGuard
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        started = self.started

        guard = self.guard.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "started": started,
                "guard": guard,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_site_guard import AdsSiteGuard  # noqa: PLC0415

        d = dict(src_dict)
        started = d.pop("started")

        guard = AdsSiteGuard.from_dict(d.pop("guard"))

        sync_ads_site_guard_response_202_data = cls(
            started=started,
            guard=guard,
        )

        sync_ads_site_guard_response_202_data.additional_properties = d
        return sync_ads_site_guard_response_202_data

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
