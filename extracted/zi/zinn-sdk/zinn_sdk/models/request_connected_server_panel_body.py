from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="RequestConnectedServerPanelBody")


@_attrs_define
class RequestConnectedServerPanelBody:
    """
    Attributes:
        consent_version (str):
    """

    consent_version: str

    def to_dict(self) -> dict[str, Any]:
        consent_version = self.consent_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "consent_version": consent_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        consent_version = d.pop("consent_version")

        request_connected_server_panel_body = cls(
            consent_version=consent_version,
        )

        return request_connected_server_panel_body
