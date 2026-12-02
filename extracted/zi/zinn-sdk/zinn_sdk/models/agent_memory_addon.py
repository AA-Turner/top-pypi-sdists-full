from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agent_memory_addon_renewal import AgentMemoryAddonRenewal

T = TypeVar("T", bound="AgentMemoryAddon")


@_attrs_define
class AgentMemoryAddon:
    """
    Attributes:
        purchase_id (UUID):
        gb (int):
        counts (bool): Whether these GB count today.
        status (str):
        amount_minor (int): The monthly price of this add-on (unit × gb).
        currency (str):
        comp (bool): Given free by Zinn® staff.
        renewal (AgentMemoryAddonRenewal):
        next_charge_on (datetime.date | None):
        created_at (datetime.datetime | None):
    """

    purchase_id: UUID
    gb: int
    counts: bool
    status: str
    amount_minor: int
    currency: str
    comp: bool
    renewal: AgentMemoryAddonRenewal
    next_charge_on: datetime.date | None
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        gb = self.gb

        counts = self.counts

        status = self.status

        amount_minor = self.amount_minor

        currency = self.currency

        comp = self.comp

        renewal = self.renewal.value

        next_charge_on: None | str
        if isinstance(self.next_charge_on, datetime.date):
            next_charge_on = self.next_charge_on.isoformat()
        else:
            next_charge_on = self.next_charge_on

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purchase_id": purchase_id,
                "gb": gb,
                "counts": counts,
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
                "comp": comp,
                "renewal": renewal,
                "next_charge_on": next_charge_on,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        gb = d.pop("gb")

        counts = d.pop("counts")

        status = d.pop("status")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        comp = d.pop("comp")

        renewal = AgentMemoryAddonRenewal(d.pop("renewal"))

        def _parse_next_charge_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_charge_on_type_0 = datetime.date.fromisoformat(data)

                return next_charge_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        next_charge_on = _parse_next_charge_on(d.pop("next_charge_on"))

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

        agent_memory_addon = cls(
            purchase_id=purchase_id,
            gb=gb,
            counts=counts,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
            comp=comp,
            renewal=renewal,
            next_charge_on=next_charge_on,
            created_at=created_at,
        )

        agent_memory_addon.additional_properties = d
        return agent_memory_addon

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
