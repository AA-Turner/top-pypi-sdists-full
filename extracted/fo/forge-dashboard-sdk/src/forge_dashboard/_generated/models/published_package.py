from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="PublishedPackage")



@_attrs_define
class PublishedPackage:
    """ One version of a package a repository published, as a webhook delivery
    said. Nothing of the delivery beyond these fields is kept. A release
    inferred from a deployment (`registryReleases`) has the same shape.

        Attributes:
            forge (Forge):
            full_name (str): The repository, as owner/name.
            type_ (str): The registry's own word in lower case, such as npm, container, maven, nuget or rubygems.
            name (str): The package's name. A pill shows only the type, and the name goes in
                its link's accessible name. Empty on an inferred release whose
                registry address is unknown.
            version (str): The version published. For a container image, the tag.
            at (datetime.datetime):
            url (str | Unset): The package's page on the forge, or on pypi.org or packagist.org for
                an inferred release. Always an http or https address, absent when
                none is known.
     """

    forge: Forge
    full_name: str
    type_: str
    name: str
    version: str
    at: datetime.datetime
    url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        full_name = self.full_name

        type_ = self.type_

        name = self.name

        version = self.version

        at = self.at.isoformat()

        url = self.url


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "type": type_,
            "name": name,
            "version": version,
            "at": at,
        })
        if url is not UNSET:
            field_dict["url"] = url

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        type_ = d.pop("type")

        name = d.pop("name")

        version = d.pop("version")

        at = datetime.datetime.fromisoformat(d.pop("at"))




        url = d.pop("url", UNSET)

        published_package = cls(
            forge=forge,
            full_name=full_name,
            type_=type_,
            name=name,
            version=version,
            at=at,
            url=url,
        )


        published_package.additional_properties = d
        return published_package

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
