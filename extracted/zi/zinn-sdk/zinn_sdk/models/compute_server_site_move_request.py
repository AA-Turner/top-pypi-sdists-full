from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerSiteMoveRequest")


@_attrs_define
class ComputeServerSiteMoveRequest:
    """
    Attributes:
        site_id (UUID):
    """

    site_id: UUID

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        compute_server_site_move_request = cls(
            site_id=site_id,
        )

        return compute_server_site_move_request
