from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.organization import Organization
    from ..models.site import Site
    from ..models.site_provider_account import SiteProviderAccount


T = TypeVar("T", bound="AdminSiteDetail")


@_attrs_define
class AdminSiteDetail:
    """
    Attributes:
        vendor_package_id (str): The hosting vendor's own package identifier for this site, or `""` when the site sits
            on no vendor package (a site on our own fleet, or one still provisioning) — an empty string is a real answer
            here, not a missing value.

            A SIBLING of `site` rather than a field inside it, and staff-only: `Site` is the customer-facing shape and this
            platform is white-labelled, so a customer is never handed the upstream vendor's identifier for their own site.

            It is here because it is the field the bulk vendor path resolves a package from, so it decides whether a site
            can be acted on at all — and an operator asking "why was this site skipped?" previously had no surface that
            would tell them.
        site (Site):
        org (None | Organization):
        provider_accounts (list[SiteProviderAccount]): Which pool account this site is placed on, per driver category
            (W13D-4, issue 1667). STAFF-ONLY: a customer must never see pool account identities, because that footprint is
            the product.
    """

    vendor_package_id: str
    site: Site
    org: None | Organization
    provider_accounts: list[SiteProviderAccount]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.organization import Organization  # noqa: PLC0415

        vendor_package_id = self.vendor_package_id

        site = self.site.to_dict()

        org: dict[str, Any] | None
        if isinstance(self.org, Organization):
            org = self.org.to_dict()
        else:
            org = self.org

        provider_accounts = []
        for provider_accounts_item_data in self.provider_accounts:
            provider_accounts_item = provider_accounts_item_data.to_dict()
            provider_accounts.append(provider_accounts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor_package_id": vendor_package_id,
                "site": site,
                "org": org,
                "provider_accounts": provider_accounts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.organization import Organization  # noqa: PLC0415
        from ..models.site import Site  # noqa: PLC0415
        from ..models.site_provider_account import SiteProviderAccount  # noqa: PLC0415

        d = dict(src_dict)
        vendor_package_id = d.pop("vendor_package_id")

        site = Site.from_dict(d.pop("site"))

        def _parse_org(data: object) -> None | Organization:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                org_type_0 = Organization.from_dict(data)

                return org_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Organization, data)

        org = _parse_org(d.pop("org"))

        provider_accounts = []
        _provider_accounts = d.pop("provider_accounts")
        for provider_accounts_item_data in _provider_accounts:
            provider_accounts_item = SiteProviderAccount.from_dict(provider_accounts_item_data)

            provider_accounts.append(provider_accounts_item)

        admin_site_detail = cls(
            vendor_package_id=vendor_package_id,
            site=site,
            org=org,
            provider_accounts=provider_accounts,
        )

        admin_site_detail.additional_properties = d
        return admin_site_detail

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
