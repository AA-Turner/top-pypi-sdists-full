from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdoptAdminComputeServerPleskResponse201Data")


@_attrs_define
class AdoptAdminComputeServerPleskResponse201Data:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        code (str):
        state (str):
        price_minor (int):
        covered_by (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    id: UUID
    server_id: UUID
    code: str
    state: str
    price_minor: int
    covered_by: UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        server_id = str(self.server_id)

        code = self.code

        state = self.state

        price_minor = self.price_minor

        covered_by = str(self.covered_by)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "server_id": server_id,
                "code": code,
                "state": state,
                "price_minor": price_minor,
                "covered_by": covered_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        server_id = UUID(d.pop("server_id"))

        code = d.pop("code")

        state = d.pop("state")

        price_minor = d.pop("price_minor")

        covered_by = UUID(d.pop("covered_by"))

        adopt_admin_compute_server_plesk_response_201_data = cls(
            id=id,
            server_id=server_id,
            code=code,
            state=state,
            price_minor=price_minor,
            covered_by=covered_by,
        )

        adopt_admin_compute_server_plesk_response_201_data.additional_properties = d
        return adopt_admin_compute_server_plesk_response_201_data

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
