from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_auth_kind import GitHubAuthKind
from ..models.git_hub_project_connect_owner_type import GitHubProjectConnectOwnerType
from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectConnect")


@_attrs_define
class GitHubProjectConnect:
    """
    Attributes:
        project_node_id (str):
        project_number (int):
        owner_login (str):
        owner_type (GitHubProjectConnectOwnerType | Unset):
        auth_kind (GitHubAuthKind | Unset): `app` is the Zinn® GitHub App installation — per-repository scope the
            customer chooses on GitHub's own screen, revocable by them in one click, belonging to their organisation rather
            than to whichever person minted a token. `pat` is a fine-grained personal access token, kept only because a
            customer whose organisation forbids app installs otherwise has no way in at all.
        installation_id (str | Unset):
        token (str | Unset):
        board_id (None | Unset | UUID): Optional. A project may be connected purely for the roll-up and never attached
            to client work.
        title (str | Unset):
        org_id (UUID | Unset):
    """

    project_node_id: str
    project_number: int
    owner_login: str
    owner_type: GitHubProjectConnectOwnerType | Unset = UNSET
    auth_kind: GitHubAuthKind | Unset = UNSET
    installation_id: str | Unset = UNSET
    token: str | Unset = UNSET
    board_id: None | Unset | UUID = UNSET
    title: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        project_node_id = self.project_node_id

        project_number = self.project_number

        owner_login = self.owner_login

        owner_type: str | Unset = UNSET
        if not isinstance(self.owner_type, Unset):
            owner_type = self.owner_type.value

        auth_kind: str | Unset = UNSET
        if not isinstance(self.auth_kind, Unset):
            auth_kind = self.auth_kind.value

        installation_id = self.installation_id

        token = self.token

        board_id: None | str | Unset
        if isinstance(self.board_id, Unset):
            board_id = UNSET
        elif isinstance(self.board_id, UUID):
            board_id = str(self.board_id)
        else:
            board_id = self.board_id

        title = self.title

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "project_node_id": project_node_id,
                "project_number": project_number,
                "owner_login": owner_login,
            }
        )
        if owner_type is not UNSET:
            field_dict["owner_type"] = owner_type
        if auth_kind is not UNSET:
            field_dict["auth_kind"] = auth_kind
        if installation_id is not UNSET:
            field_dict["installation_id"] = installation_id
        if token is not UNSET:
            field_dict["token"] = token
        if board_id is not UNSET:
            field_dict["board_id"] = board_id
        if title is not UNSET:
            field_dict["title"] = title
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        project_node_id = d.pop("project_node_id")

        project_number = d.pop("project_number")

        owner_login = d.pop("owner_login")

        _owner_type = d.pop("owner_type", UNSET)
        owner_type: GitHubProjectConnectOwnerType | Unset
        if isinstance(_owner_type, Unset):
            owner_type = UNSET
        else:
            owner_type = GitHubProjectConnectOwnerType(_owner_type)

        _auth_kind = d.pop("auth_kind", UNSET)
        auth_kind: GitHubAuthKind | Unset
        if isinstance(_auth_kind, Unset):
            auth_kind = UNSET
        else:
            auth_kind = GitHubAuthKind(_auth_kind)

        installation_id = d.pop("installation_id", UNSET)

        token = d.pop("token", UNSET)

        def _parse_board_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                board_id_type_0 = UUID(data)

                return board_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        board_id = _parse_board_id(d.pop("board_id", UNSET))

        title = d.pop("title", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        git_hub_project_connect = cls(
            project_node_id=project_node_id,
            project_number=project_number,
            owner_login=owner_login,
            owner_type=owner_type,
            auth_kind=auth_kind,
            installation_id=installation_id,
            token=token,
            board_id=board_id,
            title=title,
            org_id=org_id,
        )

        git_hub_project_connect.additional_properties = d
        return git_hub_project_connect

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
