from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_trial_status import AdminTrialStatus

T = TypeVar("T", bound="AdminTrial")


@_attrs_define
class AdminTrial:
    """A trial's staff-visible state (docs/05 §billing).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str):
        status (AdminTrialStatus):
        max_sites (int):
        started_at (datetime.datetime):
        ends_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    product_line: str
    status: AdminTrialStatus
    max_sites: int
    started_at: datetime.datetime
    ends_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        product_line = self.product_line

        status = self.status.value

        max_sites = self.max_sites

        started_at = self.started_at.isoformat()

        ends_at = self.ends_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "product_line": product_line,
                "status": status,
                "max_sites": max_sites,
                "started_at": started_at,
                "ends_at": ends_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        product_line = d.pop("product_line")

        status = AdminTrialStatus(d.pop("status"))

        max_sites = d.pop("max_sites")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        admin_trial = cls(
            id=id,
            org_id=org_id,
            product_line=product_line,
            status=status,
            max_sites=max_sites,
            started_at=started_at,
            ends_at=ends_at,
        )

        admin_trial.additional_properties = d
        return admin_trial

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
