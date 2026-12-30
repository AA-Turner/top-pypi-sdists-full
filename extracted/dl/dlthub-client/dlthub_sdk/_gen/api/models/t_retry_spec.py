from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TRetrySpec")


@_attrs_define
class TRetrySpec:
    """
    Attributes:
        max_retries (int):
        backoff (float | int | Unset):
        initial_delay (float | int | Unset):
        jitter (bool | Unset):
        max_delay (float | int | Unset):
    """

    max_retries: int
    backoff: float | int | Unset = UNSET
    initial_delay: float | int | Unset = UNSET
    jitter: bool | Unset = UNSET
    max_delay: float | int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        max_retries = self.max_retries

        backoff: float | int | Unset
        if isinstance(self.backoff, Unset):
            backoff = UNSET
        else:
            backoff = self.backoff

        initial_delay: float | int | Unset
        if isinstance(self.initial_delay, Unset):
            initial_delay = UNSET
        else:
            initial_delay = self.initial_delay

        jitter = self.jitter

        max_delay: float | int | Unset
        if isinstance(self.max_delay, Unset):
            max_delay = UNSET
        else:
            max_delay = self.max_delay

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "max_retries": max_retries,
            }
        )
        if backoff is not UNSET:
            field_dict["backoff"] = backoff
        if initial_delay is not UNSET:
            field_dict["initial_delay"] = initial_delay
        if jitter is not UNSET:
            field_dict["jitter"] = jitter
        if max_delay is not UNSET:
            field_dict["max_delay"] = max_delay

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        max_retries = d.pop("max_retries")

        def _parse_backoff(data: object) -> float | int | Unset:
            if isinstance(data, Unset):
                return data
            return cast(float | int | Unset, data)

        backoff = _parse_backoff(d.pop("backoff", UNSET))

        def _parse_initial_delay(data: object) -> float | int | Unset:
            if isinstance(data, Unset):
                return data
            return cast(float | int | Unset, data)

        initial_delay = _parse_initial_delay(d.pop("initial_delay", UNSET))

        jitter = d.pop("jitter", UNSET)

        def _parse_max_delay(data: object) -> float | int | Unset:
            if isinstance(data, Unset):
                return data
            return cast(float | int | Unset, data)

        max_delay = _parse_max_delay(d.pop("max_delay", UNSET))

        t_retry_spec = cls(
            max_retries=max_retries,
            backoff=backoff,
            initial_delay=initial_delay,
            jitter=jitter,
            max_delay=max_delay,
        )

        t_retry_spec.additional_properties = d
        return t_retry_spec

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
