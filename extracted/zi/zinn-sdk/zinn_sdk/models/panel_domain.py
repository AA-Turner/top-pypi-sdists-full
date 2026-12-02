from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PanelDomain")


@_attrs_define
class PanelDomain:
    """
    Attributes:
        id (str):
        name (str):
        status (str): The panel's own status word. ⛔ Empty means unreported, never "fine".
        www_root (str):
    """

    id: str
    name: str
    status: str
    www_root: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        status = self.status

        www_root = self.www_root

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "www_root": www_root,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        status = d.pop("status")

        www_root = d.pop("www_root")

        panel_domain = cls(
            id=id,
            name=name,
            status=status,
            www_root=www_root,
        )

        return panel_domain
