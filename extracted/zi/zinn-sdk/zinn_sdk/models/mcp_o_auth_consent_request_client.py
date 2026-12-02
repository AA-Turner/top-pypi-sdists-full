from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mcp_o_auth_consent_request_client_kind import McpOAuthConsentRequestClientKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="McpOAuthConsentRequestClient")


@_attrs_define
class McpOAuthConsentRequestClient:
    """
    Attributes:
        name (str):  Example: Claude.
        kind (McpOAuthConsentRequestClientKind):
        uri (str | Unset):
        logo_uri (str | Unset):
        verified_domain (None | str | Unset): For a metadata-document client, the domain its id is served from.
    """

    name: str
    kind: McpOAuthConsentRequestClientKind
    uri: str | Unset = UNSET
    logo_uri: str | Unset = UNSET
    verified_domain: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind = self.kind.value

        uri = self.uri

        logo_uri = self.logo_uri

        verified_domain: None | str | Unset
        if isinstance(self.verified_domain, Unset):
            verified_domain = UNSET
        else:
            verified_domain = self.verified_domain

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "kind": kind,
            }
        )
        if uri is not UNSET:
            field_dict["uri"] = uri
        if logo_uri is not UNSET:
            field_dict["logo_uri"] = logo_uri
        if verified_domain is not UNSET:
            field_dict["verified_domain"] = verified_domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        kind = McpOAuthConsentRequestClientKind(d.pop("kind"))

        uri = d.pop("uri", UNSET)

        logo_uri = d.pop("logo_uri", UNSET)

        def _parse_verified_domain(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        verified_domain = _parse_verified_domain(d.pop("verified_domain", UNSET))

        mcp_o_auth_consent_request_client = cls(
            name=name,
            kind=kind,
            uri=uri,
            logo_uri=logo_uri,
            verified_domain=verified_domain,
        )

        mcp_o_auth_consent_request_client.additional_properties = d
        return mcp_o_auth_consent_request_client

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
