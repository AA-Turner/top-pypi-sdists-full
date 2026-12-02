from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminFloodDrill")


@_attrs_define
class AdminFloodDrill:
    """A flood DRILL (s1014 L04): one internal/test site's measured rate is multiplied by `factor` until `until`, so the
    whole flood guard can be proven at a few requests a second.

        Attributes:
            site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            domain (str):  Example: zinnfloodtest.click.
            factor (float):  Example: 15.
            started_at (datetime.datetime):
            until (datetime.datetime):
            actor (str): The staff user id that started it.
    """

    site_id: UUID
    org_id: UUID
    domain: str
    factor: float
    started_at: datetime.datetime
    until: datetime.datetime
    actor: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        org_id = str(self.org_id)

        domain = self.domain

        factor = self.factor

        started_at = self.started_at.isoformat()

        until = self.until.isoformat()

        actor = self.actor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "org_id": org_id,
                "domain": domain,
                "factor": factor,
                "started_at": started_at,
                "until": until,
                "actor": actor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        org_id = UUID(d.pop("org_id"))

        domain = d.pop("domain")

        factor = d.pop("factor")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        until = datetime.datetime.fromisoformat(d.pop("until"))

        actor = d.pop("actor")

        admin_flood_drill = cls(
            site_id=site_id,
            org_id=org_id,
            domain=domain,
            factor=factor,
            started_at=started_at,
            until=until,
            actor=actor,
        )

        admin_flood_drill.additional_properties = d
        return admin_flood_drill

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
