from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_connect_token_scopes_item import SeoConnectTokenScopesItem

if TYPE_CHECKING:
    from ..models.seo_connection_org import SeoConnectionOrg


T = TypeVar("T", bound="SeoConnectToken")


@_attrs_define
class SeoConnectToken:
    """
    Attributes:
        token (str): `zsc_…`, shown once.
        connection_id (UUID):
        scopes (list[SeoConnectTokenScopesItem]):
        site_url (str):
        org (SeoConnectionOrg):
    """

    token: str
    connection_id: UUID
    scopes: list[SeoConnectTokenScopesItem]
    site_url: str
    org: SeoConnectionOrg
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        connection_id = str(self.connection_id)

        scopes = []
        for scopes_item_data in self.scopes:
            scopes_item = scopes_item_data.value
            scopes.append(scopes_item)

        site_url = self.site_url

        org = self.org.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "token": token,
                "connection_id": connection_id,
                "scopes": scopes,
                "site_url": site_url,
                "org": org,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_connection_org import SeoConnectionOrg  # noqa: PLC0415

        d = dict(src_dict)
        token = d.pop("token")

        connection_id = UUID(d.pop("connection_id"))

        scopes = []
        _scopes = d.pop("scopes")
        for scopes_item_data in _scopes:
            scopes_item = SeoConnectTokenScopesItem(scopes_item_data)

            scopes.append(scopes_item)

        site_url = d.pop("site_url")

        org = SeoConnectionOrg.from_dict(d.pop("org"))

        seo_connect_token = cls(
            token=token,
            connection_id=connection_id,
            scopes=scopes,
            site_url=site_url,
            org=org,
        )

        seo_connect_token.additional_properties = d
        return seo_connect_token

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
