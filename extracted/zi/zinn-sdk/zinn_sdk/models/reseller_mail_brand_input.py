from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerMailBrandInput")


@_attrs_define
class ResellerMailBrandInput:
    """A reseller's own mail hostnames. Every field is public DNS — there is no credential here, because the relay
    authenticates the mailbox rather than the brand.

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
            name (str | Unset): What the reseller calls this brand, for their own screens.
    """

    mx_hosts: list[str]
    spf_include: str
    autodiscover_host: str
    imap_host: str
    smtp_host: str
    webmail_host: str
    name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mx_hosts = self.mx_hosts

        spf_include = self.spf_include

        autodiscover_host = self.autodiscover_host

        imap_host = self.imap_host

        smtp_host = self.smtp_host

        webmail_host = self.webmail_host

        name = self.name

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
            }
        )
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mx_hosts = cast(list[str], d.pop("mx_hosts"))

        spf_include = d.pop("spf_include")

        autodiscover_host = d.pop("autodiscover_host")

        imap_host = d.pop("imap_host")

        smtp_host = d.pop("smtp_host")

        webmail_host = d.pop("webmail_host")

        name = d.pop("name", UNSET)

        reseller_mail_brand_input = cls(
            mx_hosts=mx_hosts,
            spf_include=spf_include,
            autodiscover_host=autodiscover_host,
            imap_host=imap_host,
            smtp_host=smtp_host,
            webmail_host=webmail_host,
            name=name,
        )

        reseller_mail_brand_input.additional_properties = d
        return reseller_mail_brand_input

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
