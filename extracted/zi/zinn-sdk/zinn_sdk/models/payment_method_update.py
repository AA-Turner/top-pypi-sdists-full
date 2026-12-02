from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_method_update_role import PaymentMethodUpdateRole

T = TypeVar("T", bound="PaymentMethodUpdate")


@_attrs_define
class PaymentMethodUpdate:
    """
    Attributes:
        role (PaymentMethodUpdateRole): Nominate this mandate as the account's `primary` or `backup`, or send `""` to
            clear its role. Roles are **account-wide**: promoting a method demotes whichever method held that slot, and
            nominating the current primary as backup **swaps** the two atomically. Example: primary.
    """

    role: PaymentMethodUpdateRole
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        role = self.role.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "role": role,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        role = PaymentMethodUpdateRole(d.pop("role"))

        payment_method_update = cls(
            role=role,
        )

        payment_method_update.additional_properties = d
        return payment_method_update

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
