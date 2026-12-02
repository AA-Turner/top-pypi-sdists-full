from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressComponent")


@_attrs_define
class WordPressComponent:
    """
    Attributes:
        name (str):
        status (str): `active` / `inactive`, as the platform reports it.
        version (str):
        update_version (str): The version waiting, or `""` when current. Not a boolean: a screen that can name the
            waiting version is more useful than one that can only say "update".
    """

    name: str
    status: str
    version: str
    update_version: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        status = self.status

        version = self.version

        update_version = self.update_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "status": status,
                "version": version,
                "update_version": update_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        status = d.pop("status")

        version = d.pop("version")

        update_version = d.pop("update_version")

        word_press_component = cls(
            name=name,
            status=status,
            version=version,
            update_version=update_version,
        )

        return word_press_component
