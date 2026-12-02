from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.build_seo_client_report_response_202_status import BuildSeoClientReportResponse202Status

T = TypeVar("T", bound="BuildSeoClientReportResponse202")


@_attrs_define
class BuildSeoClientReportResponse202:
    """
    Attributes:
        id (UUID):
        status (BuildSeoClientReportResponse202Status):
    """

    id: UUID
    status: BuildSeoClientReportResponse202Status
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = BuildSeoClientReportResponse202Status(d.pop("status"))

        build_seo_client_report_response_202 = cls(
            id=id,
            status=status,
        )

        build_seo_client_report_response_202.additional_properties = d
        return build_seo_client_report_response_202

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
