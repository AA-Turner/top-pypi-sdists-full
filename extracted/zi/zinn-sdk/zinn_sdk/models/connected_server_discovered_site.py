from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.connected_server_discovered_site_app import ConnectedServerDiscoveredSiteApp
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectedServerDiscoveredSite")


@_attrs_define
class ConnectedServerDiscoveredSite:
    """
    Attributes:
        domain (str):
        docroot (str):
        web_server (str): nginx, apache, litespeed, or empty.
        app (ConnectedServerDiscoveredSiteApp):
        imported (bool): Already added to the dashboard.
        site_id (None | str | Unset): The dashboard site when imported.
    """

    domain: str
    docroot: str
    web_server: str
    app: ConnectedServerDiscoveredSiteApp
    imported: bool
    site_id: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        docroot = self.docroot

        web_server = self.web_server

        app = self.app.value

        imported = self.imported

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        else:
            site_id = self.site_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "domain": domain,
                "docroot": docroot,
                "web_server": web_server,
                "app": app,
                "imported": imported,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        docroot = d.pop("docroot")

        web_server = d.pop("web_server")

        app = ConnectedServerDiscoveredSiteApp(d.pop("app"))

        imported = d.pop("imported")

        def _parse_site_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        connected_server_discovered_site = cls(
            domain=domain,
            docroot=docroot,
            web_server=web_server,
            app=app,
            imported=imported,
            site_id=site_id,
        )

        return connected_server_discovered_site
