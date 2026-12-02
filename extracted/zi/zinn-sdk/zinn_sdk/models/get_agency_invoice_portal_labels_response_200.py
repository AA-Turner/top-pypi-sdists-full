from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_agency_invoice_portal_labels_response_200_direction import (
    GetAgencyInvoicePortalLabelsResponse200Direction,
)

if TYPE_CHECKING:
    from ..models.get_agency_invoice_portal_labels_response_200_labels import (
        GetAgencyInvoicePortalLabelsResponse200Labels,
    )


T = TypeVar("T", bound="GetAgencyInvoicePortalLabelsResponse200")


@_attrs_define
class GetAgencyInvoicePortalLabelsResponse200:
    """
    Attributes:
        locale (str):
        direction (GetAgencyInvoicePortalLabelsResponse200Direction):
        labels (GetAgencyInvoicePortalLabelsResponse200Labels):
    """

    locale: str
    direction: GetAgencyInvoicePortalLabelsResponse200Direction
    labels: GetAgencyInvoicePortalLabelsResponse200Labels
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        direction = self.direction.value

        labels = self.labels.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "direction": direction,
                "labels": labels,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_agency_invoice_portal_labels_response_200_labels import (
            GetAgencyInvoicePortalLabelsResponse200Labels,  # noqa: PLC0415
        )

        d = dict(src_dict)
        locale = d.pop("locale")

        direction = GetAgencyInvoicePortalLabelsResponse200Direction(d.pop("direction"))

        labels = GetAgencyInvoicePortalLabelsResponse200Labels.from_dict(d.pop("labels"))

        get_agency_invoice_portal_labels_response_200 = cls(
            locale=locale,
            direction=direction,
            labels=labels,
        )

        get_agency_invoice_portal_labels_response_200.additional_properties = d
        return get_agency_invoice_portal_labels_response_200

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
