from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_server_site_deploy_request_application_licence_source import (
    ComputeServerSiteDeployRequestApplicationLicenceSource,
)
from ..models.compute_server_site_deploy_request_cdn_tier import ComputeServerSiteDeployRequestCdnTier
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeServerSiteDeployRequest")


@_attrs_define
class ComputeServerSiteDeployRequest:
    """
    Attributes:
        primary_domain (str):
        application (str):
        php_version (str | Unset):
        product_line (str | Unset): One of the list's `product_lines`; blank or absent is `mainstream`. Any other value
            is refused `bad_product_line`.
        application_licence_key (str | Unset): CP-APPS r2. The customer's own licence key for an application whose
            choice carries `needs_licence_key` (WHMCS), with `application_licence_source: own`. Kept in Vault only, never
            returned. Refusals: `licence_key_required`, `licence_key_invalid`, `licence_key_not_taken` (a key for an
            application that takes none), `licence_store_unavailable` (retry later).
        application_licence_source (ComputeServerSiteDeployRequestApplicationLicenceSource | Unset): CP-APPS r3. Where a
            licensed application's key comes from: `zinn` (the default when absent: a key from our WHMCS reseller pool,
            billed monthly from the first successful install) or `own` (the customer's `application_licence_key`). Refusals,
            field `application_licence_source`: `licence_source_invalid` (unknown value, or any source for an application
            that takes no licence), `licence_from_us_unavailable` and `licence_from_us_sold_out` (our pool cannot hand a key
            now: buy the WHMCS licence add-on or use your own key); with a key typed, `licence_from_us_and_own_key` (field
            `application_licence_key`).
        drupal_major (int | None | Unset): P044. Staff and test accounts only, as on `POST /v1/sites`: the Drupal major
            version to install and keep the site on (for example `12` before it becomes the default). Omitted means the
            current default major. A Drupal site only; anyone else, any other application or a major with no install path is
            refused `drupal_major_not_available` (field `drupal_major`). Example: 12.
        cdn_tier (ComputeServerSiteDeployRequestCdnTier | Unset): Omit it for the hosting type's own CDN default, or
            send `off` to create the site with our CDN off: the remedy `subdomain_needs_parent_zone` names, and the only way
            to host a subdomain (`shop.example.com`) on your own server — point the name at the server's address yourself.
            Refused `bad_cdn_tier` (field `cdn_tier`) for any other value and on `footprint_free`, whose CDN is what keeps
            the server's address hidden.
    """

    primary_domain: str
    application: str
    php_version: str | Unset = UNSET
    product_line: str | Unset = UNSET
    application_licence_key: str | Unset = UNSET
    application_licence_source: ComputeServerSiteDeployRequestApplicationLicenceSource | Unset = UNSET
    drupal_major: int | None | Unset = UNSET
    cdn_tier: ComputeServerSiteDeployRequestCdnTier | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        primary_domain = self.primary_domain

        application = self.application

        php_version = self.php_version

        product_line = self.product_line

        application_licence_key = self.application_licence_key

        application_licence_source: str | Unset = UNSET
        if not isinstance(self.application_licence_source, Unset):
            application_licence_source = self.application_licence_source.value

        drupal_major: int | None | Unset
        if isinstance(self.drupal_major, Unset):
            drupal_major = UNSET
        else:
            drupal_major = self.drupal_major

        cdn_tier: str | Unset = UNSET
        if not isinstance(self.cdn_tier, Unset):
            cdn_tier = self.cdn_tier.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "primary_domain": primary_domain,
                "application": application,
            }
        )
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if application_licence_key is not UNSET:
            field_dict["application_licence_key"] = application_licence_key
        if application_licence_source is not UNSET:
            field_dict["application_licence_source"] = application_licence_source
        if drupal_major is not UNSET:
            field_dict["drupal_major"] = drupal_major
        if cdn_tier is not UNSET:
            field_dict["cdn_tier"] = cdn_tier

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        primary_domain = d.pop("primary_domain")

        application = d.pop("application")

        php_version = d.pop("php_version", UNSET)

        product_line = d.pop("product_line", UNSET)

        application_licence_key = d.pop("application_licence_key", UNSET)

        _application_licence_source = d.pop("application_licence_source", UNSET)
        application_licence_source: ComputeServerSiteDeployRequestApplicationLicenceSource | Unset
        if isinstance(_application_licence_source, Unset):
            application_licence_source = UNSET
        else:
            application_licence_source = ComputeServerSiteDeployRequestApplicationLicenceSource(
                _application_licence_source
            )

        def _parse_drupal_major(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        drupal_major = _parse_drupal_major(d.pop("drupal_major", UNSET))

        _cdn_tier = d.pop("cdn_tier", UNSET)
        cdn_tier: ComputeServerSiteDeployRequestCdnTier | Unset
        if isinstance(_cdn_tier, Unset):
            cdn_tier = UNSET
        else:
            cdn_tier = ComputeServerSiteDeployRequestCdnTier(_cdn_tier)

        compute_server_site_deploy_request = cls(
            primary_domain=primary_domain,
            application=application,
            php_version=php_version,
            product_line=product_line,
            application_licence_key=application_licence_key,
            application_licence_source=application_licence_source,
            drupal_major=drupal_major,
            cdn_tier=cdn_tier,
        )

        return compute_server_site_deploy_request
