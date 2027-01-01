from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.role import Role
from ..types import UNSET, Unset

T = TypeVar("T", bound="MyWorkspace")


@_attrs_define
class MyWorkspace:
    """A workspace the signed-in person belongs to, in any region.

    Attributes:
        id (str): A workspace's ID: Clerk's organization ID.
        name (str):
        slug (str):
        role (Role): A role in a workspace: Clerk's two.
        region (str | Unset): The AWS region a workspace's data lives in, for good.
        image_url (str | Unset):
    """

    id: str
    name: str
    slug: str
    role: Role
    region: str | Unset = UNSET
    image_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        slug = self.slug

        role = self.role.value

        region = self.region

        image_url = self.image_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "slug": slug,
                "role": role,
            }
        )
        if region is not UNSET:
            field_dict["region"] = region
        if image_url is not UNSET:
            field_dict["imageUrl"] = image_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        slug = d.pop("slug")

        role = Role(d.pop("role"))

        region = d.pop("region", UNSET)

        image_url = d.pop("imageUrl", UNSET)

        my_workspace = cls(
            id=id,
            name=name,
            slug=slug,
            role=role,
            region=region,
            image_url=image_url,
        )

        my_workspace.additional_properties = d
        return my_workspace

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
