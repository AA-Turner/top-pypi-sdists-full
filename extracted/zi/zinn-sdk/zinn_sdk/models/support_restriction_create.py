from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_restriction_scope import SupportRestrictionScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="SupportRestrictionCreate")


@_attrs_define
class SupportRestrictionCreate:
    """
    Attributes:
        reason (str):
        scope (SupportRestrictionScope | Unset): `new_tickets` stops an organization opening new tickets but **leaves
            replies working** — cutting a customer out of a thread staff are actively working strands them mid-incident.
            `all` stops both, for abuse rather than volume. Default: SupportRestrictionScope.NEW_TICKETS.
        duration_hours (int | None | Unset): ⛔ `null` means permanent. Default: 24.
    """

    reason: str
    scope: SupportRestrictionScope | Unset = SupportRestrictionScope.NEW_TICKETS
    duration_hours: int | None | Unset = 24
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        scope: str | Unset = UNSET
        if not isinstance(self.scope, Unset):
            scope = self.scope.value

        duration_hours: int | None | Unset
        if isinstance(self.duration_hours, Unset):
            duration_hours = UNSET
        else:
            duration_hours = self.duration_hours

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
            }
        )
        if scope is not UNSET:
            field_dict["scope"] = scope
        if duration_hours is not UNSET:
            field_dict["duration_hours"] = duration_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        _scope = d.pop("scope", UNSET)
        scope: SupportRestrictionScope | Unset
        if isinstance(_scope, Unset):
            scope = UNSET
        else:
            scope = SupportRestrictionScope(_scope)

        def _parse_duration_hours(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_hours = _parse_duration_hours(d.pop("duration_hours", UNSET))

        support_restriction_create = cls(
            reason=reason,
            scope=scope,
            duration_hours=duration_hours,
        )

        support_restriction_create.additional_properties = d
        return support_restriction_create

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
