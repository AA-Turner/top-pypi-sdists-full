from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ConvertedPurse")


@_attrs_define
class ConvertedPurse:
    """One wallet purse moved across. ⛔ Purses convert independently and a restricted purse stays restricted — converting
    `ai` credit into `general` would quietly widen what the customer may spend it on.

        Attributes:
            purpose (str): The purse (`general`, `ai`). Example: general.
            from_amount_minor (int): What was debited, in minor units of `from_currency` (§2.8).
            from_currency (str):
            to_amount_minor (int): What was granted, in minor units of `to_currency`.
            to_currency (str):
    """

    purpose: str
    from_amount_minor: int
    from_currency: str
    to_amount_minor: int
    to_currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purpose = self.purpose

        from_amount_minor = self.from_amount_minor

        from_currency = self.from_currency

        to_amount_minor = self.to_amount_minor

        to_currency = self.to_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purpose": purpose,
                "from_amount_minor": from_amount_minor,
                "from_currency": from_currency,
                "to_amount_minor": to_amount_minor,
                "to_currency": to_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purpose = d.pop("purpose")

        from_amount_minor = d.pop("from_amount_minor")

        from_currency = d.pop("from_currency")

        to_amount_minor = d.pop("to_amount_minor")

        to_currency = d.pop("to_currency")

        converted_purse = cls(
            purpose=purpose,
            from_amount_minor=from_amount_minor,
            from_currency=from_currency,
            to_amount_minor=to_amount_minor,
            to_currency=to_currency,
        )

        converted_purse.additional_properties = d
        return converted_purse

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
