from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_ads_brief_body_mode import SetAdsBriefBodyMode
from ..models.set_ads_brief_body_objective import SetAdsBriefBodyObjective
from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAdsBriefBody")


@_attrs_define
class SetAdsBriefBody:
    """
    Attributes:
        objective (SetAdsBriefBodyObjective):
        budget_minor (int): The monthly budget, integer minor units of `currency` (§2.8).
        currency (str): ISO 4217
        org_id (UUID | Unset):
        target (int | None | Unset): `leads` — a cost per conversion in minor units; `revenue` — a ROAS in %.
        test_share_pct (int | Unset): The share the networks with no measured return test with (recommended 10).
        mode (SetAdsBriefBodyMode | Unset):
    """

    objective: SetAdsBriefBodyObjective
    budget_minor: int
    currency: str
    org_id: UUID | Unset = UNSET
    target: int | None | Unset = UNSET
    test_share_pct: int | Unset = UNSET
    mode: SetAdsBriefBodyMode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        objective = self.objective.value

        budget_minor = self.budget_minor

        currency = self.currency

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        target: int | None | Unset
        if isinstance(self.target, Unset):
            target = UNSET
        else:
            target = self.target

        test_share_pct = self.test_share_pct

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "objective": objective,
                "budget_minor": budget_minor,
                "currency": currency,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if target is not UNSET:
            field_dict["target"] = target
        if test_share_pct is not UNSET:
            field_dict["test_share_pct"] = test_share_pct
        if mode is not UNSET:
            field_dict["mode"] = mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        objective = SetAdsBriefBodyObjective(d.pop("objective"))

        budget_minor = d.pop("budget_minor")

        currency = d.pop("currency")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        def _parse_target(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        target = _parse_target(d.pop("target", UNSET))

        test_share_pct = d.pop("test_share_pct", UNSET)

        _mode = d.pop("mode", UNSET)
        mode: SetAdsBriefBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = SetAdsBriefBodyMode(_mode)

        set_ads_brief_body = cls(
            objective=objective,
            budget_minor=budget_minor,
            currency=currency,
            org_id=org_id,
            target=target,
            test_share_pct=test_share_pct,
            mode=mode,
        )

        set_ads_brief_body.additional_properties = d
        return set_ads_brief_body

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
