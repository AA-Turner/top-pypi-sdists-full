from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServiceActionResult")


@_attrs_define
class ComputeServiceActionResult:
    """The outcome of a service action.

    Attributes:
        message (str): The provider's own confirmation sentence — *"Service proftpd.service was stopped successfully."*
            — passed through verbatim, because it is more specific than anything we would substitute for it. Example:
            Service httpd.service was restarted successfully..
    """

    message: str

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        message = d.pop("message")

        compute_service_action_result = cls(
            message=message,
        )

        return compute_service_action_result
