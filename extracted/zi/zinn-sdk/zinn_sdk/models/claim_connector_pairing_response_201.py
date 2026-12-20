from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.connector_brand import ConnectorBrand


T = TypeVar("T", bound="ClaimConnectorPairingResponse201")


@_attrs_define
class ClaimConnectorPairingResponse201:
    """
    Attributes:
        site_id (UUID):
        primary_domain (str):
        connector_token (str): The site's own bearer token for `/v1/connector/malware/claim` and
            `/v1/connector/malware/report`. The plugin keeps it, so a paid malware-scan add-on works without plugin backups.
            Dead once the site is removed.
        detail (str): The sentence the plugin shows. Voiced in the reseller's name when `brand.white_label` is true,
            never ours.
        brand (ConnectorBrand): Which face the Zinn® Connector plugin wears on a paired site. `white_label` is true only
            when the site's organisation is a CLIENT of a white-label reseller: the plugin then shows `name` (or neutral
            wording when it is empty) and never our name, links or adverts. The reseller itself, a client of an unbranded
            reseller and a direct customer all get `white_label: false` and the plugin's own copy.
    """

    site_id: UUID
    primary_domain: str
    connector_token: str
    detail: str
    brand: ConnectorBrand
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        connector_token = self.connector_token

        detail = self.detail

        brand = self.brand.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "connector_token": connector_token,
                "detail": detail,
                "brand": brand,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connector_brand import ConnectorBrand  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        connector_token = d.pop("connector_token")

        detail = d.pop("detail")

        brand = ConnectorBrand.from_dict(d.pop("brand"))

        claim_connector_pairing_response_201 = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            connector_token=connector_token,
            detail=detail,
            brand=brand,
        )

        claim_connector_pairing_response_201.additional_properties = d
        return claim_connector_pairing_response_201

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
