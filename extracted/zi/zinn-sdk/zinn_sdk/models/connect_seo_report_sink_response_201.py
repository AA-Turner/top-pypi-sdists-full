from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.client_report_sink import ClientReportSink


T = TypeVar("T", bound="ConnectSeoReportSinkResponse201")


@_attrs_define
class ConnectSeoReportSinkResponse201:
    """
    Attributes:
        sink (ClientReportSink):
        authorize_url (str):
    """

    sink: ClientReportSink
    authorize_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sink = self.sink.to_dict()

        authorize_url = self.authorize_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sink": sink,
                "authorize_url": authorize_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_report_sink import ClientReportSink  # noqa: PLC0415

        d = dict(src_dict)
        sink = ClientReportSink.from_dict(d.pop("sink"))

        authorize_url = d.pop("authorize_url")

        connect_seo_report_sink_response_201 = cls(
            sink=sink,
            authorize_url=authorize_url,
        )

        connect_seo_report_sink_response_201.additional_properties = d
        return connect_seo_report_sink_response_201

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
