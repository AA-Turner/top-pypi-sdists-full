from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="InstallPanelLicenceBody")


@_attrs_define
class InstallPanelLicenceBody:
    """
    Attributes:
        licence_id (UUID): A licence this organisation holds.
    """

    licence_id: UUID

    def to_dict(self) -> dict[str, Any]:
        licence_id = str(self.licence_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "licence_id": licence_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        licence_id = UUID(d.pop("licence_id"))

        install_panel_licence_body = cls(
            licence_id=licence_id,
        )

        return install_panel_licence_body
