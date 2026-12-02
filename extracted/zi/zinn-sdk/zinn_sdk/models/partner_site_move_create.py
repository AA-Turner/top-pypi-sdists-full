from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_site_move_create_source import PartnerSiteMoveCreateSource
    from ..models.partner_site_move_dns import PartnerSiteMoveDns


T = TypeVar("T", bound="PartnerSiteMoveCreate")


@_attrs_define
class PartnerSiteMoveCreate:
    """
    Attributes:
        subscription_id (UUID): The customer's hosting subscription the site moves onto — a `subscription_id` from
            `listPartnerHostingSlots`.
        domain (str): The hostname the site serves on, apex or subdomain. Its DNS stays where it is.
        app (str): What the site is built with: `wordpress`, `php` (a plain PHP or static-HTML document root) or an
            application key the plan lists in `site_moves.plans[].apps`.
        archive_url (str): The `https` link to the archive. Never echoed back.
        archive_sha256 (str): Lower-case hex SHA-256 of the archive file, checked before it is applied.
        php_version (str | Unset): Optional PHP version, e.g. `8.3`. Omit for the plan's default.
        archive_bytes (int | Unset): The archive's size in bytes, when you know it.
        replace_site_id (None | Unset | UUID): Import into this empty site instead of taking a new slot — one of
            `listPartnerHostingSlots` `replaceable_sites`.
        source_ref (str | Unset): Your own id for the site being moved, echoed back on every read.
        dns (PartnerSiteMoveDns | Unset): Where the domain's zone is held and who changes it. Omitted, it is `unknown`
            and the customer-switch path applies (exact records shown and e-mailed, change detected).
        source (PartnerSiteMoveCreateSource | Unset): Facts about the source site the post-import fix-ups use.
    """

    subscription_id: UUID
    domain: str
    app: str
    archive_url: str
    archive_sha256: str
    php_version: str | Unset = UNSET
    archive_bytes: int | Unset = UNSET
    replace_site_id: None | Unset | UUID = UNSET
    source_ref: str | Unset = UNSET
    dns: PartnerSiteMoveDns | Unset = UNSET
    source: PartnerSiteMoveCreateSource | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription_id = str(self.subscription_id)

        domain = self.domain

        app = self.app

        archive_url = self.archive_url

        archive_sha256 = self.archive_sha256

        php_version = self.php_version

        archive_bytes = self.archive_bytes

        replace_site_id: None | str | Unset
        if isinstance(self.replace_site_id, Unset):
            replace_site_id = UNSET
        elif isinstance(self.replace_site_id, UUID):
            replace_site_id = str(self.replace_site_id)
        else:
            replace_site_id = self.replace_site_id

        source_ref = self.source_ref

        dns: dict[str, Any] | Unset = UNSET
        if not isinstance(self.dns, Unset):
            dns = self.dns.to_dict()

        source: dict[str, Any] | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "domain": domain,
                "app": app,
                "archive_url": archive_url,
                "archive_sha256": archive_sha256,
            }
        )
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if archive_bytes is not UNSET:
            field_dict["archive_bytes"] = archive_bytes
        if replace_site_id is not UNSET:
            field_dict["replace_site_id"] = replace_site_id
        if source_ref is not UNSET:
            field_dict["source_ref"] = source_ref
        if dns is not UNSET:
            field_dict["dns"] = dns
        if source is not UNSET:
            field_dict["source"] = source

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_site_move_create_source import PartnerSiteMoveCreateSource  # noqa: PLC0415
        from ..models.partner_site_move_dns import PartnerSiteMoveDns  # noqa: PLC0415

        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        domain = d.pop("domain")

        app = d.pop("app")

        archive_url = d.pop("archive_url")

        archive_sha256 = d.pop("archive_sha256")

        php_version = d.pop("php_version", UNSET)

        archive_bytes = d.pop("archive_bytes", UNSET)

        def _parse_replace_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replace_site_id_type_0 = UUID(data)

                return replace_site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        replace_site_id = _parse_replace_site_id(d.pop("replace_site_id", UNSET))

        source_ref = d.pop("source_ref", UNSET)

        _dns = d.pop("dns", UNSET)
        dns: PartnerSiteMoveDns | Unset
        if isinstance(_dns, Unset):
            dns = UNSET
        else:
            dns = PartnerSiteMoveDns.from_dict(_dns)

        _source = d.pop("source", UNSET)
        source: PartnerSiteMoveCreateSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = PartnerSiteMoveCreateSource.from_dict(_source)

        partner_site_move_create = cls(
            subscription_id=subscription_id,
            domain=domain,
            app=app,
            archive_url=archive_url,
            archive_sha256=archive_sha256,
            php_version=php_version,
            archive_bytes=archive_bytes,
            replace_site_id=replace_site_id,
            source_ref=source_ref,
            dns=dns,
            source=source,
        )

        partner_site_move_create.additional_properties = d
        return partner_site_move_create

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
