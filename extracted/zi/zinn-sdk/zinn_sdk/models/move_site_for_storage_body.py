from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.move_site_for_storage_body_pack_code import MoveSiteForStorageBodyPackCode

T = TypeVar("T", bound="MoveSiteForStorageBody")


@_attrs_define
class MoveSiteForStorageBody:
    """
    Attributes:
        pack_code (MoveSiteForStorageBodyPackCode):
    """

    pack_code: MoveSiteForStorageBodyPackCode

    def to_dict(self) -> dict[str, Any]:
        pack_code = self.pack_code.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pack_code": pack_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pack_code = MoveSiteForStorageBodyPackCode(d.pop("pack_code"))

        move_site_for_storage_body = cls(
            pack_code=pack_code,
        )

        return move_site_for_storage_body
