from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_custom_domain_dns_mode import SiteCustomDomainDnsMode
from ..models.site_custom_domain_status import SiteCustomDomainStatus

if TYPE_CHECKING:
    from ..models.dns_record_plan import DnsRecordPlan


T = TypeVar("T", bound="SiteCustomDomain")


@_attrs_define
class SiteCustomDomain:
    """A hostname bound to the site's deploy target, and its DNS state.

    Attributes:
        hostname (str):
        is_primary (bool):
        status (SiteCustomDomainStatus): The provider's verdict on the binding.
        is_apex (bool): Whether this hostname is the zone apex. An apex cannot hold a CNAME, so its record set is
            provider-specific and sometimes impossible — see `refusal`.
        dns_mode (SiteCustomDomainDnsMode): Which DNS tier this hostname landed on. `unknown` means nothing has been
            attempted yet and must not be rendered as "no action needed". `keep_dns` (Q464): the records are ready, but the
            domain keeps its DNS where it is — a partner moved the site here, or our zone would not carry the e-mail the
            domain receives today — so the customer adds the records at their current DNS and is never asked to change
            nameservers.
        dns_zone (str):
        dns_vendor (str):
        dns_written_at (datetime.datetime | None):
        resolves (bool | None): Three-valued. `true` every wanted record is live, `false` at least one answered and is
            wrong, `null` no check has answered. `null` is not `false`.
        last_checked_at (datetime.datetime | None):
        last_check_detail (str):
        records (list[DnsRecordPlan]):
        refusal (str): Non-empty when no valid record set exists for this hostname at this provider — today, a
            Cloudflare Pages apex on a zone that is not on Cloudflare DNS, because that provider publishes no apex address
            and relies on CNAME flattening.
    """

    hostname: str
    is_primary: bool
    status: SiteCustomDomainStatus
    is_apex: bool
    dns_mode: SiteCustomDomainDnsMode
    dns_zone: str
    dns_vendor: str
    dns_written_at: datetime.datetime | None
    resolves: bool | None
    last_checked_at: datetime.datetime | None
    last_check_detail: str
    records: list[DnsRecordPlan]
    refusal: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        is_primary = self.is_primary

        status = self.status.value

        is_apex = self.is_apex

        dns_mode = self.dns_mode.value

        dns_zone = self.dns_zone

        dns_vendor = self.dns_vendor

        dns_written_at: None | str
        if isinstance(self.dns_written_at, datetime.datetime):
            dns_written_at = self.dns_written_at.isoformat()
        else:
            dns_written_at = self.dns_written_at

        resolves: bool | None
        resolves = self.resolves

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_check_detail = self.last_check_detail

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        refusal = self.refusal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "is_primary": is_primary,
                "status": status,
                "is_apex": is_apex,
                "dns_mode": dns_mode,
                "dns_zone": dns_zone,
                "dns_vendor": dns_vendor,
                "dns_written_at": dns_written_at,
                "resolves": resolves,
                "last_checked_at": last_checked_at,
                "last_check_detail": last_check_detail,
                "records": records,
                "refusal": refusal,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_record_plan import DnsRecordPlan  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        is_primary = d.pop("is_primary")

        status = SiteCustomDomainStatus(d.pop("status"))

        is_apex = d.pop("is_apex")

        dns_mode = SiteCustomDomainDnsMode(d.pop("dns_mode"))

        dns_zone = d.pop("dns_zone")

        dns_vendor = d.pop("dns_vendor")

        def _parse_dns_written_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                dns_written_at_type_0 = datetime.datetime.fromisoformat(data)

                return dns_written_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        dns_written_at = _parse_dns_written_at(d.pop("dns_written_at"))

        def _parse_resolves(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        resolves = _parse_resolves(d.pop("resolves"))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        last_check_detail = d.pop("last_check_detail")

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = DnsRecordPlan.from_dict(records_item_data)

            records.append(records_item)

        refusal = d.pop("refusal")

        site_custom_domain = cls(
            hostname=hostname,
            is_primary=is_primary,
            status=status,
            is_apex=is_apex,
            dns_mode=dns_mode,
            dns_zone=dns_zone,
            dns_vendor=dns_vendor,
            dns_written_at=dns_written_at,
            resolves=resolves,
            last_checked_at=last_checked_at,
            last_check_detail=last_check_detail,
            records=records,
            refusal=refusal,
        )

        site_custom_domain.additional_properties = d
        return site_custom_domain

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
