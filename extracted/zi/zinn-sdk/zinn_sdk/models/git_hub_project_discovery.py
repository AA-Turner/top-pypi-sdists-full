from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_auth_kind import GitHubAuthKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectDiscovery")


@_attrs_define
class GitHubProjectDiscovery:
    """
    Attributes:
        owner_login (str):
        auth_kind (GitHubAuthKind | Unset): `app` is the Zinn® GitHub App installation — per-repository scope the
            customer chooses on GitHub's own screen, revocable by them in one click, belonging to their organisation rather
            than to whichever person minted a token. `pat` is a fine-grained personal access token, kept only because a
            customer whose organisation forbids app installs otherwise has no way in at all.
        installation_id (str | Unset):
        token (str | Unset): A fine-grained token, for `auth_kind: pat`. Write-only and never echoed — a response
            carrying it would put a live GitHub credential in the browser's network tab and in any log that captures a
            response body.
        org_id (UUID | Unset):
    """

    owner_login: str
    auth_kind: GitHubAuthKind | Unset = UNSET
    installation_id: str | Unset = UNSET
    token: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        owner_login = self.owner_login

        auth_kind: str | Unset = UNSET
        if not isinstance(self.auth_kind, Unset):
            auth_kind = self.auth_kind.value

        installation_id = self.installation_id

        token = self.token

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "owner_login": owner_login,
            }
        )
        if auth_kind is not UNSET:
            field_dict["auth_kind"] = auth_kind
        if installation_id is not UNSET:
            field_dict["installation_id"] = installation_id
        if token is not UNSET:
            field_dict["token"] = token
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        owner_login = d.pop("owner_login")

        _auth_kind = d.pop("auth_kind", UNSET)
        auth_kind: GitHubAuthKind | Unset
        if isinstance(_auth_kind, Unset):
            auth_kind = UNSET
        else:
            auth_kind = GitHubAuthKind(_auth_kind)

        installation_id = d.pop("installation_id", UNSET)

        token = d.pop("token", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        git_hub_project_discovery = cls(
            owner_login=owner_login,
            auth_kind=auth_kind,
            installation_id=installation_id,
            token=token,
            org_id=org_id,
        )

        git_hub_project_discovery.additional_properties = d
        return git_hub_project_discovery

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
