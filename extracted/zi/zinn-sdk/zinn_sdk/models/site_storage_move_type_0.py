from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_storage_move_type_0_status import SiteStorageMoveType0Status

T = TypeVar("T", bound="SiteStorageMoveType0")


@_attrs_define
class SiteStorageMoveType0:
    """The latest "move and add" request for this site.

    Attributes:
        status (SiteStorageMoveType0Status):
        pack_code (str):
        requested_at (datetime.datetime):
    """

    status: SiteStorageMoveType0Status
    pack_code: str
    requested_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        pack_code = self.pack_code

        requested_at = self.requested_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "status": status,
                "pack_code": pack_code,
                "requested_at": requested_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = SiteStorageMoveType0Status(d.pop("status"))

        pack_code = d.pop("pack_code")

        requested_at = datetime.datetime.fromisoformat(d.pop("requested_at"))

        site_storage_move_type_0 = cls(
            status=status,
            pack_code=pack_code,
            requested_at=requested_at,
        )

        return site_storage_move_type_0
