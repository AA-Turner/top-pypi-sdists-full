from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PaymentFormFailureRecorded")


@_attrs_define
class PaymentFormFailureRecorded:
    """
    Attributes:
        recorded (bool): Always true — the failure was logged and counted.
        funnel_signalled (bool): Whether a card-required trial funnel was open for this organization and was told (it
            then reports the failure as `card_form` with this reason).
    """

    recorded: bool
    funnel_signalled: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recorded = self.recorded

        funnel_signalled = self.funnel_signalled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recorded": recorded,
                "funnel_signalled": funnel_signalled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recorded = d.pop("recorded")

        funnel_signalled = d.pop("funnel_signalled")

        payment_form_failure_recorded = cls(
            recorded=recorded,
            funnel_signalled=funnel_signalled,
        )

        payment_form_failure_recorded.additional_properties = d
        return payment_form_failure_recorded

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
