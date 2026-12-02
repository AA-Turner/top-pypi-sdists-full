from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrderLineHold")


@_attrs_define
class OrderLineHold:
    """
    Attributes:
        reason_code (str): Machine reason, e.g. `transfer_auth_code`, `transfer_pending`, `registrant_local_presence`,
            `delivery_failed`.
        message (str): The sentence to show the customer.
        registrar_error (None | str): The registrar's exact refusal and its number, e.g. `Authorization code is invalid
            (code 358)`; `null` when none was recorded. Never contains the code.
        accepts_new_code (bool): `true` only for `transfer_auth_code`: send a new code to the line's `auth-code` route
            and the transfer is retried at once.
    """

    reason_code: str
    message: str
    registrar_error: None | str
    accepts_new_code: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason_code = self.reason_code

        message = self.message

        registrar_error: None | str
        registrar_error = self.registrar_error

        accepts_new_code = self.accepts_new_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason_code": reason_code,
                "message": message,
                "registrar_error": registrar_error,
                "accepts_new_code": accepts_new_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason_code = d.pop("reason_code")

        message = d.pop("message")

        def _parse_registrar_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        registrar_error = _parse_registrar_error(d.pop("registrar_error"))

        accepts_new_code = d.pop("accepts_new_code")

        order_line_hold = cls(
            reason_code=reason_code,
            message=message,
            registrar_error=registrar_error,
            accepts_new_code=accepts_new_code,
        )

        order_line_hold.additional_properties = d
        return order_line_hold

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
