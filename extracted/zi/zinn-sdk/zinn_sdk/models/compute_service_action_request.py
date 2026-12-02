from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_service_action_request_action import ComputeServiceActionRequestAction

T = TypeVar("T", bound="ComputeServiceActionRequest")


@_attrs_define
class ComputeServiceActionRequest:
    """What to do to one service inside the machine.

    Attributes:
        unit (str): The service unit to act on, exactly as `listComputeServerServices` reports it (`httpd.service`,
            `mariadb.service`, `proftpd.service`).

            ⛔ Must be a unit the machine is **currently running**. The engine checks this against the live list before
            acting, so a unit the customer was never shown - `sshd.service`, a firewall - is refused rather than stopped.
            Example: httpd.service.
        action (ComputeServiceActionRequestAction): ⛔ A closed vocabulary. `reload`, `enable` and `disable` are
            deliberately absent: they have never been proven against a provider, and a verb we have not proven is a button
            that may do nothing.
    """

    unit: str
    action: ComputeServiceActionRequestAction

    def to_dict(self) -> dict[str, Any]:
        unit = self.unit

        action = self.action.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "unit": unit,
                "action": action,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        unit = d.pop("unit")

        action = ComputeServiceActionRequestAction(d.pop("action"))

        compute_service_action_request = cls(
            unit=unit,
            action=action,
        )

        return compute_service_action_request
