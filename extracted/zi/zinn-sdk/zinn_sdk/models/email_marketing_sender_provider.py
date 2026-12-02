from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_provider_family import EmailMarketingSenderProviderFamily
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_sender_provider_imap_type_0 import EmailMarketingSenderProviderImapType0
    from ..models.email_marketing_sender_provider_smtp_type_0 import EmailMarketingSenderProviderSmtpType0


T = TypeVar("T", bound="EmailMarketingSenderProvider")


@_attrs_define
class EmailMarketingSenderProvider:
    """One sender catalogue row (docs/1052 §3.2b).

    Attributes:
        slug (str):
        name (str):
        family (EmailMarketingSenderProviderFamily):
        auth (list[str]):
        connectable (bool): Whether an adapter exists for at least one of its auth methods.
        modes (list[str]):
        fields (list[str]): The create fields this provider needs.
        regions (list[str]):
        webhook_scheme (str): How delivery events arrive: `svix`, `mailgun_hmac`, `url_token` or `sns` (a webhook
            endpoint), `imap` (a mailbox, read for bounces), or `none`.
        website (str | Unset):
        setup_url (str | Unset):
        brand_color (str | Unset):
        smtp (EmailMarketingSenderProviderSmtpType0 | None | Unset):
        imap (EmailMarketingSenderProviderImapType0 | None | Unset):
        dkim_selectors (list[str] | Unset):
        spf_include (str | Unset):
        daily_limit (int | None | Unset):
    """

    slug: str
    name: str
    family: EmailMarketingSenderProviderFamily
    auth: list[str]
    connectable: bool
    modes: list[str]
    fields: list[str]
    regions: list[str]
    webhook_scheme: str
    website: str | Unset = UNSET
    setup_url: str | Unset = UNSET
    brand_color: str | Unset = UNSET
    smtp: EmailMarketingSenderProviderSmtpType0 | None | Unset = UNSET
    imap: EmailMarketingSenderProviderImapType0 | None | Unset = UNSET
    dkim_selectors: list[str] | Unset = UNSET
    spf_include: str | Unset = UNSET
    daily_limit: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_sender_provider_imap_type_0 import EmailMarketingSenderProviderImapType0  # noqa: PLC0415
        from ..models.email_marketing_sender_provider_smtp_type_0 import EmailMarketingSenderProviderSmtpType0  # noqa: PLC0415

        slug = self.slug

        name = self.name

        family = self.family.value

        auth = self.auth

        connectable = self.connectable

        modes = self.modes

        fields = self.fields

        regions = self.regions

        webhook_scheme = self.webhook_scheme

        website = self.website

        setup_url = self.setup_url

        brand_color = self.brand_color

        smtp: dict[str, Any] | None | Unset
        if isinstance(self.smtp, Unset):
            smtp = UNSET
        elif isinstance(self.smtp, EmailMarketingSenderProviderSmtpType0):
            smtp = self.smtp.to_dict()
        else:
            smtp = self.smtp

        imap: dict[str, Any] | None | Unset
        if isinstance(self.imap, Unset):
            imap = UNSET
        elif isinstance(self.imap, EmailMarketingSenderProviderImapType0):
            imap = self.imap.to_dict()
        else:
            imap = self.imap

        dkim_selectors: list[str] | Unset = UNSET
        if not isinstance(self.dkim_selectors, Unset):
            dkim_selectors = self.dkim_selectors

        spf_include = self.spf_include

        daily_limit: int | None | Unset
        if isinstance(self.daily_limit, Unset):
            daily_limit = UNSET
        else:
            daily_limit = self.daily_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "family": family,
                "auth": auth,
                "connectable": connectable,
                "modes": modes,
                "fields": fields,
                "regions": regions,
                "webhook_scheme": webhook_scheme,
            }
        )
        if website is not UNSET:
            field_dict["website"] = website
        if setup_url is not UNSET:
            field_dict["setup_url"] = setup_url
        if brand_color is not UNSET:
            field_dict["brand_color"] = brand_color
        if smtp is not UNSET:
            field_dict["smtp"] = smtp
        if imap is not UNSET:
            field_dict["imap"] = imap
        if dkim_selectors is not UNSET:
            field_dict["dkim_selectors"] = dkim_selectors
        if spf_include is not UNSET:
            field_dict["spf_include"] = spf_include
        if daily_limit is not UNSET:
            field_dict["daily_limit"] = daily_limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender_provider_imap_type_0 import EmailMarketingSenderProviderImapType0  # noqa: PLC0415
        from ..models.email_marketing_sender_provider_smtp_type_0 import EmailMarketingSenderProviderSmtpType0  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        family = EmailMarketingSenderProviderFamily(d.pop("family"))

        auth = cast(list[str], d.pop("auth"))

        connectable = d.pop("connectable")

        modes = cast(list[str], d.pop("modes"))

        fields = cast(list[str], d.pop("fields"))

        regions = cast(list[str], d.pop("regions"))

        webhook_scheme = d.pop("webhook_scheme")

        website = d.pop("website", UNSET)

        setup_url = d.pop("setup_url", UNSET)

        brand_color = d.pop("brand_color", UNSET)

        def _parse_smtp(data: object) -> EmailMarketingSenderProviderSmtpType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                smtp_type_0 = EmailMarketingSenderProviderSmtpType0.from_dict(data)

                return smtp_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderProviderSmtpType0 | None | Unset, data)

        smtp = _parse_smtp(d.pop("smtp", UNSET))

        def _parse_imap(data: object) -> EmailMarketingSenderProviderImapType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                imap_type_0 = EmailMarketingSenderProviderImapType0.from_dict(data)

                return imap_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderProviderImapType0 | None | Unset, data)

        imap = _parse_imap(d.pop("imap", UNSET))

        dkim_selectors = cast(list[str], d.pop("dkim_selectors", UNSET))

        spf_include = d.pop("spf_include", UNSET)

        def _parse_daily_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        daily_limit = _parse_daily_limit(d.pop("daily_limit", UNSET))

        email_marketing_sender_provider = cls(
            slug=slug,
            name=name,
            family=family,
            auth=auth,
            connectable=connectable,
            modes=modes,
            fields=fields,
            regions=regions,
            webhook_scheme=webhook_scheme,
            website=website,
            setup_url=setup_url,
            brand_color=brand_color,
            smtp=smtp,
            imap=imap,
            dkim_selectors=dkim_selectors,
            spf_include=spf_include,
            daily_limit=daily_limit,
        )

        email_marketing_sender_provider.additional_properties = d
        return email_marketing_sender_provider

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
