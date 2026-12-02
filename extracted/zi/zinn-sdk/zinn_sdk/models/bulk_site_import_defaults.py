from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_site_import_defaults_canonical_host import BulkSiteImportDefaultsCanonicalHost
from ..types import UNSET, Unset

T = TypeVar("T", bound="BulkSiteImportDefaults")


@_attrs_define
class BulkSiteImportDefaults:
    """ "Settings for all sites": any of these `SiteCreate` fields, applied to every row that leaves the matching column
    blank. A row naming its own `site_type` drops the batch's stack-specific choices (blueprint, application, PHP,
    theme, plugins). `footprint_acknowledged` is the shared-footprint warning accepted for own-CDN rows on a platform-
    managed line. Any other key is ignored.

        Attributes:
            stack_type (str | Unset):
            source (str | Unset):
            site_blueprint_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            php_version (str | Unset):
            application (str | Unset):
            subscription_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            region (str | Unset):
            cdn_vendor (str | Unset):
            dns_vendor (str | Unset):
            use_own_dns (bool | Unset):
            cdn_tier (str | Unset):
            cdn_account_id (str | Unset):
            canonical_host (BulkSiteImportDefaultsCanonicalHost | Unset):
            force_https (bool | Unset):
            create_mailbox (bool | Unset):
            plugins (list[str] | Unset):
            theme (str | Unset):
            random_theme (bool | Unset):
            deploy_target (str | Unset):
            footprint_acknowledged (bool | Unset):
    """

    stack_type: str | Unset = UNSET
    source: str | Unset = UNSET
    site_blueprint_id: UUID | Unset = UNSET
    php_version: str | Unset = UNSET
    application: str | Unset = UNSET
    subscription_id: UUID | Unset = UNSET
    region: str | Unset = UNSET
    cdn_vendor: str | Unset = UNSET
    dns_vendor: str | Unset = UNSET
    use_own_dns: bool | Unset = UNSET
    cdn_tier: str | Unset = UNSET
    cdn_account_id: str | Unset = UNSET
    canonical_host: BulkSiteImportDefaultsCanonicalHost | Unset = UNSET
    force_https: bool | Unset = UNSET
    create_mailbox: bool | Unset = UNSET
    plugins: list[str] | Unset = UNSET
    theme: str | Unset = UNSET
    random_theme: bool | Unset = UNSET
    deploy_target: str | Unset = UNSET
    footprint_acknowledged: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stack_type = self.stack_type

        source = self.source

        site_blueprint_id: str | Unset = UNSET
        if not isinstance(self.site_blueprint_id, Unset):
            site_blueprint_id = str(self.site_blueprint_id)

        php_version = self.php_version

        application = self.application

        subscription_id: str | Unset = UNSET
        if not isinstance(self.subscription_id, Unset):
            subscription_id = str(self.subscription_id)

        region = self.region

        cdn_vendor = self.cdn_vendor

        dns_vendor = self.dns_vendor

        use_own_dns = self.use_own_dns

        cdn_tier = self.cdn_tier

        cdn_account_id = self.cdn_account_id

        canonical_host: str | Unset = UNSET
        if not isinstance(self.canonical_host, Unset):
            canonical_host = self.canonical_host.value

        force_https = self.force_https

        create_mailbox = self.create_mailbox

        plugins: list[str] | Unset = UNSET
        if not isinstance(self.plugins, Unset):
            plugins = self.plugins

        theme = self.theme

        random_theme = self.random_theme

        deploy_target = self.deploy_target

        footprint_acknowledged = self.footprint_acknowledged

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if stack_type is not UNSET:
            field_dict["stack_type"] = stack_type
        if source is not UNSET:
            field_dict["source"] = source
        if site_blueprint_id is not UNSET:
            field_dict["site_blueprint_id"] = site_blueprint_id
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if application is not UNSET:
            field_dict["application"] = application
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if region is not UNSET:
            field_dict["region"] = region
        if cdn_vendor is not UNSET:
            field_dict["cdn_vendor"] = cdn_vendor
        if dns_vendor is not UNSET:
            field_dict["dns_vendor"] = dns_vendor
        if use_own_dns is not UNSET:
            field_dict["use_own_dns"] = use_own_dns
        if cdn_tier is not UNSET:
            field_dict["cdn_tier"] = cdn_tier
        if cdn_account_id is not UNSET:
            field_dict["cdn_account_id"] = cdn_account_id
        if canonical_host is not UNSET:
            field_dict["canonical_host"] = canonical_host
        if force_https is not UNSET:
            field_dict["force_https"] = force_https
        if create_mailbox is not UNSET:
            field_dict["create_mailbox"] = create_mailbox
        if plugins is not UNSET:
            field_dict["plugins"] = plugins
        if theme is not UNSET:
            field_dict["theme"] = theme
        if random_theme is not UNSET:
            field_dict["random_theme"] = random_theme
        if deploy_target is not UNSET:
            field_dict["deploy_target"] = deploy_target
        if footprint_acknowledged is not UNSET:
            field_dict["footprint_acknowledged"] = footprint_acknowledged

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        stack_type = d.pop("stack_type", UNSET)

        source = d.pop("source", UNSET)

        _site_blueprint_id = d.pop("site_blueprint_id", UNSET)
        site_blueprint_id: UUID | Unset
        if isinstance(_site_blueprint_id, Unset):
            site_blueprint_id = UNSET
        else:
            site_blueprint_id = UUID(_site_blueprint_id)

        php_version = d.pop("php_version", UNSET)

        application = d.pop("application", UNSET)

        _subscription_id = d.pop("subscription_id", UNSET)
        subscription_id: UUID | Unset
        if isinstance(_subscription_id, Unset):
            subscription_id = UNSET
        else:
            subscription_id = UUID(_subscription_id)

        region = d.pop("region", UNSET)

        cdn_vendor = d.pop("cdn_vendor", UNSET)

        dns_vendor = d.pop("dns_vendor", UNSET)

        use_own_dns = d.pop("use_own_dns", UNSET)

        cdn_tier = d.pop("cdn_tier", UNSET)

        cdn_account_id = d.pop("cdn_account_id", UNSET)

        _canonical_host = d.pop("canonical_host", UNSET)
        canonical_host: BulkSiteImportDefaultsCanonicalHost | Unset
        if isinstance(_canonical_host, Unset):
            canonical_host = UNSET
        else:
            canonical_host = BulkSiteImportDefaultsCanonicalHost(_canonical_host)

        force_https = d.pop("force_https", UNSET)

        create_mailbox = d.pop("create_mailbox", UNSET)

        plugins = cast(list[str], d.pop("plugins", UNSET))

        theme = d.pop("theme", UNSET)

        random_theme = d.pop("random_theme", UNSET)

        deploy_target = d.pop("deploy_target", UNSET)

        footprint_acknowledged = d.pop("footprint_acknowledged", UNSET)

        bulk_site_import_defaults = cls(
            stack_type=stack_type,
            source=source,
            site_blueprint_id=site_blueprint_id,
            php_version=php_version,
            application=application,
            subscription_id=subscription_id,
            region=region,
            cdn_vendor=cdn_vendor,
            dns_vendor=dns_vendor,
            use_own_dns=use_own_dns,
            cdn_tier=cdn_tier,
            cdn_account_id=cdn_account_id,
            canonical_host=canonical_host,
            force_https=force_https,
            create_mailbox=create_mailbox,
            plugins=plugins,
            theme=theme,
            random_theme=random_theme,
            deploy_target=deploy_target,
            footprint_acknowledged=footprint_acknowledged,
        )

        bulk_site_import_defaults.additional_properties = d
        return bulk_site_import_defaults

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
