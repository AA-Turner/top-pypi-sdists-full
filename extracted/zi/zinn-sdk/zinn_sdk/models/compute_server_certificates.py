from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_certificates_reason import ComputeServerCertificatesReason

if TYPE_CHECKING:
    from ..models.compute_server_certificates_counts import ComputeServerCertificatesCounts
    from ..models.compute_server_certificates_sites_item import ComputeServerCertificatesSitesItem


T = TypeVar("T", bound="ComputeServerCertificates")


@_attrs_define
class ComputeServerCertificates:
    """
    Attributes:
        managed (bool):
        reason (ComputeServerCertificatesReason):
        counts (ComputeServerCertificatesCounts):
        sites (list[ComputeServerCertificatesSitesItem]):
    """

    managed: bool
    reason: ComputeServerCertificatesReason
    counts: ComputeServerCertificatesCounts
    sites: list[ComputeServerCertificatesSitesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        reason = self.reason.value

        counts = self.counts.to_dict()

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "managed": managed,
                "reason": reason,
                "counts": counts,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_certificates_counts import ComputeServerCertificatesCounts  # noqa: PLC0415
        from ..models.compute_server_certificates_sites_item import ComputeServerCertificatesSitesItem  # noqa: PLC0415

        d = dict(src_dict)
        managed = d.pop("managed")

        reason = ComputeServerCertificatesReason(d.pop("reason"))

        counts = ComputeServerCertificatesCounts.from_dict(d.pop("counts"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = ComputeServerCertificatesSitesItem.from_dict(sites_item_data)

            sites.append(sites_item)

        compute_server_certificates = cls(
            managed=managed,
            reason=reason,
            counts=counts,
            sites=sites,
        )

        compute_server_certificates.additional_properties = d
        return compute_server_certificates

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
