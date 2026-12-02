from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.brand_dns_record import BrandDnsRecord


T = TypeVar("T", bound="BrandSendingDomain")


@_attrs_define
class BrandSendingDomain:
    """The domain your clients' e-mail is sent from, and where it is in verification.

    ⛔ Until `verified` is true the platform sender is used. That is deliberate: mail from an unverified domain does not
    arrive, so treating "they typed it" as "it works" is how a reseller's clients silently stop being told their card
    was declined.

        Attributes:
            domain (str):
            verified (bool): The mail provider's answer. Never inferred from `domain` being set.
            provider (str):
            provider_status (str): The provider's raw status word, for display. Never branch on it.
            records (list[BrandDnsRecord]):
    """

    domain: str
    verified: bool
    provider: str
    provider_status: str
    records: list[BrandDnsRecord]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        verified = self.verified

        provider = self.provider

        provider_status = self.provider_status

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "verified": verified,
                "provider": provider,
                "provider_status": provider_status,
                "records": records,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_dns_record import BrandDnsRecord  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        verified = d.pop("verified")

        provider = d.pop("provider")

        provider_status = d.pop("provider_status")

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = BrandDnsRecord.from_dict(records_item_data)

            records.append(records_item)

        brand_sending_domain = cls(
            domain=domain,
            verified=verified,
            provider=provider,
            provider_status=provider_status,
            records=records,
        )

        brand_sending_domain.additional_properties = d
        return brand_sending_domain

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
