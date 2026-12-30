from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RetryPolicyResponse")


@_attrs_define
class RetryPolicyResponse:
    """
    Attributes:
        backoff_factor (float): The factor each later attempt multiplies the delay by.
        initial_delay_seconds (float): Seconds before the first retry.
        max_delay_seconds (float): The longest a retry waits, in seconds.
        max_retry_count (int): How many further attempts a failed run may start.
        has_jitter (bool | Unset): Whether the wait is spread across the second half of the computed delay. Default:
            True.
    """

    backoff_factor: float
    initial_delay_seconds: float
    max_delay_seconds: float
    max_retry_count: int
    has_jitter: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        backoff_factor = self.backoff_factor

        initial_delay_seconds = self.initial_delay_seconds

        max_delay_seconds = self.max_delay_seconds

        max_retry_count = self.max_retry_count

        has_jitter = self.has_jitter

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "backoff_factor": backoff_factor,
                "initial_delay_seconds": initial_delay_seconds,
                "max_delay_seconds": max_delay_seconds,
                "max_retry_count": max_retry_count,
            }
        )
        if has_jitter is not UNSET:
            field_dict["has_jitter"] = has_jitter

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        backoff_factor = d.pop("backoff_factor")

        initial_delay_seconds = d.pop("initial_delay_seconds")

        max_delay_seconds = d.pop("max_delay_seconds")

        max_retry_count = d.pop("max_retry_count")

        has_jitter = d.pop("has_jitter", UNSET)

        retry_policy_response = cls(
            backoff_factor=backoff_factor,
            initial_delay_seconds=initial_delay_seconds,
            max_delay_seconds=max_delay_seconds,
            max_retry_count=max_retry_count,
            has_jitter=has_jitter,
        )

        retry_policy_response.additional_properties = d
        return retry_policy_response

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
