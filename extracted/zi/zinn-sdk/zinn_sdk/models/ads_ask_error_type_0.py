from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsAskErrorType0")


@_attrs_define
class AdsAskErrorType0:
    """
    Attributes:
        code (str | Unset):
        can_buy (bool | Unset):
        reason (str | Unset):
        failure (VendorFailure | Unset): One vendor failure, in the shape every AI surface renders. ⚖️ `CLAUDE.md` §57,
            owner ruling 2026-09-03: when an AI call fails, tell the customer whether the **provider** is down or whether
            **their own** account with that provider needs attention, and link that provider's own status board in a new
            tab.

            ⛔⛔ The vendor is named only when the CUSTOMER chose it — an AI provider they may hold the key for, their Stripe,
            their Xero, their own mail server. The suppliers *we* chose (hosting, compute, CDN, network) are never named:
            the customer bought hosting and never picked them, so naming one leaks our supply chain, teaches them a vendor
            to blame, and gives them nothing they can act on. The registry behind this is default-deny, so an unregistered
            vendor is silent rather than exposed.
    """

    code: str | Unset = UNSET
    can_buy: bool | Unset = UNSET
    reason: str | Unset = UNSET
    failure: VendorFailure | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        can_buy = self.can_buy

        reason = self.reason

        failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.failure, Unset):
            failure = self.failure.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if code is not UNSET:
            field_dict["code"] = code
        if can_buy is not UNSET:
            field_dict["can_buy"] = can_buy
        if reason is not UNSET:
            field_dict["reason"] = reason
        if failure is not UNSET:
            field_dict["failure"] = failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code", UNSET)

        can_buy = d.pop("can_buy", UNSET)

        reason = d.pop("reason", UNSET)

        _failure = d.pop("failure", UNSET)
        failure: VendorFailure | Unset
        if isinstance(_failure, Unset):
            failure = UNSET
        else:
            failure = VendorFailure.from_dict(_failure)

        ads_ask_error_type_0 = cls(
            code=code,
            can_buy=can_buy,
            reason=reason,
            failure=failure,
        )

        ads_ask_error_type_0.additional_properties = d
        return ads_ask_error_type_0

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
