from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ApplicationPassword")


@_attrs_define
class ApplicationPassword:
    """The revealed administrator password of a site's one-click application. Never stored — derived on read from the
    platform master key and the site's rotation epoch.

        Attributes:
            password (str):
    """

    password: str

    def to_dict(self) -> dict[str, Any]:
        password = self.password

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "password": password,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        password = d.pop("password")

        application_password = cls(
            password=password,
        )

        return application_password
