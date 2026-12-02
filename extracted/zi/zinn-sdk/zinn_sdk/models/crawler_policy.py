from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CrawlerPolicy")


@_attrs_define
class CrawlerPolicy:
    """
    Attributes:
        blocked (list[str]): The blocked SEO-crawler keys (never a search engine). Example: ['ahrefs', 'semrush'].
        robots_txt (bool): Whether a robots.txt Disallow is also published for the blocked crawlers.
        ip_deny (bool): Whether the optional known-IP/ASN deny tier is enabled.
        is_override (bool): True if these are a stored override; false if the computed line default.
        is_pbn_line (bool): Whether the site is on the PBN (footprint) line.
    """

    blocked: list[str]
    robots_txt: bool
    ip_deny: bool
    is_override: bool
    is_pbn_line: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        blocked = self.blocked

        robots_txt = self.robots_txt

        ip_deny = self.ip_deny

        is_override = self.is_override

        is_pbn_line = self.is_pbn_line

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "blocked": blocked,
                "robots_txt": robots_txt,
                "ip_deny": ip_deny,
                "is_override": is_override,
                "is_pbn_line": is_pbn_line,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blocked = cast(list[str], d.pop("blocked"))

        robots_txt = d.pop("robots_txt")

        ip_deny = d.pop("ip_deny")

        is_override = d.pop("is_override")

        is_pbn_line = d.pop("is_pbn_line")

        crawler_policy = cls(
            blocked=blocked,
            robots_txt=robots_txt,
            ip_deny=ip_deny,
            is_override=is_override,
            is_pbn_line=is_pbn_line,
        )

        crawler_policy.additional_properties = d
        return crawler_policy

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
