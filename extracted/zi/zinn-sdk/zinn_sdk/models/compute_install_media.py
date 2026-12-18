from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeInstallMedia")


@_attrs_define
class ComputeInstallMedia:
    """
    Attributes:
        id (str):
        name (str): The disc's human name, e.g. "Ubuntu 24.04".
        architecture (str): `x86` or `arm`.
    """

    id: str
    name: str
    architecture: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        architecture = self.architecture

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "architecture": architecture,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        architecture = d.pop("architecture")

        compute_install_media = cls(
            id=id,
            name=name,
            architecture=architecture,
        )

        return compute_install_media
