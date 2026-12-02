from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.brand_dns_record import BrandDnsRecord
    from ..models.brand_hostname_claim import BrandHostnameClaim


T = TypeVar("T", bound="BrandPanelHostname")


@_attrs_define
class BrandPanelHostname:
    """The hostname your clients sign in at, and whether it is serving yet.

    Attributes:
        hostname (str):
        active (bool): Measured by fetching it, not read off the edge's status. See
            `ResellerBrand.panel_hostname_active`.
        provider_status (str):
        records (list[BrandDnsRecord]):
        errors (list[str] | Unset): The edge's own complaints, verbatim, on the verify response — *"custom hostname does
            not CNAME to this zone"* is a sentence a customer can act on in thirty seconds, where "pending" is one they open
            a ticket about.
        claim (BrandHostnameClaim | None | Unset): The pending ownership claim, or `null` once proven or withdrawn.
    """

    hostname: str
    active: bool
    provider_status: str
    records: list[BrandDnsRecord]
    errors: list[str] | Unset = UNSET
    claim: BrandHostnameClaim | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.brand_hostname_claim import BrandHostnameClaim  # noqa: PLC0415

        hostname = self.hostname

        active = self.active

        provider_status = self.provider_status

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        errors: list[str] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = self.errors

        claim: dict[str, Any] | None | Unset
        if isinstance(self.claim, Unset):
            claim = UNSET
        elif isinstance(self.claim, BrandHostnameClaim):
            claim = self.claim.to_dict()
        else:
            claim = self.claim

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "active": active,
                "provider_status": provider_status,
                "records": records,
            }
        )
        if errors is not UNSET:
            field_dict["errors"] = errors
        if claim is not UNSET:
            field_dict["claim"] = claim

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_dns_record import BrandDnsRecord  # noqa: PLC0415
        from ..models.brand_hostname_claim import BrandHostnameClaim  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        active = d.pop("active")

        provider_status = d.pop("provider_status")

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = BrandDnsRecord.from_dict(records_item_data)

            records.append(records_item)

        errors = cast(list[str], d.pop("errors", UNSET))

        def _parse_claim(data: object) -> BrandHostnameClaim | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                claim_type_0 = BrandHostnameClaim.from_dict(data)

                return claim_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BrandHostnameClaim | None | Unset, data)

        claim = _parse_claim(d.pop("claim", UNSET))

        brand_panel_hostname = cls(
            hostname=hostname,
            active=active,
            provider_status=provider_status,
            records=records,
            errors=errors,
            claim=claim,
        )

        brand_panel_hostname.additional_properties = d
        return brand_panel_hostname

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
