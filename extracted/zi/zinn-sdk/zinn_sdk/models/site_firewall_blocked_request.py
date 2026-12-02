from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteFirewallBlockedRequest")


@_attrs_define
class SiteFirewallBlockedRequest:
    """
    Attributes:
        at (datetime.datetime):
        address (str):
        method (str):
        path (str):
        status (int):
        user_agent (str):
        reason (str):
    """

    at: datetime.datetime
    address: str
    method: str
    path: str
    status: int
    user_agent: str
    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        address = self.address

        method = self.method

        path = self.path

        status = self.status

        user_agent = self.user_agent

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "address": address,
                "method": method,
                "path": path,
                "status": status,
                "user_agent": user_agent,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        address = d.pop("address")

        method = d.pop("method")

        path = d.pop("path")

        status = d.pop("status")

        user_agent = d.pop("user_agent")

        reason = d.pop("reason")

        site_firewall_blocked_request = cls(
            at=at,
            address=address,
            method=method,
            path=path,
            status=status,
            user_agent=user_agent,
            reason=reason,
        )

        site_firewall_blocked_request.additional_properties = d
        return site_firewall_blocked_request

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
