from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.buy_compute_server_add_on_body_access import BuyComputeServerAddOnBodyAccess


T = TypeVar("T", bound="BuyComputeServerAddOnBody")


@_attrs_define
class BuyComputeServerAddOnBody:
    """
    Attributes:
        code (str): The add-on's catalogue code. `bare` records nothing.
        currency (str | Unset): Optional and only CHECKED. The add-on is always priced in the currency the machine is
            billed in (its subscription, or its meter when hourly); a value naming another currency is refused `422`
            (`refusal.compute.addOnBilledInOtherCurrency`) and never converted. Omitted on a machine nothing bills, it
            defaults to USD. ⛔ Frozen onto the assignment at purchase, so a later admin repricing does not move an existing
            customer's bill.
        access (BuyComputeServerAddOnBodyAccess | Unset): One-time root access to the machine, required for any add-on
            whose `applies_at` is `running` or `running_reboot` and ignored for the rest.

            ⛔⛔ **Write-only. Never echoed in a response, never logged, never recorded in an audit entry.** It is stored in
            Vault under a path scoped to this assignment and destroyed the moment the install reaches a terminal state.
            Supply `private_key` **or** `password`, or send `{}` (P3-041, "sign in for me"): with the organisation's web
            terminal on, we sign in with its key as the machine's own account (sudo) and store no secret; with it off, `{}`
            is refused 422 before anything is stored or charged.
    """

    code: str
    currency: str | Unset = UNSET
    access: BuyComputeServerAddOnBodyAccess | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        currency = self.currency

        access: dict[str, Any] | Unset = UNSET
        if not isinstance(self.access, Unset):
            access = self.access.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if access is not UNSET:
            field_dict["access"] = access

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.buy_compute_server_add_on_body_access import BuyComputeServerAddOnBodyAccess  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        currency = d.pop("currency", UNSET)

        _access = d.pop("access", UNSET)
        access: BuyComputeServerAddOnBodyAccess | Unset
        if isinstance(_access, Unset):
            access = UNSET
        else:
            access = BuyComputeServerAddOnBodyAccess.from_dict(_access)

        buy_compute_server_add_on_body = cls(
            code=code,
            currency=currency,
            access=access,
        )

        return buy_compute_server_add_on_body
