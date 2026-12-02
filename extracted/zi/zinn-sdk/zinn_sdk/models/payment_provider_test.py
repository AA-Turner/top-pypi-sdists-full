from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_provider_mode import PaymentProviderMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.payment_provider_test_values import PaymentProviderTestValues


T = TypeVar("T", bound="PaymentProviderTest")


@_attrs_define
class PaymentProviderTest:
    """A connection test. `values` may hold credentials that have not been saved — testing before storing is the point.

    Attributes:
        mode (PaymentProviderMode): Which credential set. Both are stored per provider; exactly one is enabled, and that
            is the one that charges money.
        values (PaymentProviderTestValues | Unset):
    """

    mode: PaymentProviderMode
    values: PaymentProviderTestValues | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        values: dict[str, Any] | Unset = UNSET
        if not isinstance(self.values, Unset):
            values = self.values.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
            }
        )
        if values is not UNSET:
            field_dict["values"] = values

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.payment_provider_test_values import PaymentProviderTestValues  # noqa: PLC0415

        d = dict(src_dict)
        mode = PaymentProviderMode(d.pop("mode"))

        _values = d.pop("values", UNSET)
        values: PaymentProviderTestValues | Unset
        if isinstance(_values, Unset):
            values = UNSET
        else:
            values = PaymentProviderTestValues.from_dict(_values)

        payment_provider_test = cls(
            mode=mode,
            values=values,
        )

        payment_provider_test.additional_properties = d
        return payment_provider_test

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
