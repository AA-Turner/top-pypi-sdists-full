from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_dns_records_dns_advice import MailDnsRecordsDnsAdvice
from ..models.mail_dns_records_dns_host import MailDnsRecordsDnsHost
from ..models.mail_dns_records_dns_hosted import MailDnsRecordsDnsHosted

if TYPE_CHECKING:
    from ..models.mail_dns_record_check import MailDnsRecordCheck


T = TypeVar("T", bound="MailDnsRecords")


@_attrs_define
class MailDnsRecords:
    """Every DNS record one mail domain needs, each checked live.

    Attributes:
        domain (str):
        provider (str):
        dns_hosted (MailDnsRecordsDnsHosted): `ours`: we publish the records. `external`: add them at your DNS provider.
        dns_host (MailDnsRecordsDnsHost): For an `external` domain, the DNS host every nameserver belongs to:
            `cloudflare` (the panel this API has instructions for) or `other`. Empty when the DNS is not external.
        dns_advice (MailDnsRecordsDnsAdvice): For an `external` domain, what the customer may be told to do with their
            DNS: `nameservers` only when our nameservers already serve this domain's zone with its website AND mail records,
            so delegating to us is safe; `keep_dns` for a domain moved in from a partner, whose DNS stays where it is;
            `records` otherwise (add the records where the DNS is now). Empty when the DNS is not external.
        our_nameservers (list[str]): The nameservers to point the domain at, present only when `dns_advice` is
            `nameservers`; empty otherwise.
        nameservers (list[str]):
        records (list[MailDnsRecordCheck]):
        all_ok (bool | None): True when every record is live; null when any could not be checked.
    """

    domain: str
    provider: str
    dns_hosted: MailDnsRecordsDnsHosted
    dns_host: MailDnsRecordsDnsHost
    dns_advice: MailDnsRecordsDnsAdvice
    our_nameservers: list[str]
    nameservers: list[str]
    records: list[MailDnsRecordCheck]
    all_ok: bool | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        provider = self.provider

        dns_hosted = self.dns_hosted.value

        dns_host = self.dns_host.value

        dns_advice = self.dns_advice.value

        our_nameservers = self.our_nameservers

        nameservers = self.nameservers

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        all_ok: bool | None
        all_ok = self.all_ok

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "provider": provider,
                "dns_hosted": dns_hosted,
                "dns_host": dns_host,
                "dns_advice": dns_advice,
                "our_nameservers": our_nameservers,
                "nameservers": nameservers,
                "records": records,
                "all_ok": all_ok,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_dns_record_check import MailDnsRecordCheck  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        provider = d.pop("provider")

        dns_hosted = MailDnsRecordsDnsHosted(d.pop("dns_hosted"))

        dns_host = MailDnsRecordsDnsHost(d.pop("dns_host"))

        dns_advice = MailDnsRecordsDnsAdvice(d.pop("dns_advice"))

        our_nameservers = cast(list[str], d.pop("our_nameservers"))

        nameservers = cast(list[str], d.pop("nameservers"))

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = MailDnsRecordCheck.from_dict(records_item_data)

            records.append(records_item)

        def _parse_all_ok(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        all_ok = _parse_all_ok(d.pop("all_ok"))

        mail_dns_records = cls(
            domain=domain,
            provider=provider,
            dns_hosted=dns_hosted,
            dns_host=dns_host,
            dns_advice=dns_advice,
            our_nameservers=our_nameservers,
            nameservers=nameservers,
            records=records,
            all_ok=all_ok,
        )

        mail_dns_records.additional_properties = d
        return mail_dns_records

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
