from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="GetPaymentHoldStatusResponse200")


@_attrs_define
class GetPaymentHoldStatusResponse200:
    """
    Attributes:
        held (bool): True while card and PayPal payments are paused.
    """

    held: bool

    def to_dict(self) -> dict[str, Any]:
        held = self.held

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "held": held,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        held = d.pop("held")

        get_payment_hold_status_response_200 = cls(
            held=held,
        )

        return get_payment_hold_status_response_200
