from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.upstream_component_state_state import UpstreamComponentStateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpstreamComponentState")


@_attrs_define
class UpstreamComponentState:
    """
    Attributes:
        component (str): The public board row (`up-hosting`, `up-email`, `up-cdn`, `up-compute`).
        state (UpstreamComponentStateState): ⛔ `unknown` means we could not read their page, and is deliberately **not**
            treated as healthy: a stale green is the one answer a status board must never give.
        checked_at (datetime.datetime): ⭐ The load-bearing field. A reading that stops advancing means the sweep has
            stopped and the whole board is frozen at its last value.
        headline (str | Unset): ⛔ **STAFF-ONLY.** The supplier's own wording ("Minor Service Outage"). The public board
            renders a row's colour, never a supplier's sentence.
        provider (str | Unset): ⛔ **STAFF-ONLY.** Which adapter produced this reading.
    """

    component: str
    state: UpstreamComponentStateState
    checked_at: datetime.datetime
    headline: str | Unset = UNSET
    provider: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        component = self.component

        state = self.state.value

        checked_at = self.checked_at.isoformat()

        headline = self.headline

        provider = self.provider

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "component": component,
                "state": state,
                "checked_at": checked_at,
            }
        )
        if headline is not UNSET:
            field_dict["headline"] = headline
        if provider is not UNSET:
            field_dict["provider"] = provider

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component = d.pop("component")

        state = UpstreamComponentStateState(d.pop("state"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        headline = d.pop("headline", UNSET)

        provider = d.pop("provider", UNSET)

        upstream_component_state = cls(
            component=component,
            state=state,
            checked_at=checked_at,
            headline=headline,
            provider=provider,
        )

        upstream_component_state.additional_properties = d
        return upstream_component_state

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
