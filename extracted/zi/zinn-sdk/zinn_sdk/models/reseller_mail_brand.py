from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_mail_brand_tls_hosts_item import ResellerMailBrandTlsHostsItem


T = TypeVar("T", bound="ResellerMailBrand")


@_attrs_define
class ResellerMailBrand:
    """
    Attributes:
        mx_hosts (list[str]): Apex MX targets in priority order, on the reseller's own domain, pointed at the relay's
            addresses. Their names — an A record they publish, never a CNAME to ours, which would put the platform's
            hostname in every lookup their client runs.
        spf_include (str): The domain in the reseller's `v=spf1 include:…`. A delegation, so it must be a name whose SPF
            record they control and which in turn includes our sender list.
        autodiscover_host (str):
        imap_host (str):
        smtp_host (str):
        webmail_host (str): Where the reseller's client's browser goes to read mail — the single most visible name in
            the whole product.
        configured (bool): Whether every hostname the preset needs has been supplied. **All-or-nothing**: a half-set
            would publish the reseller's MX beside the platform's SPF include, which is a leak and a broken mail setup at
            the same time. Only a configured brand unlocks hosted mail on a white-label account.
        name (str | Unset): What the reseller calls this brand, for their own screens.
        verified_at (datetime.datetime | None | Unset): When these names were last confirmed to resolve to the relay.
        tls_hosts (list[ResellerMailBrandTlsHostsItem] | Unset): Certificate state of each hostname a mail app connects
            to (IMAP, SMTP, autodiscover) and of the webmail hostname, as the hourly certificate pass last found it, so a
            reseller is never left guessing. `waiting_dns`: the name does not point at the mail platform yet (see the item's
            `point_at`, else `tls_point_at`), nothing is ordered. `requested`: pointed, certificate being issued. `live`:
            secured. `error`: the order failed and is retried next pass. `checking`: saved since the last pass. Empty for a
            brand that is not configured.
        tls_point_at (list[str] | Unset): The mail platform addresses a `waiting_dns` hostname's A record must point at.
            Addresses only; empty when no hostname is waiting.
    """

    mx_hosts: list[str]
    spf_include: str
    autodiscover_host: str
    imap_host: str
    smtp_host: str
    webmail_host: str
    configured: bool
    name: str | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    tls_hosts: list[ResellerMailBrandTlsHostsItem] | Unset = UNSET
    tls_point_at: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mx_hosts = self.mx_hosts

        spf_include = self.spf_include

        autodiscover_host = self.autodiscover_host

        imap_host = self.imap_host

        smtp_host = self.smtp_host

        webmail_host = self.webmail_host

        configured = self.configured

        name = self.name

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        tls_hosts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tls_hosts, Unset):
            tls_hosts = []
            for tls_hosts_item_data in self.tls_hosts:
                tls_hosts_item = tls_hosts_item_data.to_dict()
                tls_hosts.append(tls_hosts_item)

        tls_point_at: list[str] | Unset = UNSET
        if not isinstance(self.tls_point_at, Unset):
            tls_point_at = self.tls_point_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mx_hosts": mx_hosts,
                "spf_include": spf_include,
                "autodiscover_host": autodiscover_host,
                "imap_host": imap_host,
                "smtp_host": smtp_host,
                "webmail_host": webmail_host,
                "configured": configured,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if tls_hosts is not UNSET:
            field_dict["tls_hosts"] = tls_hosts
        if tls_point_at is not UNSET:
            field_dict["tls_point_at"] = tls_point_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_mail_brand_tls_hosts_item import ResellerMailBrandTlsHostsItem  # noqa: PLC0415

        d = dict(src_dict)
        mx_hosts = cast(list[str], d.pop("mx_hosts"))

        spf_include = d.pop("spf_include")

        autodiscover_host = d.pop("autodiscover_host")

        imap_host = d.pop("imap_host")

        smtp_host = d.pop("smtp_host")

        webmail_host = d.pop("webmail_host")

        configured = d.pop("configured")

        name = d.pop("name", UNSET)

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        _tls_hosts = d.pop("tls_hosts", UNSET)
        tls_hosts: list[ResellerMailBrandTlsHostsItem] | Unset = UNSET
        if _tls_hosts is not UNSET:
            tls_hosts = []
            for tls_hosts_item_data in _tls_hosts:
                tls_hosts_item = ResellerMailBrandTlsHostsItem.from_dict(tls_hosts_item_data)

                tls_hosts.append(tls_hosts_item)

        tls_point_at = cast(list[str], d.pop("tls_point_at", UNSET))

        reseller_mail_brand = cls(
            mx_hosts=mx_hosts,
            spf_include=spf_include,
            autodiscover_host=autodiscover_host,
            imap_host=imap_host,
            smtp_host=smtp_host,
            webmail_host=webmail_host,
            configured=configured,
            name=name,
            verified_at=verified_at,
            tls_hosts=tls_hosts,
            tls_point_at=tls_point_at,
        )

        reseller_mail_brand.additional_properties = d
        return reseller_mail_brand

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
