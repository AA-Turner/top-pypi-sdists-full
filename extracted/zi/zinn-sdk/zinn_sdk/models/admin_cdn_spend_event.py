from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_cdn_spend_event_kind import AdminCdnSpendEventKind

T = TypeVar("T", bound="AdminCdnSpendEvent")


@_attrs_define
class AdminCdnSpendEvent:
    """
    Attributes:
        id (UUID):
        site_id (UUID):
        domain (str): DAY-0881: the site's primary domain; empty once the site row is gone.
        org_id (UUID):
        vendor (str):
        kind (AdminCdnSpendEventKind):
        pct (int):
        period (str):
        spend_micros (int):
        cap_micros (int):
        actor (str):
        created_at (datetime.datetime | None):
    """

    id: UUID
    site_id: UUID
    domain: str
    org_id: UUID
    vendor: str
    kind: AdminCdnSpendEventKind
    pct: int
    period: str
    spend_micros: int
    cap_micros: int
    actor: str
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        domain = self.domain

        org_id = str(self.org_id)

        vendor = self.vendor

        kind = self.kind.value

        pct = self.pct

        period = self.period

        spend_micros = self.spend_micros

        cap_micros = self.cap_micros

        actor = self.actor

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "domain": domain,
                "org_id": org_id,
                "vendor": vendor,
                "kind": kind,
                "pct": pct,
                "period": period,
                "spend_micros": spend_micros,
                "cap_micros": cap_micros,
                "actor": actor,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        org_id = UUID(d.pop("org_id"))

        vendor = d.pop("vendor")

        kind = AdminCdnSpendEventKind(d.pop("kind"))

        pct = d.pop("pct")

        period = d.pop("period")

        spend_micros = d.pop("spend_micros")

        cap_micros = d.pop("cap_micros")

        actor = d.pop("actor")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        admin_cdn_spend_event = cls(
            id=id,
            site_id=site_id,
            domain=domain,
            org_id=org_id,
            vendor=vendor,
            kind=kind,
            pct=pct,
            period=period,
            spend_micros=spend_micros,
            cap_micros=cap_micros,
            actor=actor,
            created_at=created_at,
        )

        admin_cdn_spend_event.additional_properties = d
        return admin_cdn_spend_event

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
