from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_own_vps_quote_request_web_server import SiteOwnVpsQuoteRequestWebServer
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteOwnVpsQuoteRequest")


@_attrs_define
class SiteOwnVpsQuoteRequest:
    """
    Attributes:
        plan_code (str): One of the sizes from getSiteOwnVps.
        zone (str): One of that size's locations.
        web_server (SiteOwnVpsQuoteRequestWebServer | Unset): `openlitespeed` (free) or `litespeed` — LiteSpeed
            Enterprise, whose monthly licence (the catalogue price in `getSiteOwnVps.web_servers`) is added to the server
            line. A currency the licence is not priced in is refused (422) before any basket exists. Default:
            SiteOwnVpsQuoteRequestWebServer.OPENLITESPEED.
    """

    plan_code: str
    zone: str
    web_server: SiteOwnVpsQuoteRequestWebServer | Unset = SiteOwnVpsQuoteRequestWebServer.OPENLITESPEED
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        zone = self.zone

        web_server: str | Unset = UNSET
        if not isinstance(self.web_server, Unset):
            web_server = self.web_server.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "zone": zone,
            }
        )
        if web_server is not UNSET:
            field_dict["web_server"] = web_server

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        zone = d.pop("zone")

        _web_server = d.pop("web_server", UNSET)
        web_server: SiteOwnVpsQuoteRequestWebServer | Unset
        if isinstance(_web_server, Unset):
            web_server = UNSET
        else:
            web_server = SiteOwnVpsQuoteRequestWebServer(_web_server)

        site_own_vps_quote_request = cls(
            plan_code=plan_code,
            zone=zone,
            web_server=web_server,
        )

        site_own_vps_quote_request.additional_properties = d
        return site_own_vps_quote_request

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
