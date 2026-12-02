from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.withdraw_order_payment_attempt_response_200_step import WithdrawOrderPaymentAttemptResponse200Step

T = TypeVar("T", bound="WithdrawOrderPaymentAttemptResponse200")


@_attrs_define
class WithdrawOrderPaymentAttemptResponse200:
    """
    Attributes:
        withdrawn (int):
        step (WithdrawOrderPaymentAttemptResponse200Step):
    """

    withdrawn: int
    step: WithdrawOrderPaymentAttemptResponse200Step
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        withdrawn = self.withdrawn

        step = self.step.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "withdrawn": withdrawn,
                "step": step,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        withdrawn = d.pop("withdrawn")

        step = WithdrawOrderPaymentAttemptResponse200Step(d.pop("step"))

        withdraw_order_payment_attempt_response_200 = cls(
            withdrawn=withdrawn,
            step=step,
        )

        withdraw_order_payment_attempt_response_200.additional_properties = d
        return withdraw_order_payment_attempt_response_200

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
