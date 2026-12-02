from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EgressServicePolicyUpdate")


@_attrs_define
class EgressServicePolicyUpdate:
    """Upserts the policy row for one service. `route_through_proxy` is REQUIRED and has no default, unlike every other
    field here: a partial body must never be able to change a service's egress routing as a side effect of editing its
    rate limit.

        Attributes:
            route_through_proxy (bool):
            rate_limit_per_min (int):
            pinned_proxy (None | Unset | UUID): The single proxy this service must leave from. OMIT the key to leave the
                current pin untouched; send null to un-pin deliberately. Those are different requests and the engine keeps them
                different — if omitting meant "un-pin", a client editing a rate limit would move a registrar off its allow-
                listed address as a side effect, which is the same hazard `route_through_proxy` is required for.
            burst (int | Unset):  Default: 0.
            enabled (bool | Unset):  Default: True.
            notes (str | Unset):
    """

    route_through_proxy: bool
    rate_limit_per_min: int
    pinned_proxy: None | Unset | UUID = UNSET
    burst: int | Unset = 0
    enabled: bool | Unset = True
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        route_through_proxy = self.route_through_proxy

        rate_limit_per_min = self.rate_limit_per_min

        pinned_proxy: None | str | Unset
        if isinstance(self.pinned_proxy, Unset):
            pinned_proxy = UNSET
        elif isinstance(self.pinned_proxy, UUID):
            pinned_proxy = str(self.pinned_proxy)
        else:
            pinned_proxy = self.pinned_proxy

        burst = self.burst

        enabled = self.enabled

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "route_through_proxy": route_through_proxy,
                "rate_limit_per_min": rate_limit_per_min,
            }
        )
        if pinned_proxy is not UNSET:
            field_dict["pinned_proxy"] = pinned_proxy
        if burst is not UNSET:
            field_dict["burst"] = burst
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        route_through_proxy = d.pop("route_through_proxy")

        rate_limit_per_min = d.pop("rate_limit_per_min")

        def _parse_pinned_proxy(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pinned_proxy_type_0 = UUID(data)

                return pinned_proxy_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        pinned_proxy = _parse_pinned_proxy(d.pop("pinned_proxy", UNSET))

        burst = d.pop("burst", UNSET)

        enabled = d.pop("enabled", UNSET)

        notes = d.pop("notes", UNSET)

        egress_service_policy_update = cls(
            route_through_proxy=route_through_proxy,
            rate_limit_per_min=rate_limit_per_min,
            pinned_proxy=pinned_proxy,
            burst=burst,
            enabled=enabled,
            notes=notes,
        )

        egress_service_policy_update.additional_properties = d
        return egress_service_policy_update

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
