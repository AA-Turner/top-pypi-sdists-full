from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_provider_config_dmarc_policy import MailProviderConfigDmarcPolicy
from ..types import UNSET, Unset

T = TypeVar("T", bound="MailProviderConfig")


@_attrs_define
class MailProviderConfig:
    """What a `custom` provider publishes — the reseller's own values. Every hostname is validated as a bare hostname (no
    scheme, port or path) and lowercased. `mx_hosts` is the one required input; the rest publish a record only when
    given. **A config that names one of Zinn®'s own mail hostnames is refused**: "your own provider" that resolves to us
    is our own product with the white-label leak put back.

        Attributes:
            mx_hosts (list[str] | Unset): MX targets in priority order (10, 20, 30…). At least one.
            spf_include (str | Unset): The provider's SPF `include:` domain. Publishes `v=spf1 include:<value> ~all`; empty
                publishes no SPF — a guessed sender list is worse than none.
            dkim_selector (str | Unset): The DKIM selector (the label before `._domainkey`). Required with a key.
            dkim_txt_value (str | Unset): The DKIM public-key TXT value. Mutually exclusive with `dkim_cname_target`.
            dkim_cname_target (str | Unset): A DKIM selector delegated by CNAME. Mutually exclusive with `dkim_txt_value`.
            autodiscover_host (str | Unset): The `autodiscover` CNAME target. Empty publishes none.
            imap_host (str | Unset): What a mail client connects to. Both client hosts or neither.
            smtp_host (str | Unset):
            imap_port (int | Unset): `993` when omitted.
            smtp_port (int | Unset): `587` when omitted.
            webmail_url (str | Unset): The provider's webmail, linked verbatim from the panel. Never a Zinn® host.
            dmarc_policy (MailProviderConfigDmarcPolicy | Unset): `none` when omitted.
            dmarc_rua (str | Unset): The DMARC aggregate-report mailbox. Defaults to `postmaster@<domain>`.
    """

    mx_hosts: list[str] | Unset = UNSET
    spf_include: str | Unset = UNSET
    dkim_selector: str | Unset = UNSET
    dkim_txt_value: str | Unset = UNSET
    dkim_cname_target: str | Unset = UNSET
    autodiscover_host: str | Unset = UNSET
    imap_host: str | Unset = UNSET
    smtp_host: str | Unset = UNSET
    imap_port: int | Unset = UNSET
    smtp_port: int | Unset = UNSET
    webmail_url: str | Unset = UNSET
    dmarc_policy: MailProviderConfigDmarcPolicy | Unset = UNSET
    dmarc_rua: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mx_hosts: list[str] | Unset = UNSET
        if not isinstance(self.mx_hosts, Unset):
            mx_hosts = self.mx_hosts

        spf_include = self.spf_include

        dkim_selector = self.dkim_selector

        dkim_txt_value = self.dkim_txt_value

        dkim_cname_target = self.dkim_cname_target

        autodiscover_host = self.autodiscover_host

        imap_host = self.imap_host

        smtp_host = self.smtp_host

        imap_port = self.imap_port

        smtp_port = self.smtp_port

        webmail_url = self.webmail_url

        dmarc_policy: str | Unset = UNSET
        if not isinstance(self.dmarc_policy, Unset):
            dmarc_policy = self.dmarc_policy.value

        dmarc_rua = self.dmarc_rua

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if mx_hosts is not UNSET:
            field_dict["mx_hosts"] = mx_hosts
        if spf_include is not UNSET:
            field_dict["spf_include"] = spf_include
        if dkim_selector is not UNSET:
            field_dict["dkim_selector"] = dkim_selector
        if dkim_txt_value is not UNSET:
            field_dict["dkim_txt_value"] = dkim_txt_value
        if dkim_cname_target is not UNSET:
            field_dict["dkim_cname_target"] = dkim_cname_target
        if autodiscover_host is not UNSET:
            field_dict["autodiscover_host"] = autodiscover_host
        if imap_host is not UNSET:
            field_dict["imap_host"] = imap_host
        if smtp_host is not UNSET:
            field_dict["smtp_host"] = smtp_host
        if imap_port is not UNSET:
            field_dict["imap_port"] = imap_port
        if smtp_port is not UNSET:
            field_dict["smtp_port"] = smtp_port
        if webmail_url is not UNSET:
            field_dict["webmail_url"] = webmail_url
        if dmarc_policy is not UNSET:
            field_dict["dmarc_policy"] = dmarc_policy
        if dmarc_rua is not UNSET:
            field_dict["dmarc_rua"] = dmarc_rua

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mx_hosts = cast(list[str], d.pop("mx_hosts", UNSET))

        spf_include = d.pop("spf_include", UNSET)

        dkim_selector = d.pop("dkim_selector", UNSET)

        dkim_txt_value = d.pop("dkim_txt_value", UNSET)

        dkim_cname_target = d.pop("dkim_cname_target", UNSET)

        autodiscover_host = d.pop("autodiscover_host", UNSET)

        imap_host = d.pop("imap_host", UNSET)

        smtp_host = d.pop("smtp_host", UNSET)

        imap_port = d.pop("imap_port", UNSET)

        smtp_port = d.pop("smtp_port", UNSET)

        webmail_url = d.pop("webmail_url", UNSET)

        _dmarc_policy = d.pop("dmarc_policy", UNSET)
        dmarc_policy: MailProviderConfigDmarcPolicy | Unset
        if isinstance(_dmarc_policy, Unset):
            dmarc_policy = UNSET
        else:
            dmarc_policy = MailProviderConfigDmarcPolicy(_dmarc_policy)

        dmarc_rua = d.pop("dmarc_rua", UNSET)

        mail_provider_config = cls(
            mx_hosts=mx_hosts,
            spf_include=spf_include,
            dkim_selector=dkim_selector,
            dkim_txt_value=dkim_txt_value,
            dkim_cname_target=dkim_cname_target,
            autodiscover_host=autodiscover_host,
            imap_host=imap_host,
            smtp_host=smtp_host,
            imap_port=imap_port,
            smtp_port=smtp_port,
            webmail_url=webmail_url,
            dmarc_policy=dmarc_policy,
            dmarc_rua=dmarc_rua,
        )

        mail_provider_config.additional_properties = d
        return mail_provider_config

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
