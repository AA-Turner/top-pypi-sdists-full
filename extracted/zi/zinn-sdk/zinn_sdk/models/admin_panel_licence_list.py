from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_panel_licence import AdminPanelLicence
    from ..models.admin_panel_licence_summary import AdminPanelLicenceSummary


T = TypeVar("T", bound="AdminPanelLicenceList")


@_attrs_define
class AdminPanelLicenceList:
    """Unpaginated. ⛔ `summary.scanned` is what makes a zero readable: an RLS-blinded read and a platform with no licences
    both report `failed: 0`, and only `scanned` tells them apart.

        Attributes:
            data (list[AdminPanelLicence]):
            summary (AdminPanelLicenceSummary):
    """

    data: list[AdminPanelLicence]
    summary: AdminPanelLicenceSummary

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_panel_licence import AdminPanelLicence  # noqa: PLC0415
        from ..models.admin_panel_licence_summary import AdminPanelLicenceSummary  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminPanelLicence.from_dict(data_item_data)

            data.append(data_item)

        summary = AdminPanelLicenceSummary.from_dict(d.pop("summary"))

        admin_panel_licence_list = cls(
            data=data,
            summary=summary,
        )

        return admin_panel_licence_list
