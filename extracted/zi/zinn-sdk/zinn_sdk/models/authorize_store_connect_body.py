from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.authorize_store_connect_body_client import AuthorizeStoreConnectBodyClient
from ..models.authorize_store_connect_body_code_challenge_method import AuthorizeStoreConnectBodyCodeChallengeMethod
from ..types import UNSET, Unset

T = TypeVar("T", bound="AuthorizeStoreConnectBody")


@_attrs_define
class AuthorizeStoreConnectBody:
    """
    Attributes:
        site_url (str): The store's home_url().
        return_url (str): The plugin's admin page, same origin as site_url.
        code_challenge (str):
        org_id (UUID | Unset):
        code_challenge_method (AuthorizeStoreConnectBodyCodeChallengeMethod | Unset):  Default:
            AuthorizeStoreConnectBodyCodeChallengeMethod.S256.
        client (AuthorizeStoreConnectBodyClient | Unset): Which of our plugins connects. A store holds one active token
            per plugin; re-connecting one plugin revokes only its own earlier token. Default:
            AuthorizeStoreConnectBodyClient.ZINN_ORDER_UPDATES.
    """

    site_url: str
    return_url: str
    code_challenge: str
    org_id: UUID | Unset = UNSET
    code_challenge_method: AuthorizeStoreConnectBodyCodeChallengeMethod | Unset = (
        AuthorizeStoreConnectBodyCodeChallengeMethod.S256
    )
    client: AuthorizeStoreConnectBodyClient | Unset = AuthorizeStoreConnectBodyClient.ZINN_ORDER_UPDATES
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_url = self.site_url

        return_url = self.return_url

        code_challenge = self.code_challenge

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        code_challenge_method: str | Unset = UNSET
        if not isinstance(self.code_challenge_method, Unset):
            code_challenge_method = self.code_challenge_method.value

        client: str | Unset = UNSET
        if not isinstance(self.client, Unset):
            client = self.client.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_url": site_url,
                "return_url": return_url,
                "code_challenge": code_challenge,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if code_challenge_method is not UNSET:
            field_dict["code_challenge_method"] = code_challenge_method
        if client is not UNSET:
            field_dict["client"] = client

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_url = d.pop("site_url")

        return_url = d.pop("return_url")

        code_challenge = d.pop("code_challenge")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _code_challenge_method = d.pop("code_challenge_method", UNSET)
        code_challenge_method: AuthorizeStoreConnectBodyCodeChallengeMethod | Unset
        if isinstance(_code_challenge_method, Unset):
            code_challenge_method = UNSET
        else:
            code_challenge_method = AuthorizeStoreConnectBodyCodeChallengeMethod(_code_challenge_method)

        _client = d.pop("client", UNSET)
        client: AuthorizeStoreConnectBodyClient | Unset
        if isinstance(_client, Unset):
            client = UNSET
        else:
            client = AuthorizeStoreConnectBodyClient(_client)

        authorize_store_connect_body = cls(
            site_url=site_url,
            return_url=return_url,
            code_challenge=code_challenge,
            org_id=org_id,
            code_challenge_method=code_challenge_method,
            client=client,
        )

        authorize_store_connect_body.additional_properties = d
        return authorize_store_connect_body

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
