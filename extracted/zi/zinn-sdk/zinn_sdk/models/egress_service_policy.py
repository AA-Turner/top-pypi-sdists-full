from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EgressServicePolicy")


@_attrs_define
class EgressServicePolicy:
    """How one upstream service egresses: which of the THREE exits it takes — a pinned single address, the rotating proxy
    pool, or a direct call from the node — and the outbound rate limit we enforce for it.
    The list returns an entry for EVERY service the platform calls, including those with no stored row — a screen
    showing only the configured ones reads as "these are the ones that route", which is how `llm` sat proxied and
    unnoticed until it took the pool down. An entry with `id: null` has never been saved and is showing the platform's
    registered default; PUT it to store one.

        Attributes:
            rate_limited_recent (int): Upstream 429s counted for this service over the last 24 hours. Read-only; drives the
                "lower the limit or add proxies" affordance in admin.
            service (str):
            route_through_proxy (bool): Whether this service's traffic leaves through the egress proxy pool. False means the
                vendor is called directly — no proxy, no pool health write, no event. Turn it on only for vendors that rate-
                limit or block by SOURCE IP; it is wrong for one we reach as an authenticated account (AI goes through
                Cloudflare AI Gateway, and routing it through the pool marked all fifty proxies dead on 2026-07-31).
            requires_static_source (bool): Whether this service's UPSTREAM allow-lists a source address, derived from the
                platform registry rather than stored. It is a fact about the vendor, not about our configuration: true here does
                NOT mean a pin is set. True with `pinned_proxy` null means this service is currently calling out from whichever
                node its pod is on, and the vendor will refuse it as soon as that pod moves.
            rate_limit_per_min (int): 0 means no cap.
            burst (int):
            enabled (bool): Whether the rate limit is enforced. This governs the THROTTLE only — a service with it off still
                routes through the pool. Use route_through_proxy for that.
            id (None | Unset | UUID): Null when no policy row is stored yet and this is the registered default.
            pinned_proxy (None | Unset | UUID): The ONE egress proxy this service must leave from, or null when it is not
                pinned. A pin outranks `route_through_proxy`: it means "this address and nothing else", which a pool of fifty
                cannot satisfy.
                Set it for a vendor that allow-lists a SOURCE ADDRESS rather than only checking a key — Namecheap refuses any
                call whose `ClientIp` is not on the list attached to the customer's key, and a NameSilo key can carry the same
                restriction. Neither of the other exits can serve them: the pool rotates by design, and a direct call leaves
                from whichever Kubernetes node the pod is on, which changes when it is rescheduled.
                When it is set and that proxy is disabled or missing, the call is REFUSED. It does not fall back to the pool or
                to a direct call, because every other address is one the vendor will reject — and falling back would do so
                intermittently, which works when the customer tests it and fails later.
            pinned_proxy_label (None | str | Unset): The pinned proxy's operator label, so a console can name it without a
                second request.
            notes (str | Unset):
            created_at (datetime.datetime | None | Unset):
            updated_at (datetime.datetime | None | Unset):
    """

    rate_limited_recent: int
    service: str
    route_through_proxy: bool
    requires_static_source: bool
    rate_limit_per_min: int
    burst: int
    enabled: bool
    id: None | Unset | UUID = UNSET
    pinned_proxy: None | Unset | UUID = UNSET
    pinned_proxy_label: None | str | Unset = UNSET
    notes: str | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rate_limited_recent = self.rate_limited_recent

        service = self.service

        route_through_proxy = self.route_through_proxy

        requires_static_source = self.requires_static_source

        rate_limit_per_min = self.rate_limit_per_min

        burst = self.burst

        enabled = self.enabled

        id: None | str | Unset
        if isinstance(self.id, Unset):
            id = UNSET
        elif isinstance(self.id, UUID):
            id = str(self.id)
        else:
            id = self.id

        pinned_proxy: None | str | Unset
        if isinstance(self.pinned_proxy, Unset):
            pinned_proxy = UNSET
        elif isinstance(self.pinned_proxy, UUID):
            pinned_proxy = str(self.pinned_proxy)
        else:
            pinned_proxy = self.pinned_proxy

        pinned_proxy_label: None | str | Unset
        if isinstance(self.pinned_proxy_label, Unset):
            pinned_proxy_label = UNSET
        else:
            pinned_proxy_label = self.pinned_proxy_label

        notes = self.notes

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rate_limited_recent": rate_limited_recent,
                "service": service,
                "route_through_proxy": route_through_proxy,
                "requires_static_source": requires_static_source,
                "rate_limit_per_min": rate_limit_per_min,
                "burst": burst,
                "enabled": enabled,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if pinned_proxy is not UNSET:
            field_dict["pinned_proxy"] = pinned_proxy
        if pinned_proxy_label is not UNSET:
            field_dict["pinned_proxy_label"] = pinned_proxy_label
        if notes is not UNSET:
            field_dict["notes"] = notes
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rate_limited_recent = d.pop("rate_limited_recent")

        service = d.pop("service")

        route_through_proxy = d.pop("route_through_proxy")

        requires_static_source = d.pop("requires_static_source")

        rate_limit_per_min = d.pop("rate_limit_per_min")

        burst = d.pop("burst")

        enabled = d.pop("enabled")

        def _parse_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                id_type_0 = UUID(data)

                return id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        id = _parse_id(d.pop("id", UNSET))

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

        def _parse_pinned_proxy_label(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        pinned_proxy_label = _parse_pinned_proxy_label(d.pop("pinned_proxy_label", UNSET))

        notes = d.pop("notes", UNSET)

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        egress_service_policy = cls(
            rate_limited_recent=rate_limited_recent,
            service=service,
            route_through_proxy=route_through_proxy,
            requires_static_source=requires_static_source,
            rate_limit_per_min=rate_limit_per_min,
            burst=burst,
            enabled=enabled,
            id=id,
            pinned_proxy=pinned_proxy,
            pinned_proxy_label=pinned_proxy_label,
            notes=notes,
            created_at=created_at,
            updated_at=updated_at,
        )

        egress_service_policy.additional_properties = d
        return egress_service_policy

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
