from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.abuse_report_detail import AbuseReportDetail


T = TypeVar("T", bound="NotifyAbuseReportOwnerResponse200")


@_attrs_define
class NotifyAbuseReportOwnerResponse200:
    """
    Attributes:
        data (AbuseReportDetail):
        message_sent (str):
    """

    data: AbuseReportDetail
    message_sent: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        message_sent = self.message_sent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "message_sent": message_sent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.abuse_report_detail import AbuseReportDetail  # noqa: PLC0415

        d = dict(src_dict)
        data = AbuseReportDetail.from_dict(d.pop("data"))

        message_sent = d.pop("message_sent")

        notify_abuse_report_owner_response_200 = cls(
            data=data,
            message_sent=message_sent,
        )

        notify_abuse_report_owner_response_200.additional_properties = d
        return notify_abuse_report_owner_response_200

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
