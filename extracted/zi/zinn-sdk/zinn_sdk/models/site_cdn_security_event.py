from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteCdnSecurityEvent")


@_attrs_define
class SiteCdnSecurityEvent:
    """
    Attributes:
        at (str): ISO 8601 time the edge acted.
        action (str):  Example: block.
        feature (str):  Example: firewallCustom.
        ip (str):  Example: 203.0.113.7.
        country (str):  Example: GB.
        method (str):  Example: POST.
        path (str):  Example: /wp-login.php.
        rule (str):
    """

    at: str
    action: str
    feature: str
    ip: str
    country: str
    method: str
    path: str
    rule: str

    def to_dict(self) -> dict[str, Any]:
        at = self.at

        action = self.action

        feature = self.feature

        ip = self.ip

        country = self.country

        method = self.method

        path = self.path

        rule = self.rule

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "at": at,
                "action": action,
                "feature": feature,
                "ip": ip,
                "country": country,
                "method": method,
                "path": path,
                "rule": rule,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = d.pop("at")

        action = d.pop("action")

        feature = d.pop("feature")

        ip = d.pop("ip")

        country = d.pop("country")

        method = d.pop("method")

        path = d.pop("path")

        rule = d.pop("rule")

        site_cdn_security_event = cls(
            at=at,
            action=action,
            feature=feature,
            ip=ip,
            country=country,
            method=method,
            path=path,
            rule=rule,
        )

        return site_cdn_security_event
