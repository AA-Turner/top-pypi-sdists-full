from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="WhmcsLicenceKey")


@_attrs_define
class WhmcsLicenceKey:
    """
    Attributes:
        licence_key (str): The WHMCS licence key (for example `Leased-…` or `Owned-…`).
    """

    licence_key: str

    def to_dict(self) -> dict[str, Any]:
        licence_key = self.licence_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "licence_key": licence_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        licence_key = d.pop("licence_key")

        whmcs_licence_key = cls(
            licence_key=licence_key,
        )

        return whmcs_licence_key
