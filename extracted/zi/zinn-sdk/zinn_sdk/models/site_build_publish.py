from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBuildPublish")


@_attrs_define
class SiteBuildPublish:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        connect_repo (bool | Unset): Also put the files in the organization's connected git provider. Defaults to false:
            creating a repository on somebody's account is a named, permanent artefact on an account we only borrow, so it
            is opt-in.

            When the site already has a repository connected, the files are pushed **into that one** rather than into a new
            one — that is the repository the site actually deploys from, so the generated site joins the customer's existing
            pipeline. Default: False.
        repo_owner (str | Unset): Which account to create the repository under. Required for a new repository and
            ignored when the site already has one. ⛔ Never inferred: one token reaches every account it was granted, so the
            owner is a property of the site rather than of the credential, and guessing means creating a visible artefact on
            an account the customer did not name.
    """

    site_id: UUID
    connect_repo: bool | Unset = False
    repo_owner: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        connect_repo = self.connect_repo

        repo_owner = self.repo_owner

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
            }
        )
        if connect_repo is not UNSET:
            field_dict["connect_repo"] = connect_repo
        if repo_owner is not UNSET:
            field_dict["repo_owner"] = repo_owner

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        connect_repo = d.pop("connect_repo", UNSET)

        repo_owner = d.pop("repo_owner", UNSET)

        site_build_publish = cls(
            site_id=site_id,
            connect_repo=connect_repo,
            repo_owner=repo_owner,
        )

        site_build_publish.additional_properties = d
        return site_build_publish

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
