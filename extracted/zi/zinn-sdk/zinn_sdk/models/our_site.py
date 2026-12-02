from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.our_site_status import OurSiteStatus

if TYPE_CHECKING:
    from ..models.our_site_account import OurSiteAccount


T = TypeVar("T", bound="OurSite")


@_attrs_define
class OurSite:
    """One name the platform owns for itself, as the register presents it. Distinct from `PlatformDomain`, which is the
    registrar's view of the same name — expiry, lock, privacy. This is the product's view: where to open it and how far
    it has got.

        Attributes:
            fqdn (str):  Example: zinnguestposts.com.
            url (str): The link to open the site with. Always `https`: every name we own is served over TLS or is not served
                at all, so an `http` link would only ever be a redirect. Example: https://zinnguestposts.com/.
            status (OurSiteStatus): How far this name has got, from our own rows. `live` needs the strongest evidence we
                hold — an active `Site` row, or an uptime record showing the name has answered at least once, which is the only
                evidence available for a name we serve off the hosting fleet. It reports that a name went live, which is an
                event; it is not a claim that the URL answered `200` this minute. A delegation on its own proves we pointed a
                name somewhere, never that anything answers there.
            domain_status (str): The underlying `Domain` lifecycle state, unchanged. Example: connected.
            product_line (str): The site's product line, or blank where no site exists yet. Example: footprint_free.
            site_id (str): The `Site` this name resolves to, or blank where there is none yet.
            nameservers (list[str]): What the name is delegated to, as the platform recorded it.
            accounts (list[OurSiteAccount]): The DNS and CDN placements, in that order. Empty where nothing is placed.
    """

    fqdn: str
    url: str
    status: OurSiteStatus
    domain_status: str
    product_line: str
    site_id: str
    nameservers: list[str]
    accounts: list[OurSiteAccount]

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        url = self.url

        status = self.status.value

        domain_status = self.domain_status

        product_line = self.product_line

        site_id = self.site_id

        nameservers = self.nameservers

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fqdn": fqdn,
                "url": url,
                "status": status,
                "domain_status": domain_status,
                "product_line": product_line,
                "site_id": site_id,
                "nameservers": nameservers,
                "accounts": accounts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.our_site_account import OurSiteAccount  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        url = d.pop("url")

        status = OurSiteStatus(d.pop("status"))

        domain_status = d.pop("domain_status")

        product_line = d.pop("product_line")

        site_id = d.pop("site_id")

        nameservers = cast(list[str], d.pop("nameservers"))

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in _accounts:
            accounts_item = OurSiteAccount.from_dict(accounts_item_data)

            accounts.append(accounts_item)

        our_site = cls(
            fqdn=fqdn,
            url=url,
            status=status,
            domain_status=domain_status,
            product_line=product_line,
            site_id=site_id,
            nameservers=nameservers,
            accounts=accounts,
        )

        return our_site
