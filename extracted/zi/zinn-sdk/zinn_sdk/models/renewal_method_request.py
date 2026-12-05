from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.renewal_method_request_method import RenewalMethodRequestMethod
from ..models.renewal_method_request_mode import RenewalMethodRequestMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="RenewalMethodRequest")


@_attrs_define
class RenewalMethodRequest:
    """
    Attributes:
        mode (RenewalMethodRequestMode): Renew automatically, or pay each renewal by hand and keep the plan.
        method (RenewalMethodRequestMethod | Unset): Required when `mode` is `auto` (`card` or `paypal`). `crypto` is
            accepted with either mode and always stored by hand (a crypto link with each renewal invoice); other methods are
            ignored when `by_hand`.
        change_account (bool | Unset): With `method` `paypal`, cancel the current agreement and approve a new PayPal
            account. Default: False.
        email (str | Unset): With `method` `crypto`, where the renewal links are e-mailed (defaults to the billing
            e-mail).
        payment_method_id (None | Unset | UUID): With `method` `card` only (`422` otherwise): which of this account's
            saved cards pays this plan; null switches back to the primary; omitted keeps the current choice. A card that is
            not this account's active, chargeable card is refused `422` `PAYMENT_METHOD_NOT_USABLE` before anything changes.
            Moving the plan to PayPal or crypto clears it.
    """

    mode: RenewalMethodRequestMode
    method: RenewalMethodRequestMethod | Unset = UNSET
    change_account: bool | Unset = False
    email: str | Unset = UNSET
    payment_method_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        method: str | Unset = UNSET
        if not isinstance(self.method, Unset):
            method = self.method.value

        change_account = self.change_account

        email = self.email

        payment_method_id: None | str | Unset
        if isinstance(self.payment_method_id, Unset):
            payment_method_id = UNSET
        elif isinstance(self.payment_method_id, UUID):
            payment_method_id = str(self.payment_method_id)
        else:
            payment_method_id = self.payment_method_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "mode": mode,
            }
        )
        if method is not UNSET:
            field_dict["method"] = method
        if change_account is not UNSET:
            field_dict["change_account"] = change_account
        if email is not UNSET:
            field_dict["email"] = email
        if payment_method_id is not UNSET:
            field_dict["payment_method_id"] = payment_method_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = RenewalMethodRequestMode(d.pop("mode"))

        _method = d.pop("method", UNSET)
        method: RenewalMethodRequestMethod | Unset
        if isinstance(_method, Unset):
            method = UNSET
        else:
            method = RenewalMethodRequestMethod(_method)

        change_account = d.pop("change_account", UNSET)

        email = d.pop("email", UNSET)

        def _parse_payment_method_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                payment_method_id_type_0 = UUID(data)

                return payment_method_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        payment_method_id = _parse_payment_method_id(d.pop("payment_method_id", UNSET))

        renewal_method_request = cls(
            mode=mode,
            method=method,
            change_account=change_account,
            email=email,
            payment_method_id=payment_method_id,
        )

        return renewal_method_request
