from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EntitlementAllowance")


@_attrs_define
class EntitlementAllowance:
    """One counted entitlement: the cap the plan sold, and how much of it is spent.

    Attributes:
        key (str): The registry key, e.g. `team_seats`. Example: team_seats.
        label (str): The registry's human label for the key. Example: Team member seats.
        used (int): Current consumption, counted across the entitling organization's whole subtree — a reseller's plan
            pays for its clients, so their usage is inside its allowance, exactly as `max_sites` is counted. Example: 3.
        limit (int | None): `-1` unlimited, `>= 0` a real cap, **`null` when the plan states no cap**. Null is not zero
            and must never be rendered as one. Example: 10.
        unlimited (bool): The plan sold "unlimited" explicitly (`limit` is `-1`).
        enforced (bool): A real number governs this allowance. False for both unlimited and unstated — branch on this to
            decide whether to draw a usage bar.
        remaining (int | None): Slots left, never negative; `null` when not enforced. Clamped at zero because a
            downgrade does not delete what the customer already has. Example: 7.
    """

    key: str
    label: str
    used: int
    limit: int | None
    unlimited: bool
    enforced: bool
    remaining: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label = self.label

        used = self.used

        limit: int | None
        limit = self.limit

        unlimited = self.unlimited

        enforced = self.enforced

        remaining: int | None
        remaining = self.remaining

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "used": used,
                "limit": limit,
                "unlimited": unlimited,
                "enforced": enforced,
                "remaining": remaining,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        label = d.pop("label")

        used = d.pop("used")

        def _parse_limit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        limit = _parse_limit(d.pop("limit"))

        unlimited = d.pop("unlimited")

        enforced = d.pop("enforced")

        def _parse_remaining(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        remaining = _parse_remaining(d.pop("remaining"))

        entitlement_allowance = cls(
            key=key,
            label=label,
            used=used,
            limit=limit,
            unlimited=unlimited,
            enforced=enforced,
            remaining=remaining,
        )

        entitlement_allowance.additional_properties = d
        return entitlement_allowance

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
