from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PanelClient")


@_attrs_define
class PanelClient:
    """
    Attributes:
        id (str):
        login (str):
        name (str):
        status (str): ⛔ Empty means the panel did not say, never `active`.
    """

    id: str
    login: str
    name: str
    status: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        login = self.login

        name = self.name

        status = self.status

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "login": login,
                "name": name,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        login = d.pop("login")

        name = d.pop("name")

        status = d.pop("status")

        panel_client = cls(
            id=id,
            login=login,
            name=name,
            status=status,
        )

        return panel_client
