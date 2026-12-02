from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_custom_domain_dns_mode import SiteCustomDomainDnsMode

if TYPE_CHECKING:
    from ..models.dns_record_check import DnsRecordCheck
    from ..models.dns_record_plan import DnsRecordPlan


T = TypeVar("T", bound="SiteCustomDomainDns")


@_attrs_define
class SiteCustomDomainDns:
    """The outcome of publishing (or checking) one hostname's records.

    Attributes:
        hostname (str):
        mode (SiteCustomDomainDnsMode):
        zone (str):
        vendor (str):
        detail (str):
        nameservers (list[str]): Populated only in `nameservers` mode — the zone is built and the records are in it, and
            setting these at the registrar is the one thing left to do.
        records (list[DnsRecordPlan]):
        checks (list[DnsRecordCheck]):
        resolves (bool | None):
    """

    hostname: str
    mode: SiteCustomDomainDnsMode
    zone: str
    vendor: str
    detail: str
    nameservers: list[str]
    records: list[DnsRecordPlan]
    checks: list[DnsRecordCheck]
    resolves: bool | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        mode = self.mode.value

        zone = self.zone

        vendor = self.vendor

        detail = self.detail

        nameservers = self.nameservers

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        resolves: bool | None
        resolves = self.resolves

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "mode": mode,
                "zone": zone,
                "vendor": vendor,
                "detail": detail,
                "nameservers": nameservers,
                "records": records,
                "checks": checks,
                "resolves": resolves,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_record_check import DnsRecordCheck  # noqa: PLC0415
        from ..models.dns_record_plan import DnsRecordPlan  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        mode = SiteCustomDomainDnsMode(d.pop("mode"))

        zone = d.pop("zone")

        vendor = d.pop("vendor")

        detail = d.pop("detail")

        nameservers = cast(list[str], d.pop("nameservers"))

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = DnsRecordPlan.from_dict(records_item_data)

            records.append(records_item)

        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = DnsRecordCheck.from_dict(checks_item_data)

            checks.append(checks_item)

        def _parse_resolves(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        resolves = _parse_resolves(d.pop("resolves"))

        site_custom_domain_dns = cls(
            hostname=hostname,
            mode=mode,
            zone=zone,
            vendor=vendor,
            detail=detail,
            nameservers=nameservers,
            records=records,
            checks=checks,
            resolves=resolves,
        )

        site_custom_domain_dns.additional_properties = d
        return site_custom_domain_dns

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
