from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.mcp_o_auth_consent_request_client import McpOAuthConsentRequestClient


T = TypeVar("T", bound="McpOAuthConsentRequest")


@_attrs_define
class McpOAuthConsentRequest:
    """
    Attributes:
        id (str):
        client (McpOAuthConsentRequestClient):
        redirect_host (str):  Example: claude.ai.
        requested_scopes (list[str]):
        offered_scopes (list[str]): The permissions this client can use: each grants at least one tool the client is
            served. A connector directory's app (Claude, ChatGPT) gets a narrower tool set (docs/925 §1a), so a permission
            whose only tools that app leaves out (image generation, purchases) is not offered. The consent screen lists only
            these, and approving any other answers `422`.
        resource (str):
    """

    id: str
    client: McpOAuthConsentRequestClient
    redirect_host: str
    requested_scopes: list[str]
    offered_scopes: list[str]
    resource: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        client = self.client.to_dict()

        redirect_host = self.redirect_host

        requested_scopes = self.requested_scopes

        offered_scopes = self.offered_scopes

        resource = self.resource

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client": client,
                "redirect_host": redirect_host,
                "requested_scopes": requested_scopes,
                "offered_scopes": offered_scopes,
                "resource": resource,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mcp_o_auth_consent_request_client import McpOAuthConsentRequestClient  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        client = McpOAuthConsentRequestClient.from_dict(d.pop("client"))

        redirect_host = d.pop("redirect_host")

        requested_scopes = cast(list[str], d.pop("requested_scopes"))

        offered_scopes = cast(list[str], d.pop("offered_scopes"))

        resource = d.pop("resource")

        mcp_o_auth_consent_request = cls(
            id=id,
            client=client,
            redirect_host=redirect_host,
            requested_scopes=requested_scopes,
            offered_scopes=offered_scopes,
            resource=resource,
        )

        mcp_o_auth_consent_request.additional_properties = d
        return mcp_o_auth_consent_request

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
