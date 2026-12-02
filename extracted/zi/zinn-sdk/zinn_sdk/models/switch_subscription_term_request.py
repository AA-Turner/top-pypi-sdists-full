from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.switch_subscription_term_request_interval import SwitchSubscriptionTermRequestInterval
from ..types import UNSET, Unset

T = TypeVar("T", bound="SwitchSubscriptionTermRequest")


@_attrs_define
class SwitchSubscriptionTermRequest:
    """
    Attributes:
        interval (SwitchSubscriptionTermRequestInterval):
        expected_total_minor (int | Unset): The total the customer was shown; a moved quote is refused, nothing charged.
    """

    interval: SwitchSubscriptionTermRequestInterval
    expected_total_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        interval = self.interval.value

        expected_total_minor = self.expected_total_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "interval": interval,
            }
        )
        if expected_total_minor is not UNSET:
            field_dict["expected_total_minor"] = expected_total_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        interval = SwitchSubscriptionTermRequestInterval(d.pop("interval"))

        expected_total_minor = d.pop("expected_total_minor", UNSET)

        switch_subscription_term_request = cls(
            interval=interval,
            expected_total_minor=expected_total_minor,
        )

        switch_subscription_term_request.additional_properties = d
        return switch_subscription_term_request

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
