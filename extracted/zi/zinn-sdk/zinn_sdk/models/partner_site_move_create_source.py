from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSiteMoveCreateSource")


@_attrs_define
class PartnerSiteMoveCreateSource:
    """Facts about the source site the post-import fix-ups use.

    Attributes:
        docroot (str | Unset): The site's document root on the source server (e.g. `/var/www/example.com/www`). Absolute
            paths to it in `.user.ini`, `.htaccess`, Wordfence's WAF loader and the database are rewritten to ours.
            Optional: when absent it is detected from the WAF's `auto_prepend_file`.
        hosts (list[str] | Unset): Other hostnames the site was served at on the source (a temporary host, an old
            domain). Every stored form of each (plain, JSON-escaped, URL-encoded, serialised) is rewritten to the move's
            domain, and the move is not `imported` until a crawl of the site finds none of them.
    """

    docroot: str | Unset = UNSET
    hosts: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        docroot = self.docroot

        hosts: list[str] | Unset = UNSET
        if not isinstance(self.hosts, Unset):
            hosts = self.hosts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if docroot is not UNSET:
            field_dict["docroot"] = docroot
        if hosts is not UNSET:
            field_dict["hosts"] = hosts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        docroot = d.pop("docroot", UNSET)

        hosts = cast(list[str], d.pop("hosts", UNSET))

        partner_site_move_create_source = cls(
            docroot=docroot,
            hosts=hosts,
        )

        partner_site_move_create_source.additional_properties = d
        return partner_site_move_create_source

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
