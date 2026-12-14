from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateContainerBuildBody")


@_attrs_define
class CreateContainerBuildBody:
    """
    Attributes:
        git_url (str):
        git_ref (str | Unset):
        dockerfile (str | Unset):
        deploy (bool | Unset):
    """

    git_url: str
    git_ref: str | Unset = UNSET
    dockerfile: str | Unset = UNSET
    deploy: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        git_url = self.git_url

        git_ref = self.git_ref

        dockerfile = self.dockerfile

        deploy = self.deploy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "git_url": git_url,
            }
        )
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
        git_url = d.pop("git_url")

        git_ref = d.pop("git_ref", UNSET)

        dockerfile = d.pop("dockerfile", UNSET)

        deploy = d.pop("deploy", UNSET)

        create_container_build_body = cls(
            git_url=git_url,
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
