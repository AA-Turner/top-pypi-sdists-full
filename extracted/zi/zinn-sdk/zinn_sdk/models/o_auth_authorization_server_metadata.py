from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OAuthAuthorizationServerMetadata")


@_attrs_define
class OAuthAuthorizationServerMetadata:
    """RFC 8414 authorization-server metadata (the MCP OAuth 2.1 server).

    Attributes:
        issuer (str):
        authorization_endpoint (str):
        token_endpoint (str):
        response_types_supported (list[str]):
        code_challenge_methods_supported (list[str]):
        registration_endpoint (str | Unset):
        revocation_endpoint (str | Unset):
        response_modes_supported (list[str] | Unset):
        grant_types_supported (list[str] | Unset):
        token_endpoint_auth_methods_supported (list[str] | Unset):
        revocation_endpoint_auth_methods_supported (list[str] | Unset):
        client_id_metadata_document_supported (bool | Unset):
        authorization_response_iss_parameter_supported (bool | Unset):
        scopes_supported (list[str] | Unset):
        service_documentation (str | Unset):
        op_policy_uri (str | Unset):
        op_tos_uri (str | Unset):
    """

    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    response_types_supported: list[str]
    code_challenge_methods_supported: list[str]
    registration_endpoint: str | Unset = UNSET
    revocation_endpoint: str | Unset = UNSET
    response_modes_supported: list[str] | Unset = UNSET
    grant_types_supported: list[str] | Unset = UNSET
    token_endpoint_auth_methods_supported: list[str] | Unset = UNSET
    revocation_endpoint_auth_methods_supported: list[str] | Unset = UNSET
    client_id_metadata_document_supported: bool | Unset = UNSET
    authorization_response_iss_parameter_supported: bool | Unset = UNSET
    scopes_supported: list[str] | Unset = UNSET
    service_documentation: str | Unset = UNSET
    op_policy_uri: str | Unset = UNSET
    op_tos_uri: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        issuer = self.issuer

        authorization_endpoint = self.authorization_endpoint

        token_endpoint = self.token_endpoint

        response_types_supported = self.response_types_supported

        code_challenge_methods_supported = self.code_challenge_methods_supported

        registration_endpoint = self.registration_endpoint

        revocation_endpoint = self.revocation_endpoint

        response_modes_supported: list[str] | Unset = UNSET
        if not isinstance(self.response_modes_supported, Unset):
            response_modes_supported = self.response_modes_supported

        grant_types_supported: list[str] | Unset = UNSET
        if not isinstance(self.grant_types_supported, Unset):
            grant_types_supported = self.grant_types_supported

        token_endpoint_auth_methods_supported: list[str] | Unset = UNSET
        if not isinstance(self.token_endpoint_auth_methods_supported, Unset):
            token_endpoint_auth_methods_supported = self.token_endpoint_auth_methods_supported

        revocation_endpoint_auth_methods_supported: list[str] | Unset = UNSET
        if not isinstance(self.revocation_endpoint_auth_methods_supported, Unset):
            revocation_endpoint_auth_methods_supported = self.revocation_endpoint_auth_methods_supported

        client_id_metadata_document_supported = self.client_id_metadata_document_supported

        authorization_response_iss_parameter_supported = self.authorization_response_iss_parameter_supported

        scopes_supported: list[str] | Unset = UNSET
        if not isinstance(self.scopes_supported, Unset):
            scopes_supported = self.scopes_supported

        service_documentation = self.service_documentation

        op_policy_uri = self.op_policy_uri

        op_tos_uri = self.op_tos_uri

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "issuer": issuer,
                "authorization_endpoint": authorization_endpoint,
                "token_endpoint": token_endpoint,
                "response_types_supported": response_types_supported,
                "code_challenge_methods_supported": code_challenge_methods_supported,
            }
        )
        if registration_endpoint is not UNSET:
            field_dict["registration_endpoint"] = registration_endpoint
        if revocation_endpoint is not UNSET:
            field_dict["revocation_endpoint"] = revocation_endpoint
        if response_modes_supported is not UNSET:
            field_dict["response_modes_supported"] = response_modes_supported
        if grant_types_supported is not UNSET:
            field_dict["grant_types_supported"] = grant_types_supported
        if token_endpoint_auth_methods_supported is not UNSET:
            field_dict["token_endpoint_auth_methods_supported"] = token_endpoint_auth_methods_supported
        if revocation_endpoint_auth_methods_supported is not UNSET:
            field_dict["revocation_endpoint_auth_methods_supported"] = revocation_endpoint_auth_methods_supported
        if client_id_metadata_document_supported is not UNSET:
            field_dict["client_id_metadata_document_supported"] = client_id_metadata_document_supported
        if authorization_response_iss_parameter_supported is not UNSET:
            field_dict["authorization_response_iss_parameter_supported"] = (
                authorization_response_iss_parameter_supported
            )
        if scopes_supported is not UNSET:
            field_dict["scopes_supported"] = scopes_supported
        if service_documentation is not UNSET:
            field_dict["service_documentation"] = service_documentation
        if op_policy_uri is not UNSET:
            field_dict["op_policy_uri"] = op_policy_uri
        if op_tos_uri is not UNSET:
            field_dict["op_tos_uri"] = op_tos_uri

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        issuer = d.pop("issuer")

        authorization_endpoint = d.pop("authorization_endpoint")

        token_endpoint = d.pop("token_endpoint")

        response_types_supported = cast(list[str], d.pop("response_types_supported"))

        code_challenge_methods_supported = cast(list[str], d.pop("code_challenge_methods_supported"))

        registration_endpoint = d.pop("registration_endpoint", UNSET)

        revocation_endpoint = d.pop("revocation_endpoint", UNSET)

        response_modes_supported = cast(list[str], d.pop("response_modes_supported", UNSET))

        grant_types_supported = cast(list[str], d.pop("grant_types_supported", UNSET))

        token_endpoint_auth_methods_supported = cast(list[str], d.pop("token_endpoint_auth_methods_supported", UNSET))

        revocation_endpoint_auth_methods_supported = cast(
            list[str], d.pop("revocation_endpoint_auth_methods_supported", UNSET)
        )

        client_id_metadata_document_supported = d.pop("client_id_metadata_document_supported", UNSET)

        authorization_response_iss_parameter_supported = d.pop("authorization_response_iss_parameter_supported", UNSET)

        scopes_supported = cast(list[str], d.pop("scopes_supported", UNSET))

        service_documentation = d.pop("service_documentation", UNSET)

        op_policy_uri = d.pop("op_policy_uri", UNSET)

        op_tos_uri = d.pop("op_tos_uri", UNSET)

        o_auth_authorization_server_metadata = cls(
            issuer=issuer,
            authorization_endpoint=authorization_endpoint,
            token_endpoint=token_endpoint,
            response_types_supported=response_types_supported,
            code_challenge_methods_supported=code_challenge_methods_supported,
            registration_endpoint=registration_endpoint,
            revocation_endpoint=revocation_endpoint,
            response_modes_supported=response_modes_supported,
            grant_types_supported=grant_types_supported,
            token_endpoint_auth_methods_supported=token_endpoint_auth_methods_supported,
            revocation_endpoint_auth_methods_supported=revocation_endpoint_auth_methods_supported,
            client_id_metadata_document_supported=client_id_metadata_document_supported,
            authorization_response_iss_parameter_supported=authorization_response_iss_parameter_supported,
            scopes_supported=scopes_supported,
            service_documentation=service_documentation,
            op_policy_uri=op_policy_uri,
            op_tos_uri=op_tos_uri,
        )

        o_auth_authorization_server_metadata.additional_properties = d
        return o_auth_authorization_server_metadata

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
