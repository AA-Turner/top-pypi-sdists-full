from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_site_guard_hold_reason import AdsSiteGuardHoldReason
from ..models.ads_site_guard_state import AdsSiteGuardState

if TYPE_CHECKING:
    from ..models.ads_site_guard_held_item import AdsSiteGuardHeldItem
    from ..models.ads_site_guard_last_result import AdsSiteGuardLastResult
    from ..models.ads_site_guard_monitor import AdsSiteGuardMonitor


T = TypeVar("T", bound="AdsSiteGuard")


@_attrs_define
class AdsSiteGuard:
    """za-N1 (docs/1006 §91): an uptime monitor guarding an ad account. `state` is `watching` (nothing held) or `holding`
    (campaigns paused by the guard, listed in `held`).

        Attributes:
            id (UUID):
            connection_id (UUID):
            monitor (AdsSiteGuardMonitor): One of the org's own uptime monitors (za-N1).
            campaign_ids (list[str]):
            enabled (bool):
            auto (bool): za-207: made by the platform for a site we host (hosting-aware ads, default on). Its scope is the
                campaigns whose ads' final URL lands on the site. Deleting one switches it off instead (it would be made again
                at the next outage).
            hold_reason (AdsSiteGuardHoldReason): za-207 — why the current hold began.
            state (AdsSiteGuardState):
            held_at (datetime.datetime | None):
            released_at (datetime.datetime | None):
            held (list[AdsSiteGuardHeldItem]):
            last_result (AdsSiteGuardLastResult): The last sync: `at`, `direction` (`pause` · `resume`), `paused` /
                `resumed` counts, `refused` (`[{campaign_id, code}]`) and `reason` when it was skipped.
            created_at (datetime.datetime):
    """

    id: UUID
    connection_id: UUID
    monitor: AdsSiteGuardMonitor
    campaign_ids: list[str]
    enabled: bool
    auto: bool
    hold_reason: AdsSiteGuardHoldReason
    state: AdsSiteGuardState
    held_at: datetime.datetime | None
    released_at: datetime.datetime | None
    held: list[AdsSiteGuardHeldItem]
    last_result: AdsSiteGuardLastResult
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        monitor = self.monitor.to_dict()

        campaign_ids = self.campaign_ids

        enabled = self.enabled

        auto = self.auto

        hold_reason = self.hold_reason.value

        state = self.state.value

        held_at: None | str
        if isinstance(self.held_at, datetime.datetime):
            held_at = self.held_at.isoformat()
        else:
            held_at = self.held_at

        released_at: None | str
        if isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        held = []
        for held_item_data in self.held:
            held_item = held_item_data.to_dict()
            held.append(held_item)

        last_result = self.last_result.to_dict()

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "monitor": monitor,
                "campaign_ids": campaign_ids,
                "enabled": enabled,
                "auto": auto,
                "hold_reason": hold_reason,
                "state": state,
                "held_at": held_at,
                "released_at": released_at,
                "held": held,
                "last_result": last_result,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_site_guard_held_item import AdsSiteGuardHeldItem  # noqa: PLC0415
        from ..models.ads_site_guard_last_result import AdsSiteGuardLastResult  # noqa: PLC0415
        from ..models.ads_site_guard_monitor import AdsSiteGuardMonitor  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        monitor = AdsSiteGuardMonitor.from_dict(d.pop("monitor"))

        campaign_ids = cast(list[str], d.pop("campaign_ids"))

        enabled = d.pop("enabled")

        auto = d.pop("auto")

        hold_reason = AdsSiteGuardHoldReason(d.pop("hold_reason"))

        state = AdsSiteGuardState(d.pop("state"))

        def _parse_held_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                held_at_type_0 = datetime.datetime.fromisoformat(data)

                return held_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        held_at = _parse_held_at(d.pop("held_at"))

        def _parse_released_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        released_at = _parse_released_at(d.pop("released_at"))

        held = []
        _held = d.pop("held")
        for held_item_data in _held:
            held_item = AdsSiteGuardHeldItem.from_dict(held_item_data)

            held.append(held_item)

        last_result = AdsSiteGuardLastResult.from_dict(d.pop("last_result"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        ads_site_guard = cls(
            id=id,
            connection_id=connection_id,
            monitor=monitor,
            campaign_ids=campaign_ids,
            enabled=enabled,
            auto=auto,
            hold_reason=hold_reason,
            state=state,
            held_at=held_at,
            released_at=released_at,
            held=held,
            last_result=last_result,
            created_at=created_at,
        )

        ads_site_guard.additional_properties = d
        return ads_site_guard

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
