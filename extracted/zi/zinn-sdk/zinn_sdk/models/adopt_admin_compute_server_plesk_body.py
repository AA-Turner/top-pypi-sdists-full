from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdoptAdminComputeServerPleskBody")


@_attrs_define
class AdoptAdminComputeServerPleskBody:
    """
    Attributes:
        code (str): The Plesk add-on code the server already runs.
        covered_by_charge_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    code: str
    covered_by_charge_id: UUID

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        covered_by_charge_id = str(self.covered_by_charge_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "covered_by_charge_id": covered_by_charge_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        covered_by_charge_id = UUID(d.pop("covered_by_charge_id"))

        adopt_admin_compute_server_plesk_body = cls(
            code=code,
            covered_by_charge_id=covered_by_charge_id,
        )

        return adopt_admin_compute_server_plesk_body
