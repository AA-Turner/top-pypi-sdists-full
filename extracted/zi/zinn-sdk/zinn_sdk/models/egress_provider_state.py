from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.egress_provider_state_state import EgressProviderStateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="EgressProviderState")


@_attrs_define
class EgressProviderState:
    """One registered proxy provider's sync state, plan allowance and pool counts. A provider that has never synced reads
    `state: never`; an allowance the provider has not reported reads `-1` (replacements) or null (bandwidth).

        Attributes:
            provider (str):
            state (EgressProviderStateState):
            proxies_total (int):
            proxies_usable (int):
            last_error (str | Unset):
            last_attempt_at (datetime.datetime | None | Unset):
            last_success_at (datetime.datetime | None | Unset):
            proxies_listed (int | Unset):
            replacements_total (int | Unset):
            replacements_used (int | Unset):
            replacements_available (int | Unset):
            replacements_requested (int | Unset):
            last_replacement_at (datetime.datetime | None | Unset):
            last_replacement_state (str | Unset):
            bandwidth_limit_bytes (int | None | Unset):
            bandwidth_used_bytes (int | None | Unset):
    """

    provider: str
    state: EgressProviderStateState
    proxies_total: int
    proxies_usable: int
    last_error: str | Unset = UNSET
    last_attempt_at: datetime.datetime | None | Unset = UNSET
    last_success_at: datetime.datetime | None | Unset = UNSET
    proxies_listed: int | Unset = UNSET
    replacements_total: int | Unset = UNSET
    replacements_used: int | Unset = UNSET
    replacements_available: int | Unset = UNSET
    replacements_requested: int | Unset = UNSET
    last_replacement_at: datetime.datetime | None | Unset = UNSET
    last_replacement_state: str | Unset = UNSET
    bandwidth_limit_bytes: int | None | Unset = UNSET
    bandwidth_used_bytes: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        state = self.state.value

        proxies_total = self.proxies_total

        proxies_usable = self.proxies_usable

        last_error = self.last_error

        last_attempt_at: None | str | Unset
        if isinstance(self.last_attempt_at, Unset):
            last_attempt_at = UNSET
        elif isinstance(self.last_attempt_at, datetime.datetime):
            last_attempt_at = self.last_attempt_at.isoformat()
        else:
            last_attempt_at = self.last_attempt_at

        last_success_at: None | str | Unset
        if isinstance(self.last_success_at, Unset):
            last_success_at = UNSET
        elif isinstance(self.last_success_at, datetime.datetime):
            last_success_at = self.last_success_at.isoformat()
        else:
            last_success_at = self.last_success_at

        proxies_listed = self.proxies_listed

        replacements_total = self.replacements_total

        replacements_used = self.replacements_used

        replacements_available = self.replacements_available

        replacements_requested = self.replacements_requested

        last_replacement_at: None | str | Unset
        if isinstance(self.last_replacement_at, Unset):
            last_replacement_at = UNSET
        elif isinstance(self.last_replacement_at, datetime.datetime):
            last_replacement_at = self.last_replacement_at.isoformat()
        else:
            last_replacement_at = self.last_replacement_at

        last_replacement_state = self.last_replacement_state

        bandwidth_limit_bytes: int | None | Unset
        if isinstance(self.bandwidth_limit_bytes, Unset):
            bandwidth_limit_bytes = UNSET
        else:
            bandwidth_limit_bytes = self.bandwidth_limit_bytes

        bandwidth_used_bytes: int | None | Unset
        if isinstance(self.bandwidth_used_bytes, Unset):
            bandwidth_used_bytes = UNSET
        else:
            bandwidth_used_bytes = self.bandwidth_used_bytes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "state": state,
                "proxies_total": proxies_total,
                "proxies_usable": proxies_usable,
            }
        )
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if last_attempt_at is not UNSET:
            field_dict["last_attempt_at"] = last_attempt_at
        if last_success_at is not UNSET:
            field_dict["last_success_at"] = last_success_at
        if proxies_listed is not UNSET:
            field_dict["proxies_listed"] = proxies_listed
        if replacements_total is not UNSET:
            field_dict["replacements_total"] = replacements_total
        if replacements_used is not UNSET:
            field_dict["replacements_used"] = replacements_used
        if replacements_available is not UNSET:
            field_dict["replacements_available"] = replacements_available
        if replacements_requested is not UNSET:
            field_dict["replacements_requested"] = replacements_requested
        if last_replacement_at is not UNSET:
            field_dict["last_replacement_at"] = last_replacement_at
        if last_replacement_state is not UNSET:
            field_dict["last_replacement_state"] = last_replacement_state
        if bandwidth_limit_bytes is not UNSET:
            field_dict["bandwidth_limit_bytes"] = bandwidth_limit_bytes
        if bandwidth_used_bytes is not UNSET:
            field_dict["bandwidth_used_bytes"] = bandwidth_used_bytes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        state = EgressProviderStateState(d.pop("state"))

        proxies_total = d.pop("proxies_total")

        proxies_usable = d.pop("proxies_usable")

        last_error = d.pop("last_error", UNSET)

        def _parse_last_attempt_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempt_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempt_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_attempt_at = _parse_last_attempt_at(d.pop("last_attempt_at", UNSET))

        def _parse_last_success_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_success_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_success_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_success_at = _parse_last_success_at(d.pop("last_success_at", UNSET))

        proxies_listed = d.pop("proxies_listed", UNSET)

        replacements_total = d.pop("replacements_total", UNSET)

        replacements_used = d.pop("replacements_used", UNSET)

        replacements_available = d.pop("replacements_available", UNSET)

        replacements_requested = d.pop("replacements_requested", UNSET)

        def _parse_last_replacement_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_replacement_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_replacement_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_replacement_at = _parse_last_replacement_at(d.pop("last_replacement_at", UNSET))

        last_replacement_state = d.pop("last_replacement_state", UNSET)

        def _parse_bandwidth_limit_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        bandwidth_limit_bytes = _parse_bandwidth_limit_bytes(d.pop("bandwidth_limit_bytes", UNSET))

        def _parse_bandwidth_used_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        bandwidth_used_bytes = _parse_bandwidth_used_bytes(d.pop("bandwidth_used_bytes", UNSET))

        egress_provider_state = cls(
            provider=provider,
            state=state,
            proxies_total=proxies_total,
            proxies_usable=proxies_usable,
            last_error=last_error,
            last_attempt_at=last_attempt_at,
            last_success_at=last_success_at,
            proxies_listed=proxies_listed,
            replacements_total=replacements_total,
            replacements_used=replacements_used,
            replacements_available=replacements_available,
            replacements_requested=replacements_requested,
            last_replacement_at=last_replacement_at,
            last_replacement_state=last_replacement_state,
            bandwidth_limit_bytes=bandwidth_limit_bytes,
            bandwidth_used_bytes=bandwidth_used_bytes,
        )

        egress_provider_state.additional_properties = d
        return egress_provider_state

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
