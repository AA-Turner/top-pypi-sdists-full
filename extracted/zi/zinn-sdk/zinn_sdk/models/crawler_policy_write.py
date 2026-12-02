from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CrawlerPolicyWrite")


@_attrs_define
class CrawlerPolicyWrite:
    """
    Attributes:
        blocked (list[str]): Crawler keys to block (from the catalog's `available_crawlers`). An unknown key is a 422; a
            search engine has no key and can never be blocked. Example: ['ahrefs', 'semrush'].
        robots_txt (bool | Unset):  Default: True.
        ip_deny (bool | Unset):  Default: False.
    """

    blocked: list[str]
    robots_txt: bool | Unset = True
    ip_deny: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        blocked = self.blocked

        robots_txt = self.robots_txt

        ip_deny = self.ip_deny

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "blocked": blocked,
            }
        )
        if robots_txt is not UNSET:
            field_dict["robots_txt"] = robots_txt
        if ip_deny is not UNSET:
            field_dict["ip_deny"] = ip_deny

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blocked = cast(list[str], d.pop("blocked"))

        robots_txt = d.pop("robots_txt", UNSET)

        ip_deny = d.pop("ip_deny", UNSET)

        crawler_policy_write = cls(
            blocked=blocked,
            robots_txt=robots_txt,
            ip_deny=ip_deny,
        )

        crawler_policy_write.additional_properties = d
        return crawler_policy_write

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
