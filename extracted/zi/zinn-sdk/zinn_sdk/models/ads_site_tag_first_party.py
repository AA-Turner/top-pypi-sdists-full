from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_site_tag_first_party_status import AdsSiteTagFirstPartyStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsSiteTagFirstParty")


@_attrs_define
class AdsSiteTagFirstParty:
    """
    Attributes:
        status (AdsSiteTagFirstPartyStatus):
        path (str): The path on the site host: /ztag.
        route_pattern (str):
        snippet (str):
        provider (str | Unset):
        zone_name (str | Unset):
        script_name (str | Unset):
        last_error (str | Unset): An error code: tokenRejected, permissionMissing, zoneNotFound, rateLimited,
            unavailable, unexpected or routeMissing; empty when ok.
        token_hint (str | Unset): The token's last four characters, never the token.
        checked_at (datetime.datetime | None | Unset):
    """

    status: AdsSiteTagFirstPartyStatus
    path: str
    route_pattern: str
    snippet: str
    provider: str | Unset = UNSET
    zone_name: str | Unset = UNSET
    script_name: str | Unset = UNSET
    last_error: str | Unset = UNSET
    token_hint: str | Unset = UNSET
    checked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        path = self.path

        route_pattern = self.route_pattern

        snippet = self.snippet

        provider = self.provider

        zone_name = self.zone_name

        script_name = self.script_name

        last_error = self.last_error

        token_hint = self.token_hint

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "path": path,
                "route_pattern": route_pattern,
                "snippet": snippet,
            }
        )
        if provider is not UNSET:
            field_dict["provider"] = provider
        if zone_name is not UNSET:
            field_dict["zone_name"] = zone_name
        if script_name is not UNSET:
            field_dict["script_name"] = script_name
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if token_hint is not UNSET:
            field_dict["token_hint"] = token_hint
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = AdsSiteTagFirstPartyStatus(d.pop("status"))

        path = d.pop("path")

        route_pattern = d.pop("route_pattern")

        snippet = d.pop("snippet")

        provider = d.pop("provider", UNSET)

        zone_name = d.pop("zone_name", UNSET)

        script_name = d.pop("script_name", UNSET)

        last_error = d.pop("last_error", UNSET)

        token_hint = d.pop("token_hint", UNSET)

        def _parse_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        checked_at = _parse_checked_at(d.pop("checked_at", UNSET))

        ads_site_tag_first_party = cls(
            status=status,
            path=path,
            route_pattern=route_pattern,
            snippet=snippet,
            provider=provider,
            zone_name=zone_name,
            script_name=script_name,
            last_error=last_error,
            token_hint=token_hint,
            checked_at=checked_at,
        )

        ads_site_tag_first_party.additional_properties = d
        return ads_site_tag_first_party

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
