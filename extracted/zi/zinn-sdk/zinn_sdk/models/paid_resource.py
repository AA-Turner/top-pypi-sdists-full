from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.paid_resource_kind import PaidResourceKind
from ..models.paid_resource_source import PaidResourceSource
from ..models.paid_resource_state import PaidResourceState

if TYPE_CHECKING:
    from ..models.paid_resource_used_by_part_type_1 import PaidResourceUsedByPartType1


T = TypeVar("T", bound="PaidResource")


@_attrs_define
class PaidResource:
    """
    Attributes:
        id (UUID):
        source (PaidResourceSource):
        account (str): The supplier account — a project
        kind (PaidResourceKind):
        external_id (str):
        name (str):
        monthly_cost_minor (int | None): List monthly cost in integer minor units of `currency`. Null when the supplier
            states no price.
        currency (str):
        state (PaidResourceState): in_use — a platform record, product or person claims it. idle — bought for a product
            that has not been wired to it (the one to wire, not cancel). unattributed — nothing claims it. locked — the
            supplier locked it (Hetzner's unpaid-account signal). renewal_overdue — a monthly-in-arrears renewal fell a full
            cycle behind. cancelled — cancelled, billing to term.
        used_by (str): What uses it
        used_by_part (None | PaidResourceUsedByPartType1): `used_by` as a code the console renders in its language
            (`engine/platform/used_by_copy.py` TEMPLATES): `text` is `used_by`. Null when the sentence is empty, was typed
            by a person (`staff_attribution`), or is not exactly one template; then show `used_by` as written.
        staff_attribution (str):
        staff_attributed_by (str):
        staff_attributed_at (datetime.datetime | None):
        status (str):
        ipv4 (str):
        paid_until (datetime.date | None): Dedicated servers only.
        size_bytes (int | None):
        object_count (int | None):
        first_seen_at (datetime.datetime):
        last_seen_at (datetime.datetime):
    """

    id: UUID
    source: PaidResourceSource
    account: str
    kind: PaidResourceKind
    external_id: str
    name: str
    monthly_cost_minor: int | None
    currency: str
    state: PaidResourceState
    used_by: str
    used_by_part: None | PaidResourceUsedByPartType1
    staff_attribution: str
    staff_attributed_by: str
    staff_attributed_at: datetime.datetime | None
    status: str
    ipv4: str
    paid_until: datetime.date | None
    size_bytes: int | None
    object_count: int | None
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.paid_resource_used_by_part_type_1 import PaidResourceUsedByPartType1  # noqa: PLC0415

        id = str(self.id)

        source = self.source.value

        account = self.account

        kind = self.kind.value

        external_id = self.external_id

        name = self.name

        monthly_cost_minor: int | None
        monthly_cost_minor = self.monthly_cost_minor

        currency = self.currency

        state = self.state.value

        used_by = self.used_by

        used_by_part: dict[str, Any] | None
        if isinstance(self.used_by_part, PaidResourceUsedByPartType1):
            used_by_part = self.used_by_part.to_dict()
        else:
            used_by_part = self.used_by_part

        staff_attribution = self.staff_attribution

        staff_attributed_by = self.staff_attributed_by

        staff_attributed_at: None | str
        if isinstance(self.staff_attributed_at, datetime.datetime):
            staff_attributed_at = self.staff_attributed_at.isoformat()
        else:
            staff_attributed_at = self.staff_attributed_at

        status = self.status

        ipv4 = self.ipv4

        paid_until: None | str
        if isinstance(self.paid_until, datetime.date):
            paid_until = self.paid_until.isoformat()
        else:
            paid_until = self.paid_until

        size_bytes: int | None
        size_bytes = self.size_bytes

        object_count: int | None
        object_count = self.object_count

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "source": source,
                "account": account,
                "kind": kind,
                "external_id": external_id,
                "name": name,
                "monthly_cost_minor": monthly_cost_minor,
                "currency": currency,
                "state": state,
                "used_by": used_by,
                "used_by_part": used_by_part,
                "staff_attribution": staff_attribution,
                "staff_attributed_by": staff_attributed_by,
                "staff_attributed_at": staff_attributed_at,
                "status": status,
                "ipv4": ipv4,
                "paid_until": paid_until,
                "size_bytes": size_bytes,
                "object_count": object_count,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.paid_resource_used_by_part_type_1 import PaidResourceUsedByPartType1  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        source = PaidResourceSource(d.pop("source"))

        account = d.pop("account")

        kind = PaidResourceKind(d.pop("kind"))

        external_id = d.pop("external_id")

        name = d.pop("name")

        def _parse_monthly_cost_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_cost_minor = _parse_monthly_cost_minor(d.pop("monthly_cost_minor"))

        currency = d.pop("currency")

        state = PaidResourceState(d.pop("state"))

        used_by = d.pop("used_by")

        def _parse_used_by_part(data: object) -> None | PaidResourceUsedByPartType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                used_by_part_type_1 = PaidResourceUsedByPartType1.from_dict(data)

                return used_by_part_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PaidResourceUsedByPartType1, data)

        used_by_part = _parse_used_by_part(d.pop("used_by_part"))

        staff_attribution = d.pop("staff_attribution")

        staff_attributed_by = d.pop("staff_attributed_by")

        def _parse_staff_attributed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                staff_attributed_at_type_0 = datetime.datetime.fromisoformat(data)

                return staff_attributed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        staff_attributed_at = _parse_staff_attributed_at(d.pop("staff_attributed_at"))

        status = d.pop("status")

        ipv4 = d.pop("ipv4")

        def _parse_paid_until(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_until_type_0 = datetime.date.fromisoformat(data)

                return paid_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        paid_until = _parse_paid_until(d.pop("paid_until"))

        def _parse_size_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        size_bytes = _parse_size_bytes(d.pop("size_bytes"))

        def _parse_object_count(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        object_count = _parse_object_count(d.pop("object_count"))

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        paid_resource = cls(
            id=id,
            source=source,
            account=account,
            kind=kind,
            external_id=external_id,
            name=name,
            monthly_cost_minor=monthly_cost_minor,
            currency=currency,
            state=state,
            used_by=used_by,
            used_by_part=used_by_part,
            staff_attribution=staff_attribution,
            staff_attributed_by=staff_attributed_by,
            staff_attributed_at=staff_attributed_at,
            status=status,
            ipv4=ipv4,
            paid_until=paid_until,
            size_bytes=size_bytes,
            object_count=object_count,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
        )

        paid_resource.additional_properties = d
        return paid_resource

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
