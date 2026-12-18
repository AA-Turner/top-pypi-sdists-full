from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerSoftware")


@_attrs_define
class ComputeServerSoftware:
    """One entry in a machine's software catalogue.

    Attributes:
        id (str): The provider's software identifier.
        name (str): The software's name, e.g. `NodeJS`.
        version (str): The version the provider offers, or `""`.
        description (str): The provider's blurb, or `""`.
        website (str): The project's home page, or `""`.
        installed (bool): Whether this machine already has it. Derived by testing for the provider's single "available
            but not yours" token rather than by listing the installed spellings, because the installed side of that field
            carries version detail and an allow-list would report software the customer already has as missing.
    """

    id: str
    name: str
    version: str
    description: str
    website: str
    installed: bool

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        version = self.version

        description = self.description

        website = self.website

        installed = self.installed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "version": version,
                "description": description,
                "website": website,
                "installed": installed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        version = d.pop("version")

        description = d.pop("description")

        website = d.pop("website")

        installed = d.pop("installed")

        compute_server_software = cls(
            id=id,
            name=name,
            version=version,
            description=description,
            website=website,
            installed=installed,
        )

        return compute_server_software
