from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.vendor_ip_licence import VendorIpLicence
    from ..models.vendor_licence_summary import VendorLicenceSummary


T = TypeVar("T", bound="VendorLicenceList")


@_attrs_define
class VendorLicenceList:
    """Unpaginated on purpose: this is the list of everything we are billed for, and a page-one view of a bill is how an
    unrecognised charge stays unrecognised.

        Attributes:
            data (list[VendorIpLicence]):
            summary (VendorLicenceSummary): The fleet-wide position from the last reconciliation pass.
    """

    data: list[VendorIpLicence]
    summary: VendorLicenceSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_ip_licence import VendorIpLicence  # noqa: PLC0415
        from ..models.vendor_licence_summary import VendorLicenceSummary  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = VendorIpLicence.from_dict(data_item_data)

            data.append(data_item)

        summary = VendorLicenceSummary.from_dict(d.pop("summary"))

        vendor_licence_list = cls(
            data=data,
            summary=summary,
        )

        vendor_licence_list.additional_properties = d
        return vendor_licence_list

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
