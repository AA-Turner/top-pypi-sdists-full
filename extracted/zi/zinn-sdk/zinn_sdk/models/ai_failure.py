from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiFailure")


@_attrs_define
class AiFailure:
    """One failed provider call, with the provider's own message.

    Attributes:
        occurred_at (datetime.datetime):
        driver (str):
        model (str):
        kind (str): Exception class name, or transport_error. Example: LlmTruncatedError.
        detail (str):
    """

    occurred_at: datetime.datetime
    driver: str
    model: str
    kind: str
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        occurred_at = self.occurred_at.isoformat()

        driver = self.driver

        model = self.model

        kind = self.kind

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "occurred_at": occurred_at,
                "driver": driver,
                "model": model,
                "kind": kind,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        driver = d.pop("driver")

        model = d.pop("model")

        kind = d.pop("kind")

        detail = d.pop("detail")

        ai_failure = cls(
            occurred_at=occurred_at,
            driver=driver,
            model=model,
            kind=kind,
            detail=detail,
        )

        ai_failure.additional_properties = d
        return ai_failure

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
