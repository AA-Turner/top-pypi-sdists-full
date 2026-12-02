from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_certificate_order import AdminCertificateOrder
    from ..models.admin_certificate_order_summary import AdminCertificateOrderSummary


T = TypeVar("T", bound="AdminCertificateOrderList")


@_attrs_define
class AdminCertificateOrderList:
    """Unpaginated. Same `scanned` caveat as `AdminPanelLicenceList`.

    Attributes:
        data (list[AdminCertificateOrder]):
        summary (AdminCertificateOrderSummary):
    """

    data: list[AdminCertificateOrder]
    summary: AdminCertificateOrderSummary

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
        from ..models.admin_certificate_order import AdminCertificateOrder  # noqa: PLC0415
        from ..models.admin_certificate_order_summary import AdminCertificateOrderSummary  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminCertificateOrder.from_dict(data_item_data)

            data.append(data_item)

        summary = AdminCertificateOrderSummary.from_dict(d.pop("summary"))

        admin_certificate_order_list = cls(
            data=data,
            summary=summary,
        )

        return admin_certificate_order_list
