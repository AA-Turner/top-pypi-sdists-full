from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.send_connector_diagnostics_body_report import SendConnectorDiagnosticsBodyReport


T = TypeVar("T", bound="SendConnectorDiagnosticsBody")


@_attrs_define
class SendConnectorDiagnosticsBody:
    """
    Attributes:
        plugin (str): The plugin slug that built the report.
        report (SendConnectorDiagnosticsBodyReport): The report body, as previewed to the customer.
    """

    plugin: str
    report: SendConnectorDiagnosticsBodyReport
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plugin = self.plugin

        report = self.report.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plugin": plugin,
                "report": report,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.send_connector_diagnostics_body_report import SendConnectorDiagnosticsBodyReport  # noqa: PLC0415

        d = dict(src_dict)
        plugin = d.pop("plugin")

        report = SendConnectorDiagnosticsBodyReport.from_dict(d.pop("report"))

        send_connector_diagnostics_body = cls(
            plugin=plugin,
            report=report,
        )

        send_connector_diagnostics_body.additional_properties = d
        return send_connector_diagnostics_body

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
