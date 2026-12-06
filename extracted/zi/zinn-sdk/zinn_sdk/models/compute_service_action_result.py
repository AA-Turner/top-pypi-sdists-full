from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_server_service import ComputeServerService


T = TypeVar("T", bound="ComputeServiceActionResult")


@_attrs_define
class ComputeServiceActionResult:
    """The outcome of a service action.

    Attributes:
        message (str): The provider's own confirmation sentence — *"Service proftpd.service was stopped successfully."*
            — passed through verbatim, because it is more specific than anything we would substitute for it. Empty on a
            machine the Zinn® panel runs, whose outcome is `service` instead. Example: Service httpd.service was restarted
            successfully..
        service (ComputeServerService | Unset): One service unit running inside a machine.
    """

    message: str
    service: ComputeServerService | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        service: dict[str, Any] | Unset = UNSET
        if not isinstance(self.service, Unset):
            service = self.service.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "message": message,
            }
        )
        if service is not UNSET:
            field_dict["service"] = service

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_service import ComputeServerService  # noqa: PLC0415

        d = dict(src_dict)
        message = d.pop("message")

        _service = d.pop("service", UNSET)
        service: ComputeServerService | Unset
        if isinstance(_service, Unset):
            service = UNSET
        else:
            service = ComputeServerService.from_dict(_service)

        compute_service_action_result = cls(
            message=message,
            service=service,
        )

        return compute_service_action_result
