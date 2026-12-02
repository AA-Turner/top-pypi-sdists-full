from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ops_alert import OpsAlert


T = TypeVar("T", bound="AcknowledgeOpsAlertResponse200")


@_attrs_define
class AcknowledgeOpsAlertResponse200:
    """
    Attributes:
        data (OpsAlert): One monitored condition in the operator alert inbox (s1014 L02, owner 2026-10-14 "Our own
            system"). Open while the reporting monitor says it is unhealthy, resolved when it reports `ok`. One row per
            `marker` for the condition's whole life: a recurrence REOPENS it (`times_opened` grows) instead of creating a
            new one. `body` is Markdown exactly as the monitor wrote it; clients render it escape-first, never as raw HTML.
    """

    data: OpsAlert
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ops_alert import OpsAlert  # noqa: PLC0415

        d = dict(src_dict)
        data = OpsAlert.from_dict(d.pop("data"))

        acknowledge_ops_alert_response_200 = cls(
            data=data,
        )

        acknowledge_ops_alert_response_200.additional_properties = d
        return acknowledge_ops_alert_response_200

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
