from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_ads_cross_budget_body_mode import SetAdsCrossBudgetBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAdsCrossBudgetBody")


@_attrs_define
class SetAdsCrossBudgetBody:
    """
    Attributes:
        ceiling_minor (int | None): Integer minor units of `currency` (§2.8).
        org_id (UUID | Unset):
        currency (str | Unset): ISO 4217
        mode (SetAdsCrossBudgetBodyMode | Unset):
    """

    ceiling_minor: int | None
    org_id: UUID | Unset = UNSET
    currency: str | Unset = UNSET
    mode: SetAdsCrossBudgetBodyMode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ceiling_minor: int | None
        ceiling_minor = self.ceiling_minor

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        currency = self.currency

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ceiling_minor": ceiling_minor,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if currency is not UNSET:
            field_dict["currency"] = currency
        if mode is not UNSET:
            field_dict["mode"] = mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ceiling_minor = _parse_ceiling_minor(d.pop("ceiling_minor"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        currency = d.pop("currency", UNSET)

        _mode = d.pop("mode", UNSET)
        mode: SetAdsCrossBudgetBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = SetAdsCrossBudgetBodyMode(_mode)

        set_ads_cross_budget_body = cls(
            ceiling_minor=ceiling_minor,
            org_id=org_id,
            currency=currency,
            mode=mode,
        )

        set_ads_cross_budget_body.additional_properties = d
        return set_ads_cross_budget_body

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
