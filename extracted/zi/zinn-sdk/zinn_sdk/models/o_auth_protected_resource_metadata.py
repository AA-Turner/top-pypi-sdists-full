from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OAuthProtectedResourceMetadata")


@_attrs_define
class OAuthProtectedResourceMetadata:
    """RFC 9728 protected-resource metadata for the MCP server.

    Attributes:
        resource (str):
        authorization_servers (list[str]):
        scopes_supported (list[str] | Unset):
        bearer_methods_supported (list[str] | Unset):
        resource_documentation (str | Unset):
        resource_name (str | Unset):
        resource_policy_uri (str | Unset):
        resource_tos_uri (str | Unset):
    """

    resource: str
    authorization_servers: list[str]
    scopes_supported: list[str] | Unset = UNSET
    bearer_methods_supported: list[str] | Unset = UNSET
    resource_documentation: str | Unset = UNSET
    resource_name: str | Unset = UNSET
    resource_policy_uri: str | Unset = UNSET
    resource_tos_uri: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource

        authorization_servers = self.authorization_servers

        scopes_supported: list[str] | Unset = UNSET
        if not isinstance(self.scopes_supported, Unset):
            scopes_supported = self.scopes_supported

        bearer_methods_supported: list[str] | Unset = UNSET
        if not isinstance(self.bearer_methods_supported, Unset):
            bearer_methods_supported = self.bearer_methods_supported

        resource_documentation = self.resource_documentation

        resource_name = self.resource_name

        resource_policy_uri = self.resource_policy_uri

        resource_tos_uri = self.resource_tos_uri

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "authorization_servers": authorization_servers,
            }
        )
        if scopes_supported is not UNSET:
            field_dict["scopes_supported"] = scopes_supported
        if bearer_methods_supported is not UNSET:
            field_dict["bearer_methods_supported"] = bearer_methods_supported
        if resource_documentation is not UNSET:
            field_dict["resource_documentation"] = resource_documentation
        if resource_name is not UNSET:
            field_dict["resource_name"] = resource_name
        if resource_policy_uri is not UNSET:
            field_dict["resource_policy_uri"] = resource_policy_uri
        if resource_tos_uri is not UNSET:
            field_dict["resource_tos_uri"] = resource_tos_uri

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = d.pop("resource")

        authorization_servers = cast(list[str], d.pop("authorization_servers"))

        scopes_supported = cast(list[str], d.pop("scopes_supported", UNSET))

        bearer_methods_supported = cast(list[str], d.pop("bearer_methods_supported", UNSET))

        resource_documentation = d.pop("resource_documentation", UNSET)

        resource_name = d.pop("resource_name", UNSET)

        resource_policy_uri = d.pop("resource_policy_uri", UNSET)

        resource_tos_uri = d.pop("resource_tos_uri", UNSET)

        o_auth_protected_resource_metadata = cls(
            resource=resource,
            authorization_servers=authorization_servers,
            scopes_supported=scopes_supported,
            bearer_methods_supported=bearer_methods_supported,
            resource_documentation=resource_documentation,
            resource_name=resource_name,
            resource_policy_uri=resource_policy_uri,
            resource_tos_uri=resource_tos_uri,
        )

        o_auth_protected_resource_metadata.additional_properties = d
        return o_auth_protected_resource_metadata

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
