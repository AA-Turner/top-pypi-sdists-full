from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.wholesale_rate_scope import WholesaleRateScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="WholesaleRate")


@_attrs_define
class WholesaleRate:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        scope (WholesaleRateScope):
        discount_bps (int): Basis points off Zinn®'s list price. 2500 = 25% off, i.e. the reseller pays 75%. Never a
            float — the same rule as money.
        effective_from (datetime.date):
        created_at (datetime.datetime):
        program_id (None | Unset | UUID):
        product_line_id (None | Unset | UUID):
        plan_id (None | Unset | UUID):
        effective_to (datetime.date | None | Unset):
        note (str | Unset):
    """

    id: UUID
    scope: WholesaleRateScope
    discount_bps: int
    effective_from: datetime.date
    created_at: datetime.datetime
    program_id: None | Unset | UUID = UNSET
    product_line_id: None | Unset | UUID = UNSET
    plan_id: None | Unset | UUID = UNSET
    effective_to: datetime.date | None | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        scope = self.scope.value

        discount_bps = self.discount_bps

        effective_from = self.effective_from.isoformat()

        created_at = self.created_at.isoformat()

        program_id: None | str | Unset
        if isinstance(self.program_id, Unset):
            program_id = UNSET
        elif isinstance(self.program_id, UUID):
            program_id = str(self.program_id)
        else:
            program_id = self.program_id

        product_line_id: None | str | Unset
        if isinstance(self.product_line_id, Unset):
            product_line_id = UNSET
        elif isinstance(self.product_line_id, UUID):
            product_line_id = str(self.product_line_id)
        else:
            product_line_id = self.product_line_id

        plan_id: None | str | Unset
        if isinstance(self.plan_id, Unset):
            plan_id = UNSET
        elif isinstance(self.plan_id, UUID):
            plan_id = str(self.plan_id)
        else:
            plan_id = self.plan_id

        effective_to: None | str | Unset
        if isinstance(self.effective_to, Unset):
            effective_to = UNSET
        elif isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "scope": scope,
                "discount_bps": discount_bps,
                "effective_from": effective_from,
                "created_at": created_at,
            }
        )
        if program_id is not UNSET:
            field_dict["program_id"] = program_id
        if product_line_id is not UNSET:
            field_dict["product_line_id"] = product_line_id
        if plan_id is not UNSET:
            field_dict["plan_id"] = plan_id
        if effective_to is not UNSET:
            field_dict["effective_to"] = effective_to
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        scope = WholesaleRateScope(d.pop("scope"))

        discount_bps = d.pop("discount_bps")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_program_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                program_id_type_0 = UUID(data)

                return program_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        program_id = _parse_program_id(d.pop("program_id", UNSET))

        def _parse_product_line_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                product_line_id_type_0 = UUID(data)

                return product_line_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        product_line_id = _parse_product_line_id(d.pop("product_line_id", UNSET))

        def _parse_plan_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                plan_id_type_0 = UUID(data)

                return plan_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        plan_id = _parse_plan_id(d.pop("plan_id", UNSET))

        def _parse_effective_to(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_to_type_0 = datetime.date.fromisoformat(data)

                return effective_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        effective_to = _parse_effective_to(d.pop("effective_to", UNSET))

        note = d.pop("note", UNSET)

        wholesale_rate = cls(
            id=id,
            scope=scope,
            discount_bps=discount_bps,
            effective_from=effective_from,
            created_at=created_at,
            program_id=program_id,
            product_line_id=product_line_id,
            plan_id=plan_id,
            effective_to=effective_to,
            note=note,
        )

        wholesale_rate.additional_properties = d
        return wholesale_rate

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
