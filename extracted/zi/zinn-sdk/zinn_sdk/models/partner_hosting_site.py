from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerHostingSite")


@_attrs_define
class PartnerHostingSite:
    """
    Attributes:
        domain (str | Unset): The site's hostname. Omitted, we mint a temporary address on our own preview domain and
            return it on the order.
        app (str | Unset): A one-click application `key` from `listCatalogApplications`, or a stack name (`wordpress`,
            `woocommerce`, `static`, …). `woocommerce` is WordPress with WooCommerce installed and ready. Omitted on an
            application plan (`app_*`), that plan's own application is installed; omitted on any other plan it is a `422`
            (`app_required`).
        region (str | Unset): A region `code` from `listHostingRegions` for the plan's product line. Omitted, we place
            it. A region we run with no capacity today is refused before the order exists with `region_unavailable`; a
            string that is not one of our regions with `region_unknown`.
    """

    domain: str | Unset = UNSET
    app: str | Unset = UNSET
    region: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        app = self.app

        region = self.region

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if domain is not UNSET:
            field_dict["domain"] = domain
        if app is not UNSET:
            field_dict["app"] = app
        if region is not UNSET:
            field_dict["region"] = region

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain", UNSET)

        app = d.pop("app", UNSET)

        region = d.pop("region", UNSET)

        partner_hosting_site = cls(
            domain=domain,
            app=app,
            region=region,
        )

        partner_hosting_site.additional_properties = d
        return partner_hosting_site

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
