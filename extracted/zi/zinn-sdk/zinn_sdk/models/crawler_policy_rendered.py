from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CrawlerPolicyRendered")


@_attrs_define
class CrawlerPolicyRendered:
    """The rendered rule artifacts for the worker / Zinn® plugin to write.

    Attributes:
        robots_txt (str | Unset):
        apache (str | Unset):
        nginx (str | Unset):
    """

    robots_txt: str | Unset = UNSET
    apache: str | Unset = UNSET
    nginx: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        robots_txt = self.robots_txt

        apache = self.apache

        nginx = self.nginx

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if robots_txt is not UNSET:
            field_dict["robots_txt"] = robots_txt
        if apache is not UNSET:
            field_dict["apache"] = apache
        if nginx is not UNSET:
            field_dict["nginx"] = nginx

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        robots_txt = d.pop("robots_txt", UNSET)

        apache = d.pop("apache", UNSET)

        nginx = d.pop("nginx", UNSET)

        crawler_policy_rendered = cls(
            robots_txt=robots_txt,
            apache=apache,
            nginx=nginx,
        )

        crawler_policy_rendered.additional_properties = d
        return crawler_policy_rendered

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
