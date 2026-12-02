from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerHostingOrderSite")


@_attrs_define
class PartnerHostingOrderSite:
    """
    Attributes:
        domain (str):
        temporary_domain (bool): Whether `domain` is an address we minted because none was sent.
        app (str):
        region (str):
        site_id (None | UUID): `null` until created.
        status (None | str): The site's own status once created.
        error (None | str): Why the paid order could not create the site, when it could not.
    """

    domain: str
    temporary_domain: bool
    app: str
    region: str
    site_id: None | UUID
    status: None | str
    error: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        temporary_domain = self.temporary_domain

        app = self.app

        region = self.region

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        status: None | str
        status = self.status

        error: None | str
        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "temporary_domain": temporary_domain,
                "app": app,
                "region": region,
                "site_id": site_id,
                "status": status,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        temporary_domain = d.pop("temporary_domain")

        app = d.pop("app")

        region = d.pop("region")

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        def _parse_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        status = _parse_status(d.pop("status"))

        def _parse_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        error = _parse_error(d.pop("error"))

        partner_hosting_order_site = cls(
            domain=domain,
            temporary_domain=temporary_domain,
            app=app,
            region=region,
            site_id=site_id,
            status=status,
            error=error,
        )

        partner_hosting_order_site.additional_properties = d
        return partner_hosting_order_site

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
