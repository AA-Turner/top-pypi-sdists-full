from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_server_kind import SiteServerKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteServer")


@_attrs_define
class SiteServer:
    """Which server the site runs on (D43). `kind` decides how to label it: `fleet` — our shared server, labelled from
    `region` + `number` ("Helsinki server 1"); `own` — the customer's own server, `name` is the label they gave it;
    `panel` — the customer's connected control panel, `name` is its label (or host); `edge` — our static edge network;
    `external` — hosted elsewhere and only watched; `unplaced` — not placed on a server yet; `managed` — managed hosting
    described by `deploy_target`. `key` is the value for `listSites?server=`.

        Attributes:
            key (str):  Example: fleet:hel1-1.
            kind (SiteServerKind):
            name (str): The customer's own label for an `own` or `panel` server; empty otherwise.
            region (str): The fleet server's region code; empty for every other kind. Example: hel1.
            number (int | None): The fleet server's number within its region — its position among the region's servers in
                creation order, retired ones included, so it never changes. Null for every other kind.
            deploy_target (str): The site's deploy target, for labelling a `managed` server.
            hostname (str | Unset): Staff responses only (`AdminSiteRow`, Customer 360) — the box's hostname.
    """

    key: str
    kind: SiteServerKind
    name: str
    region: str
    number: int | None
    deploy_target: str
    hostname: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        kind = self.kind.value

        name = self.name

        region = self.region

        number: int | None
        number = self.number

        deploy_target = self.deploy_target

        hostname = self.hostname

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "kind": kind,
                "name": name,
                "region": region,
                "number": number,
                "deploy_target": deploy_target,
            }
        )
        if hostname is not UNSET:
            field_dict["hostname"] = hostname

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        kind = SiteServerKind(d.pop("kind"))

        name = d.pop("name")

        region = d.pop("region")

        def _parse_number(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        number = _parse_number(d.pop("number"))

        deploy_target = d.pop("deploy_target")

        hostname = d.pop("hostname", UNSET)

        site_server = cls(
            key=key,
            kind=kind,
            name=name,
            region=region,
            number=number,
            deploy_target=deploy_target,
            hostname=hostname,
        )

        site_server.additional_properties = d
        return site_server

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
