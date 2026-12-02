from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_sink_kind import ClientReportSinkKind

T = TypeVar("T", bound="ConnectSeoReportSinkBody")


@_attrs_define
class ConnectSeoReportSinkBody:
    """
    Attributes:
        client_id (UUID):
        kind (ClientReportSinkKind):
    """

    client_id: UUID
    kind: ClientReportSinkKind
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        client_id = str(self.client_id)

        kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "client_id": client_id,
                "kind": kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_id = UUID(d.pop("client_id"))

        kind = ClientReportSinkKind(d.pop("kind"))

        connect_seo_report_sink_body = cls(
            client_id=client_id,
            kind=kind,
        )

        connect_seo_report_sink_body.additional_properties = d
        return connect_seo_report_sink_body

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
