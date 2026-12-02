from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_provider_code import PaymentProviderCode
from ..models.payment_provider_mode import PaymentProviderMode

T = TypeVar("T", bound="PaymentConfigProvider")


@_attrs_define
class PaymentConfigProvider:
    """
    Attributes:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        mode (PaymentProviderMode): Which credential set. Both are stored per provider; exactly one is enabled, and that
            is the one that charges money.
    """

    code: PaymentProviderCode
    mode: PaymentProviderMode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "mode": mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = PaymentProviderCode(d.pop("code"))

        mode = PaymentProviderMode(d.pop("mode"))

        payment_config_provider = cls(
            code=code,
            mode=mode,
        )

        payment_config_provider.additional_properties = d
        return payment_config_provider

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
