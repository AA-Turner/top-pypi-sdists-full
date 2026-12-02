from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_health_status import EmailMarketingSenderHealthStatus

if TYPE_CHECKING:
    from ..models.email_marketing_sender_health_findings_item import EmailMarketingSenderHealthFindingsItem


T = TypeVar("T", bound="EmailMarketingSenderHealth")


@_attrs_define
class EmailMarketingSenderHealth:
    """One DNS + reputation check of a sending domain (SPF, DKIM, DMARC, MX, PTR, BIMI, MTA-STS, TLS-RPT, DNS blocklists;
    docs/1052 §3.2c). `blind` means we could not ask and is never read as healthy.

        Attributes:
            domain (str):
            provider (str):
            status (EmailMarketingSenderHealthStatus):
            findings (list[EmailMarketingSenderHealthFindingsItem]):
            blocklisted_on (list[str]):
            checked_at (datetime.datetime | None):
    """

    domain: str
    provider: str
    status: EmailMarketingSenderHealthStatus
    findings: list[EmailMarketingSenderHealthFindingsItem]
    blocklisted_on: list[str]
    checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        provider = self.provider

        status = self.status.value

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        blocklisted_on = self.blocklisted_on

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "provider": provider,
                "status": status,
                "findings": findings,
                "blocklisted_on": blocklisted_on,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender_health_findings_item import EmailMarketingSenderHealthFindingsItem  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        provider = d.pop("provider")

        status = EmailMarketingSenderHealthStatus(d.pop("status"))

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = EmailMarketingSenderHealthFindingsItem.from_dict(findings_item_data)

            findings.append(findings_item)

        blocklisted_on = cast(list[str], d.pop("blocklisted_on"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        email_marketing_sender_health = cls(
            domain=domain,
            provider=provider,
            status=status,
            findings=findings,
            blocklisted_on=blocklisted_on,
            checked_at=checked_at,
        )

        email_marketing_sender_health.additional_properties = d
        return email_marketing_sender_health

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
