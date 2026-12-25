from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateContainerBuildBody")


@_attrs_define
class CreateContainerBuildBody:
    """
    Attributes:
        git_url (str | Unset):
        upload_id (UUID | Unset): The upload to build instead of a git repository (see createContainerUpload).
        git_ref (str | Unset):
        dockerfile (str | Unset): Path of the Dockerfile inside the repository (default `Dockerfile`), or `zinn:auto`
            for a zero-config build: the repository's own `Dockerfile` when it has one, otherwise the stack is detected from
            the files at its root (Node: Next.js, Nuxt, SvelteKit, Astro, Remix, Express, Vite and other single-page apps;
            Python: Django, FastAPI, Flask, Streamlit, Procfile; PHP; plain static `index.html`) and built on our pinned
            base images. The app must listen on `$PORT`. Node builds use the version the project declares (`.nvmrc`, `.node-
            version` or `package.json` `engines.node`) among the supported LTS lines, Node 24 when nothing is declared. The
            app's plain variables named with a public prefix (`NEXT_PUBLIC_`, `VITE_`, `REACT_APP_`, `NUXT_PUBLIC_`,
            `PUBLIC_`, `EXPO_PUBLIC_`, `GATSBY_`) are passed to every build as build arguments; secrets never are.
        deploy (bool | Unset):
    """

    git_url: str | Unset = UNSET
    upload_id: UUID | Unset = UNSET
    git_ref: str | Unset = UNSET
    dockerfile: str | Unset = UNSET
    deploy: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        git_url = self.git_url

        upload_id: str | Unset = UNSET
        if not isinstance(self.upload_id, Unset):
            upload_id = str(self.upload_id)

        git_ref = self.git_ref

        dockerfile = self.dockerfile

        deploy = self.deploy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if git_url is not UNSET:
            field_dict["git_url"] = git_url
        if upload_id is not UNSET:
            field_dict["upload_id"] = upload_id
        if git_ref is not UNSET:
            field_dict["git_ref"] = git_ref
        if dockerfile is not UNSET:
            field_dict["dockerfile"] = dockerfile
        if deploy is not UNSET:
            field_dict["deploy"] = deploy

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        git_url = d.pop("git_url", UNSET)

        _upload_id = d.pop("upload_id", UNSET)
        upload_id: UUID | Unset
        if isinstance(_upload_id, Unset):
            upload_id = UNSET
        else:
            upload_id = UUID(_upload_id)

        git_ref = d.pop("git_ref", UNSET)

        dockerfile = d.pop("dockerfile", UNSET)

        deploy = d.pop("deploy", UNSET)

        create_container_build_body = cls(
            git_url=git_url,
            upload_id=upload_id,
            git_ref=git_ref,
            dockerfile=dockerfile,
            deploy=deploy,
        )

        create_container_build_body.additional_properties = d
        return create_container_build_body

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
