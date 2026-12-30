from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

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
        accepts_new_registrant (bool | Unset): `true` only for `registrant_local_presence` on a transfer: the account
            owner can name a new owner with `requestOrderLineRegistrantChange`.
        registrant_confirmation_pending (bool | Unset): A new owner was asked for and its mailed link can still be
            confirmed.
    """

    reason_code: str
    message: str
    registrar_error: None | str
    accepts_new_code: bool
    accepts_new_registrant: bool | Unset = UNSET
    registrant_confirmation_pending: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason_code = self.reason_code

        message = self.message

        registrar_error: None | str
        registrar_error = self.registrar_error

        accepts_new_code = self.accepts_new_code

        accepts_new_registrant = self.accepts_new_registrant

        registrant_confirmation_pending = self.registrant_confirmation_pending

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
        if accepts_new_registrant is not UNSET:
            field_dict["accepts_new_registrant"] = accepts_new_registrant
        if registrant_confirmation_pending is not UNSET:
            field_dict["registrant_confirmation_pending"] = registrant_confirmation_pending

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

        accepts_new_registrant = d.pop("accepts_new_registrant", UNSET)

        registrant_confirmation_pending = d.pop("registrant_confirmation_pending", UNSET)

        order_line_hold = cls(
            reason_code=reason_code,
            message=message,
            registrar_error=registrar_error,
            accepts_new_code=accepts_new_code,
            accepts_new_registrant=accepts_new_registrant,
            registrant_confirmation_pending=registrant_confirmation_pending,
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
