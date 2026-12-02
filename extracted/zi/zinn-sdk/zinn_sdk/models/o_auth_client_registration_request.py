from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.o_auth_client_registration_request_token_endpoint_auth_method import (
    OAuthClientRegistrationRequestTokenEndpointAuthMethod,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="OAuthClientRegistrationRequest")


@_attrs_define
class OAuthClientRegistrationRequest:
    """
    Attributes:
        redirect_uris (list[str]):
        client_name (str | Unset):
        client_uri (str | Unset):
        logo_uri (str | Unset):
        token_endpoint_auth_method (OAuthClientRegistrationRequestTokenEndpointAuthMethod | Unset):
        grant_types (list[str] | Unset):
        software_id (str | Unset):
    """

    redirect_uris: list[str]
    client_name: str | Unset = UNSET
    client_uri: str | Unset = UNSET
    logo_uri: str | Unset = UNSET
    token_endpoint_auth_method: OAuthClientRegistrationRequestTokenEndpointAuthMethod | Unset = UNSET
    grant_types: list[str] | Unset = UNSET
    software_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        redirect_uris = self.redirect_uris

        client_name = self.client_name

        client_uri = self.client_uri

        logo_uri = self.logo_uri

        token_endpoint_auth_method: str | Unset = UNSET
        if not isinstance(self.token_endpoint_auth_method, Unset):
            token_endpoint_auth_method = self.token_endpoint_auth_method.value

        grant_types: list[str] | Unset = UNSET
        if not isinstance(self.grant_types, Unset):
            grant_types = self.grant_types

        software_id = self.software_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "redirect_uris": redirect_uris,
            }
        )
        if client_name is not UNSET:
            field_dict["client_name"] = client_name
        if client_uri is not UNSET:
            field_dict["client_uri"] = client_uri
        if logo_uri is not UNSET:
            field_dict["logo_uri"] = logo_uri
        if token_endpoint_auth_method is not UNSET:
            field_dict["token_endpoint_auth_method"] = token_endpoint_auth_method
        if grant_types is not UNSET:
            field_dict["grant_types"] = grant_types
        if software_id is not UNSET:
            field_dict["software_id"] = software_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        redirect_uris = cast(list[str], d.pop("redirect_uris"))

        client_name = d.pop("client_name", UNSET)

        client_uri = d.pop("client_uri", UNSET)

        logo_uri = d.pop("logo_uri", UNSET)

        _token_endpoint_auth_method = d.pop("token_endpoint_auth_method", UNSET)
        token_endpoint_auth_method: OAuthClientRegistrationRequestTokenEndpointAuthMethod | Unset
        if isinstance(_token_endpoint_auth_method, Unset):
            token_endpoint_auth_method = UNSET
        else:
            token_endpoint_auth_method = OAuthClientRegistrationRequestTokenEndpointAuthMethod(
                _token_endpoint_auth_method
            )

        grant_types = cast(list[str], d.pop("grant_types", UNSET))

        software_id = d.pop("software_id", UNSET)

        o_auth_client_registration_request = cls(
            redirect_uris=redirect_uris,
            client_name=client_name,
            client_uri=client_uri,
            logo_uri=logo_uri,
            token_endpoint_auth_method=token_endpoint_auth_method,
            grant_types=grant_types,
            software_id=software_id,
        )

        o_auth_client_registration_request.additional_properties = d
        return o_auth_client_registration_request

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
