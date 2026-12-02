from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_provider_mode import PaymentProviderMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.payment_provider_write_values import PaymentProviderWriteValues


T = TypeVar("T", bound="PaymentProviderWrite")


@_attrs_define
class PaymentProviderWrite:
    """An operator saving one provider. Keys in `values` are the catalogue's field keys; a key that is **absent** is left
    unchanged, and a key submitted **blank** is cleared.

        Attributes:
            mode (PaymentProviderMode): Which credential set. Both are stored per provider; exactly one is enabled, and that
                is the one that charges money.
            enabled (bool | Unset): Switch this credential set on. Refused (422) while a required field is unset. Default:
                False.
            values (PaymentProviderWriteValues | Unset): Field key → value. Secret values are written to Vault and are never
                returned by any endpoint.
    """

    mode: PaymentProviderMode
    enabled: bool | Unset = False
    values: PaymentProviderWriteValues | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        enabled = self.enabled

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
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if values is not UNSET:
            field_dict["values"] = values

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.payment_provider_write_values import PaymentProviderWriteValues  # noqa: PLC0415

        d = dict(src_dict)
        mode = PaymentProviderMode(d.pop("mode"))

        enabled = d.pop("enabled", UNSET)

        _values = d.pop("values", UNSET)
        values: PaymentProviderWriteValues | Unset
        if isinstance(_values, Unset):
            values = UNSET
        else:
            values = PaymentProviderWriteValues.from_dict(_values)

        payment_provider_write = cls(
            mode=mode,
            enabled=enabled,
            values=values,
        )

        payment_provider_write.additional_properties = d
        return payment_provider_write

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
