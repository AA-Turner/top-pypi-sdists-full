from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectedServerExistingSitesItem")


@_attrs_define
class ConnectedServerExistingSitesItem:
    """
    Attributes:
        domain (str | Unset):
        docroot (str | Unset):
        web_server (str | Unset):
        app (str | Unset):
    """

    domain: str | Unset = UNSET
    docroot: str | Unset = UNSET
    web_server: str | Unset = UNSET
    app: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        docroot = self.docroot

        web_server = self.web_server

        app = self.app

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if domain is not UNSET:
            field_dict["domain"] = domain
        if docroot is not UNSET:
            field_dict["docroot"] = docroot
        if web_server is not UNSET:
            field_dict["web_server"] = web_server
        if app is not UNSET:
            field_dict["app"] = app

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain", UNSET)

        docroot = d.pop("docroot", UNSET)

        web_server = d.pop("web_server", UNSET)

        app = d.pop("app", UNSET)

        connected_server_existing_sites_item = cls(
            domain=domain,
            docroot=docroot,
            web_server=web_server,
            app=app,
        )

        connected_server_existing_sites_item.additional_properties = d
        return connected_server_existing_sites_item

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
