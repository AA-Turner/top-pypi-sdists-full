from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteFirewallFlood")


@_attrs_define
class SiteFirewallFlood:
    """
    Attributes:
        started_at (datetime.datetime):
        hold_until (datetime.datetime): Never lifted before this.
        lifted_at (datetime.datetime | None):
        peak_rps (float): Highest requests per second seen.
        edge_challenge (bool): Cloudflare Under Attack was switched on.
        origin_challenge (bool): The server's visitor check was switched on.
    """

    started_at: datetime.datetime
    hold_until: datetime.datetime
    lifted_at: datetime.datetime | None
    peak_rps: float
    edge_challenge: bool
    origin_challenge: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        started_at = self.started_at.isoformat()

        hold_until = self.hold_until.isoformat()

        lifted_at: None | str
        if isinstance(self.lifted_at, datetime.datetime):
            lifted_at = self.lifted_at.isoformat()
        else:
            lifted_at = self.lifted_at

        peak_rps = self.peak_rps

        edge_challenge = self.edge_challenge

        origin_challenge = self.origin_challenge

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "started_at": started_at,
                "hold_until": hold_until,
                "lifted_at": lifted_at,
                "peak_rps": peak_rps,
                "edge_challenge": edge_challenge,
                "origin_challenge": origin_challenge,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        hold_until = datetime.datetime.fromisoformat(d.pop("hold_until"))

        def _parse_lifted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                lifted_at_type_0 = datetime.datetime.fromisoformat(data)

                return lifted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        lifted_at = _parse_lifted_at(d.pop("lifted_at"))

        peak_rps = d.pop("peak_rps")

        edge_challenge = d.pop("edge_challenge")

        origin_challenge = d.pop("origin_challenge")

        site_firewall_flood = cls(
            started_at=started_at,
            hold_until=hold_until,
            lifted_at=lifted_at,
            peak_rps=peak_rps,
            edge_challenge=edge_challenge,
            origin_challenge=origin_challenge,
        )

        site_firewall_flood.additional_properties = d
        return site_firewall_flood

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
