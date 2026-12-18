from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteMysqlDatabase")


@_attrs_define
class SiteMysqlDatabase:
    """
    Attributes:
        id (str): The database's name, which is its stable id.
        name (str):  Example: zc1a2b3c_shop.
        username (str): The MySQL user that owns it.
        is_primary (bool): The website's own database. It cannot be deleted here.
        size_mb (float | None): Measured size in MB, or null when the server did not report one.
    """

    id: str
    name: str
    username: str
    is_primary: bool
    size_mb: float | None

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        username = self.username

        is_primary = self.is_primary

        size_mb: float | None
        size_mb = self.size_mb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "username": username,
                "is_primary": is_primary,
                "size_mb": size_mb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        username = d.pop("username")

        is_primary = d.pop("is_primary")

        def _parse_size_mb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        size_mb = _parse_size_mb(d.pop("size_mb"))

        site_mysql_database = cls(
            id=id,
            name=name,
            username=username,
            is_primary=is_primary,
            size_mb=size_mb,
        )

        return site_mysql_database
