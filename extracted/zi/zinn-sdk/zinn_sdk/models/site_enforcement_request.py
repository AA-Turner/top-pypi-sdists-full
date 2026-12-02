from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_enforcement_request_status import SiteEnforcementRequestStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteEnforcementRequest")


@_attrs_define
class SiteEnforcementRequest:
    """Which enforcement rung to put the site on, plus the optional staff note (#558).

    Attributes:
        status (SiteEnforcementRequestStatus): The rung. `restricted` leaves the site serving but removes outbound mail,
            cron and every state-changing HTTP method; `suspended` takes it offline; `quarantined` takes it offline and
            disables execution, holding the files as evidence.
        reason (str | Unset):
    """

    status: SiteEnforcementRequestStatus
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = SiteEnforcementRequestStatus(d.pop("status"))

        reason = d.pop("reason", UNSET)

        site_enforcement_request = cls(
            status=status,
            reason=reason,
        )

        site_enforcement_request.additional_properties = d
        return site_enforcement_request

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
