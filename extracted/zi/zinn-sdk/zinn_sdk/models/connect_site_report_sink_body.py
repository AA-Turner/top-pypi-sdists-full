from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_sink_kind import ClientReportSinkKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectSiteReportSinkBody")


@_attrs_define
class ConnectSiteReportSinkBody:
    """
    Attributes:
        kind (ClientReportSinkKind):
        return_url (str | Unset):
    """

    kind: ClientReportSinkKind
    return_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        return_url = self.return_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if return_url is not UNSET:
            field_dict["return_url"] = return_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = ClientReportSinkKind(d.pop("kind"))

        return_url = d.pop("return_url", UNSET)

        connect_site_report_sink_body = cls(
            kind=kind,
            return_url=return_url,
        )

        connect_site_report_sink_body.additional_properties = d
        return connect_site_report_sink_body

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
