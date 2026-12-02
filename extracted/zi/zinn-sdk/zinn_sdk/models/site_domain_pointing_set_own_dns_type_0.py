from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_domain_pointing_set_own_dns_type_0_dns_host import SiteDomainPointingSetOwnDnsType0DnsHost
from ..models.site_domain_pointing_set_own_dns_type_0_ssl_mode_after_live_type_1 import (
    SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType1,
)
from ..models.site_domain_pointing_set_own_dns_type_0_ssl_mode_after_live_type_2_type_1 import (
    SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType2Type1,
)
from ..models.site_domain_pointing_set_own_dns_type_0_ssl_mode_after_live_type_3_type_1 import (
    SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType3Type1,
)
from ..models.site_domain_pointing_set_own_dns_type_0_ssl_mode_type_1 import (
    SiteDomainPointingSetOwnDnsType0SslModeType1,
)
from ..models.site_domain_pointing_set_own_dns_type_0_ssl_mode_type_2_type_1 import (
    SiteDomainPointingSetOwnDnsType0SslModeType2Type1,
)
from ..models.site_domain_pointing_set_own_dns_type_0_ssl_mode_type_3_type_1 import (
    SiteDomainPointingSetOwnDnsType0SslModeType3Type1,
)

if TYPE_CHECKING:
    from ..models.site_domain_pointing_set_own_dns_type_0_records_item import (
        SiteDomainPointingSetOwnDnsType0RecordsItem,
    )


T = TypeVar("T", bound="SiteDomainPointingSetOwnDnsType0")


@_attrs_define
class SiteDomainPointingSetOwnDnsType0:
    """The other way to go live: keep the domain's DNS where it is and publish these records there. Present on
    `awaiting_pointing` and `awaiting_record` when the site has a server address; null otherwise (and always null for a
    site a partner moved in, whose own answer is `move`). Shown beside the nameserver instruction, never instead of it.

        Attributes:
            dns_host (SiteDomainPointingSetOwnDnsType0DnsHost): Where the domain's DNS is run, from the nameservers we
                observed. `unknown` means none were observed, never "not Cloudflare".
            records (list[SiteDomainPointingSetOwnDnsType0RecordsItem]):
            proxied (bool | None):
            ssl_mode (None | SiteDomainPointingSetOwnDnsType0SslModeType1 |
                SiteDomainPointingSetOwnDnsType0SslModeType2Type1 | SiteDomainPointingSetOwnDnsType0SslModeType3Type1): The
                Cloudflare SSL/TLS mode to set now. Null when the DNS is not on Cloudflare. Never `strict` first: that needs our
                certificate, which is issued only once the name reaches us.
            ssl_mode_after_live (None | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType1 |
                SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType2Type1 |
                SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType3Type1): The Cloudflare SSL/TLS mode to move to once the
                site is live.
            exposes_origin (bool): True when the records are not proxied, so the record itself publishes our server's
                address.
    """

    dns_host: SiteDomainPointingSetOwnDnsType0DnsHost
    records: list[SiteDomainPointingSetOwnDnsType0RecordsItem]
    proxied: bool | None
    ssl_mode: (
        None
        | SiteDomainPointingSetOwnDnsType0SslModeType1
        | SiteDomainPointingSetOwnDnsType0SslModeType2Type1
        | SiteDomainPointingSetOwnDnsType0SslModeType3Type1
    )
    ssl_mode_after_live: (
        None
        | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType1
        | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType2Type1
        | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType3Type1
    )
    exposes_origin: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dns_host = self.dns_host.value

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        proxied: bool | None
        proxied = self.proxied

        ssl_mode: None | str
        if isinstance(self.ssl_mode, SiteDomainPointingSetOwnDnsType0SslModeType1):
            ssl_mode = self.ssl_mode.value
        elif isinstance(self.ssl_mode, SiteDomainPointingSetOwnDnsType0SslModeType2Type1):
            ssl_mode = self.ssl_mode.value
        elif isinstance(self.ssl_mode, SiteDomainPointingSetOwnDnsType0SslModeType3Type1):
            ssl_mode = self.ssl_mode.value
        else:
            ssl_mode = self.ssl_mode

        ssl_mode_after_live: None | str
        if isinstance(self.ssl_mode_after_live, SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType1):
            ssl_mode_after_live = self.ssl_mode_after_live.value
        elif isinstance(self.ssl_mode_after_live, SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType2Type1):
            ssl_mode_after_live = self.ssl_mode_after_live.value
        elif isinstance(self.ssl_mode_after_live, SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType3Type1):
            ssl_mode_after_live = self.ssl_mode_after_live.value
        else:
            ssl_mode_after_live = self.ssl_mode_after_live

        exposes_origin = self.exposes_origin

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dns_host": dns_host,
                "records": records,
                "proxied": proxied,
                "ssl_mode": ssl_mode,
                "ssl_mode_after_live": ssl_mode_after_live,
                "exposes_origin": exposes_origin,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_domain_pointing_set_own_dns_type_0_records_item import (
            SiteDomainPointingSetOwnDnsType0RecordsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        dns_host = SiteDomainPointingSetOwnDnsType0DnsHost(d.pop("dns_host"))

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = SiteDomainPointingSetOwnDnsType0RecordsItem.from_dict(records_item_data)

            records.append(records_item)

        def _parse_proxied(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        proxied = _parse_proxied(d.pop("proxied"))

        def _parse_ssl_mode(
            data: object,
        ) -> (
            None
            | SiteDomainPointingSetOwnDnsType0SslModeType1
            | SiteDomainPointingSetOwnDnsType0SslModeType2Type1
            | SiteDomainPointingSetOwnDnsType0SslModeType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_type_1 = SiteDomainPointingSetOwnDnsType0SslModeType1(data)

                return ssl_mode_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_type_2_type_1 = SiteDomainPointingSetOwnDnsType0SslModeType2Type1(data)

                return ssl_mode_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_type_3_type_1 = SiteDomainPointingSetOwnDnsType0SslModeType3Type1(data)

                return ssl_mode_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteDomainPointingSetOwnDnsType0SslModeType1
                | SiteDomainPointingSetOwnDnsType0SslModeType2Type1
                | SiteDomainPointingSetOwnDnsType0SslModeType3Type1,
                data,
            )

        ssl_mode = _parse_ssl_mode(d.pop("ssl_mode"))

        def _parse_ssl_mode_after_live(
            data: object,
        ) -> (
            None
            | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType1
            | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType2Type1
            | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_after_live_type_1 = SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType1(data)

                return ssl_mode_after_live_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_after_live_type_2_type_1 = SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType2Type1(data)

                return ssl_mode_after_live_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_after_live_type_3_type_1 = SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType3Type1(data)

                return ssl_mode_after_live_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType1
                | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType2Type1
                | SiteDomainPointingSetOwnDnsType0SslModeAfterLiveType3Type1,
                data,
            )

        ssl_mode_after_live = _parse_ssl_mode_after_live(d.pop("ssl_mode_after_live"))

        exposes_origin = d.pop("exposes_origin")

        site_domain_pointing_set_own_dns_type_0 = cls(
            dns_host=dns_host,
            records=records,
            proxied=proxied,
            ssl_mode=ssl_mode,
            ssl_mode_after_live=ssl_mode_after_live,
            exposes_origin=exposes_origin,
        )

        site_domain_pointing_set_own_dns_type_0.additional_properties = d
        return site_domain_pointing_set_own_dns_type_0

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
