from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_transfer_status import PlatformTransferStatus
from ..models.platform_transfer_target_mode import PlatformTransferTargetMode
from ..models.transfer_addon_code import TransferAddonCode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.platform_transfer_event import PlatformTransferEvent
    from ..models.platform_transfer_intake_checks import PlatformTransferIntakeChecks
    from ..models.staff_platform_transfer_supplier_prices_item import StaffPlatformTransferSupplierPricesItem


T = TypeVar("T", bound="StaffPlatformTransfer")


@_attrs_define
class StaffPlatformTransfer:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source_platform (str):
        target_platform (str):
        source_url (str):
        tier_code (str):
        status (PlatformTransferStatus):
        price_amount_minor (int):
        price_currency (str):
        created_at (datetime.datetime):
        source_platform_name (str | Unset):
        target_platform_name (str | Unset):
        target_site_id (None | Unset | UUID):
        tier_name (str | Unset):
        entity_count_estimate (int | Unset):
        status_label (str | Unset):
        redirects_mapped (bool | Unset):
        redirect_count (int | Unset):
        canonicals_verified (bool | Unset):
        sitemap_submitted (bool | Unset):
        structured_data_preserved (bool | Unset):
        seo_checks_complete (bool | Unset):
        customer_note (str | Unset):
        sla_due_at (datetime.datetime | None | Unset):
        completed_at (datetime.datetime | None | Unset):
        products (int | Unset):
        customers (int | Unset):
        orders (int | Unset):
        blog_posts (int | Unset):
        cms_pages (int | Unset):
        addons (list[TransferAddonCode] | Unset):
        aftercare (str | Unset):
        aftercare_reruns (int | Unset):
        aftercare_days (int | Unset):
        seo_promised (bool | Unset): The SEO add-on was bought, so the SEO checks gate completion.
        target_mode (PlatformTransferTargetMode | Unset):
        target_url (str | Unset):
        source_access_method (str | Unset):
        target_access_method (str | Unset):
        source_login_hint (str | Unset): Masked; never the login itself.
        target_login_hint (str | Unset): Masked; never the login itself.
        has_source_credentials (bool | Unset):
        has_target_credentials (bool | Unset):
        credentials_deleted_at (datetime.datetime | None | Unset):
        contact_name (str | Unset):
        contact_email (str | Unset):
        contact_phone (str | Unset):
        preferred_start_date (datetime.date | None | Unset):
        preferred_window (str | Unset):
        intake_checks (PlatformTransferIntakeChecks | Unset): Reachability of each store address, keyed `source` /
            `target`.
        intake_missing (list[str] | Unset): What we still need before a specialist can start, as field codes
            (`source_url`, `source_access`, `source_credentials`, `target_url`, `target_access`, `target_credentials`,
            `contact_email`). Empty when complete.
        intake_completed_at (datetime.datetime | None | Unset):
        preview_url (str | Unset): The free preview to check
        events (list[PlatformTransferEvent] | Unset): The customer-visible trail only. Staff notes name vendors and what
            a job cost us, and never appear here.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (str | Unset):
        vendor_code (str | Unset):
        vendor_cost_amount_minor (int | None | Unset):
        vendor_cost_currency (str | Unset):
        margin_amount_minor (int | None | Unset): Charged minus what the vendor cost us. **Null while the cost is
            unknown** — treating an unrecorded cost as zero would report 100% margin on every unfulfilled job, which looks
            like good news and is an absence of data.
        outstanding_seo_checks (list[str] | Unset):
        assigned_to (str | Unset):
        staff_note (str | Unset):
        extra_purchase_id (None | Unset | UUID):
        all_events (list[PlatformTransferEvent] | Unset):
        quoted_supplier_cost_usd_minor (int | None | Unset): The cheapest supplier's normal price when the customer was
            quoted.
        supplier_prices (list[StaffPlatformTransferSupplierPricesItem] | Unset): Every supplier's current normal price
            for this exact move, cheapest first, with where and when it was read — staff only.
    """

    id: UUID
    source_platform: str
    target_platform: str
    source_url: str
    tier_code: str
    status: PlatformTransferStatus
    price_amount_minor: int
    price_currency: str
    created_at: datetime.datetime
    source_platform_name: str | Unset = UNSET
    target_platform_name: str | Unset = UNSET
    target_site_id: None | Unset | UUID = UNSET
    tier_name: str | Unset = UNSET
    entity_count_estimate: int | Unset = UNSET
    status_label: str | Unset = UNSET
    redirects_mapped: bool | Unset = UNSET
    redirect_count: int | Unset = UNSET
    canonicals_verified: bool | Unset = UNSET
    sitemap_submitted: bool | Unset = UNSET
    structured_data_preserved: bool | Unset = UNSET
    seo_checks_complete: bool | Unset = UNSET
    customer_note: str | Unset = UNSET
    sla_due_at: datetime.datetime | None | Unset = UNSET
    completed_at: datetime.datetime | None | Unset = UNSET
    products: int | Unset = UNSET
    customers: int | Unset = UNSET
    orders: int | Unset = UNSET
    blog_posts: int | Unset = UNSET
    cms_pages: int | Unset = UNSET
    addons: list[TransferAddonCode] | Unset = UNSET
    aftercare: str | Unset = UNSET
    aftercare_reruns: int | Unset = UNSET
    aftercare_days: int | Unset = UNSET
    seo_promised: bool | Unset = UNSET
    target_mode: PlatformTransferTargetMode | Unset = UNSET
    target_url: str | Unset = UNSET
    source_access_method: str | Unset = UNSET
    target_access_method: str | Unset = UNSET
    source_login_hint: str | Unset = UNSET
    target_login_hint: str | Unset = UNSET
    has_source_credentials: bool | Unset = UNSET
    has_target_credentials: bool | Unset = UNSET
    credentials_deleted_at: datetime.datetime | None | Unset = UNSET
    contact_name: str | Unset = UNSET
    contact_email: str | Unset = UNSET
    contact_phone: str | Unset = UNSET
    preferred_start_date: datetime.date | None | Unset = UNSET
    preferred_window: str | Unset = UNSET
    intake_checks: PlatformTransferIntakeChecks | Unset = UNSET
    intake_missing: list[str] | Unset = UNSET
    intake_completed_at: datetime.datetime | None | Unset = UNSET
    preview_url: str | Unset = UNSET
    events: list[PlatformTransferEvent] | Unset = UNSET
    org_id: UUID | Unset = UNSET
    org_name: str | Unset = UNSET
    vendor_code: str | Unset = UNSET
    vendor_cost_amount_minor: int | None | Unset = UNSET
    vendor_cost_currency: str | Unset = UNSET
    margin_amount_minor: int | None | Unset = UNSET
    outstanding_seo_checks: list[str] | Unset = UNSET
    assigned_to: str | Unset = UNSET
    staff_note: str | Unset = UNSET
    extra_purchase_id: None | Unset | UUID = UNSET
    all_events: list[PlatformTransferEvent] | Unset = UNSET
    quoted_supplier_cost_usd_minor: int | None | Unset = UNSET
    supplier_prices: list[StaffPlatformTransferSupplierPricesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        source_platform = self.source_platform

        target_platform = self.target_platform

        source_url = self.source_url

        tier_code = self.tier_code

        status = self.status.value

        price_amount_minor = self.price_amount_minor

        price_currency = self.price_currency

        created_at = self.created_at.isoformat()

        source_platform_name = self.source_platform_name

        target_platform_name = self.target_platform_name

        target_site_id: None | str | Unset
        if isinstance(self.target_site_id, Unset):
            target_site_id = UNSET
        elif isinstance(self.target_site_id, UUID):
            target_site_id = str(self.target_site_id)
        else:
            target_site_id = self.target_site_id

        tier_name = self.tier_name

        entity_count_estimate = self.entity_count_estimate

        status_label = self.status_label

        redirects_mapped = self.redirects_mapped

        redirect_count = self.redirect_count

        canonicals_verified = self.canonicals_verified

        sitemap_submitted = self.sitemap_submitted

        structured_data_preserved = self.structured_data_preserved

        seo_checks_complete = self.seo_checks_complete

        customer_note = self.customer_note

        sla_due_at: None | str | Unset
        if isinstance(self.sla_due_at, Unset):
            sla_due_at = UNSET
        elif isinstance(self.sla_due_at, datetime.datetime):
            sla_due_at = self.sla_due_at.isoformat()
        else:
            sla_due_at = self.sla_due_at

        completed_at: None | str | Unset
        if isinstance(self.completed_at, Unset):
            completed_at = UNSET
        elif isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        products = self.products

        customers = self.customers

        orders = self.orders

        blog_posts = self.blog_posts

        cms_pages = self.cms_pages

        addons: list[str] | Unset = UNSET
        if not isinstance(self.addons, Unset):
            addons = []
            for addons_item_data in self.addons:
                addons_item = addons_item_data.value
                addons.append(addons_item)

        aftercare = self.aftercare

        aftercare_reruns = self.aftercare_reruns

        aftercare_days = self.aftercare_days

        seo_promised = self.seo_promised

        target_mode: str | Unset = UNSET
        if not isinstance(self.target_mode, Unset):
            target_mode = self.target_mode.value

        target_url = self.target_url

        source_access_method = self.source_access_method

        target_access_method = self.target_access_method

        source_login_hint = self.source_login_hint

        target_login_hint = self.target_login_hint

        has_source_credentials = self.has_source_credentials

        has_target_credentials = self.has_target_credentials

        credentials_deleted_at: None | str | Unset
        if isinstance(self.credentials_deleted_at, Unset):
            credentials_deleted_at = UNSET
        elif isinstance(self.credentials_deleted_at, datetime.datetime):
            credentials_deleted_at = self.credentials_deleted_at.isoformat()
        else:
            credentials_deleted_at = self.credentials_deleted_at

        contact_name = self.contact_name

        contact_email = self.contact_email

        contact_phone = self.contact_phone

        preferred_start_date: None | str | Unset
        if isinstance(self.preferred_start_date, Unset):
            preferred_start_date = UNSET
        elif isinstance(self.preferred_start_date, datetime.date):
            preferred_start_date = self.preferred_start_date.isoformat()
        else:
            preferred_start_date = self.preferred_start_date

        preferred_window = self.preferred_window

        intake_checks: dict[str, Any] | Unset = UNSET
        if not isinstance(self.intake_checks, Unset):
            intake_checks = self.intake_checks.to_dict()

        intake_missing: list[str] | Unset = UNSET
        if not isinstance(self.intake_missing, Unset):
            intake_missing = self.intake_missing

        intake_completed_at: None | str | Unset
        if isinstance(self.intake_completed_at, Unset):
            intake_completed_at = UNSET
        elif isinstance(self.intake_completed_at, datetime.datetime):
            intake_completed_at = self.intake_completed_at.isoformat()
        else:
            intake_completed_at = self.intake_completed_at

        preview_url = self.preview_url

        events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = []
            for events_item_data in self.events:
                events_item = events_item_data.to_dict()
                events.append(events_item)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        org_name = self.org_name

        vendor_code = self.vendor_code

        vendor_cost_amount_minor: int | None | Unset
        if isinstance(self.vendor_cost_amount_minor, Unset):
            vendor_cost_amount_minor = UNSET
        else:
            vendor_cost_amount_minor = self.vendor_cost_amount_minor

        vendor_cost_currency = self.vendor_cost_currency

        margin_amount_minor: int | None | Unset
        if isinstance(self.margin_amount_minor, Unset):
            margin_amount_minor = UNSET
        else:
            margin_amount_minor = self.margin_amount_minor

        outstanding_seo_checks: list[str] | Unset = UNSET
        if not isinstance(self.outstanding_seo_checks, Unset):
            outstanding_seo_checks = self.outstanding_seo_checks

        assigned_to = self.assigned_to

        staff_note = self.staff_note

        extra_purchase_id: None | str | Unset
        if isinstance(self.extra_purchase_id, Unset):
            extra_purchase_id = UNSET
        elif isinstance(self.extra_purchase_id, UUID):
            extra_purchase_id = str(self.extra_purchase_id)
        else:
            extra_purchase_id = self.extra_purchase_id

        all_events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.all_events, Unset):
            all_events = []
            for all_events_item_data in self.all_events:
                all_events_item = all_events_item_data.to_dict()
                all_events.append(all_events_item)

        quoted_supplier_cost_usd_minor: int | None | Unset
        if isinstance(self.quoted_supplier_cost_usd_minor, Unset):
            quoted_supplier_cost_usd_minor = UNSET
        else:
            quoted_supplier_cost_usd_minor = self.quoted_supplier_cost_usd_minor

        supplier_prices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.supplier_prices, Unset):
            supplier_prices = []
            for supplier_prices_item_data in self.supplier_prices:
                supplier_prices_item = supplier_prices_item_data.to_dict()
                supplier_prices.append(supplier_prices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "source_platform": source_platform,
                "target_platform": target_platform,
                "source_url": source_url,
                "tier_code": tier_code,
                "status": status,
                "price_amount_minor": price_amount_minor,
                "price_currency": price_currency,
                "created_at": created_at,
            }
        )
        if source_platform_name is not UNSET:
            field_dict["source_platform_name"] = source_platform_name
        if target_platform_name is not UNSET:
            field_dict["target_platform_name"] = target_platform_name
        if target_site_id is not UNSET:
            field_dict["target_site_id"] = target_site_id
        if tier_name is not UNSET:
            field_dict["tier_name"] = tier_name
        if entity_count_estimate is not UNSET:
            field_dict["entity_count_estimate"] = entity_count_estimate
        if status_label is not UNSET:
            field_dict["status_label"] = status_label
        if redirects_mapped is not UNSET:
            field_dict["redirects_mapped"] = redirects_mapped
        if redirect_count is not UNSET:
            field_dict["redirect_count"] = redirect_count
        if canonicals_verified is not UNSET:
            field_dict["canonicals_verified"] = canonicals_verified
        if sitemap_submitted is not UNSET:
            field_dict["sitemap_submitted"] = sitemap_submitted
        if structured_data_preserved is not UNSET:
            field_dict["structured_data_preserved"] = structured_data_preserved
        if seo_checks_complete is not UNSET:
            field_dict["seo_checks_complete"] = seo_checks_complete
        if customer_note is not UNSET:
            field_dict["customer_note"] = customer_note
        if sla_due_at is not UNSET:
            field_dict["sla_due_at"] = sla_due_at
        if completed_at is not UNSET:
            field_dict["completed_at"] = completed_at
        if products is not UNSET:
            field_dict["products"] = products
        if customers is not UNSET:
            field_dict["customers"] = customers
        if orders is not UNSET:
            field_dict["orders"] = orders
        if blog_posts is not UNSET:
            field_dict["blog_posts"] = blog_posts
        if cms_pages is not UNSET:
            field_dict["cms_pages"] = cms_pages
        if addons is not UNSET:
            field_dict["addons"] = addons
        if aftercare is not UNSET:
            field_dict["aftercare"] = aftercare
        if aftercare_reruns is not UNSET:
            field_dict["aftercare_reruns"] = aftercare_reruns
        if aftercare_days is not UNSET:
            field_dict["aftercare_days"] = aftercare_days
        if seo_promised is not UNSET:
            field_dict["seo_promised"] = seo_promised
        if target_mode is not UNSET:
            field_dict["target_mode"] = target_mode
        if target_url is not UNSET:
            field_dict["target_url"] = target_url
        if source_access_method is not UNSET:
            field_dict["source_access_method"] = source_access_method
        if target_access_method is not UNSET:
            field_dict["target_access_method"] = target_access_method
        if source_login_hint is not UNSET:
            field_dict["source_login_hint"] = source_login_hint
        if target_login_hint is not UNSET:
            field_dict["target_login_hint"] = target_login_hint
        if has_source_credentials is not UNSET:
            field_dict["has_source_credentials"] = has_source_credentials
        if has_target_credentials is not UNSET:
            field_dict["has_target_credentials"] = has_target_credentials
        if credentials_deleted_at is not UNSET:
            field_dict["credentials_deleted_at"] = credentials_deleted_at
        if contact_name is not UNSET:
            field_dict["contact_name"] = contact_name
        if contact_email is not UNSET:
            field_dict["contact_email"] = contact_email
        if contact_phone is not UNSET:
            field_dict["contact_phone"] = contact_phone
        if preferred_start_date is not UNSET:
            field_dict["preferred_start_date"] = preferred_start_date
        if preferred_window is not UNSET:
            field_dict["preferred_window"] = preferred_window
        if intake_checks is not UNSET:
            field_dict["intake_checks"] = intake_checks
        if intake_missing is not UNSET:
            field_dict["intake_missing"] = intake_missing
        if intake_completed_at is not UNSET:
            field_dict["intake_completed_at"] = intake_completed_at
        if preview_url is not UNSET:
            field_dict["preview_url"] = preview_url
        if events is not UNSET:
            field_dict["events"] = events
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if vendor_code is not UNSET:
            field_dict["vendor_code"] = vendor_code
        if vendor_cost_amount_minor is not UNSET:
            field_dict["vendor_cost_amount_minor"] = vendor_cost_amount_minor
        if vendor_cost_currency is not UNSET:
            field_dict["vendor_cost_currency"] = vendor_cost_currency
        if margin_amount_minor is not UNSET:
            field_dict["margin_amount_minor"] = margin_amount_minor
        if outstanding_seo_checks is not UNSET:
            field_dict["outstanding_seo_checks"] = outstanding_seo_checks
        if assigned_to is not UNSET:
            field_dict["assigned_to"] = assigned_to
        if staff_note is not UNSET:
            field_dict["staff_note"] = staff_note
        if extra_purchase_id is not UNSET:
            field_dict["extra_purchase_id"] = extra_purchase_id
        if all_events is not UNSET:
            field_dict["all_events"] = all_events
        if quoted_supplier_cost_usd_minor is not UNSET:
            field_dict["quoted_supplier_cost_usd_minor"] = quoted_supplier_cost_usd_minor
        if supplier_prices is not UNSET:
            field_dict["supplier_prices"] = supplier_prices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.platform_transfer_event import PlatformTransferEvent  # noqa: PLC0415
        from ..models.platform_transfer_intake_checks import PlatformTransferIntakeChecks  # noqa: PLC0415
        from ..models.staff_platform_transfer_supplier_prices_item import StaffPlatformTransferSupplierPricesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        source_platform = d.pop("source_platform")

        target_platform = d.pop("target_platform")

        source_url = d.pop("source_url")

        tier_code = d.pop("tier_code")

        status = PlatformTransferStatus(d.pop("status"))

        price_amount_minor = d.pop("price_amount_minor")

        price_currency = d.pop("price_currency")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        source_platform_name = d.pop("source_platform_name", UNSET)

        target_platform_name = d.pop("target_platform_name", UNSET)

        def _parse_target_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_site_id_type_0 = UUID(data)

                return target_site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        target_site_id = _parse_target_site_id(d.pop("target_site_id", UNSET))

        tier_name = d.pop("tier_name", UNSET)

        entity_count_estimate = d.pop("entity_count_estimate", UNSET)

        status_label = d.pop("status_label", UNSET)

        redirects_mapped = d.pop("redirects_mapped", UNSET)

        redirect_count = d.pop("redirect_count", UNSET)

        canonicals_verified = d.pop("canonicals_verified", UNSET)

        sitemap_submitted = d.pop("sitemap_submitted", UNSET)

        structured_data_preserved = d.pop("structured_data_preserved", UNSET)

        seo_checks_complete = d.pop("seo_checks_complete", UNSET)

        customer_note = d.pop("customer_note", UNSET)

        def _parse_sla_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sla_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return sla_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        sla_due_at = _parse_sla_due_at(d.pop("sla_due_at", UNSET))

        def _parse_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        completed_at = _parse_completed_at(d.pop("completed_at", UNSET))

        products = d.pop("products", UNSET)

        customers = d.pop("customers", UNSET)

        orders = d.pop("orders", UNSET)

        blog_posts = d.pop("blog_posts", UNSET)

        cms_pages = d.pop("cms_pages", UNSET)

        _addons = d.pop("addons", UNSET)
        addons: list[TransferAddonCode] | Unset = UNSET
        if _addons is not UNSET:
            addons = []
            for addons_item_data in _addons:
                addons_item = TransferAddonCode(addons_item_data)

                addons.append(addons_item)

        aftercare = d.pop("aftercare", UNSET)

        aftercare_reruns = d.pop("aftercare_reruns", UNSET)

        aftercare_days = d.pop("aftercare_days", UNSET)

        seo_promised = d.pop("seo_promised", UNSET)

        _target_mode = d.pop("target_mode", UNSET)
        target_mode: PlatformTransferTargetMode | Unset
        if isinstance(_target_mode, Unset):
            target_mode = UNSET
        else:
            target_mode = PlatformTransferTargetMode(_target_mode)

        target_url = d.pop("target_url", UNSET)

        source_access_method = d.pop("source_access_method", UNSET)

        target_access_method = d.pop("target_access_method", UNSET)

        source_login_hint = d.pop("source_login_hint", UNSET)

        target_login_hint = d.pop("target_login_hint", UNSET)

        has_source_credentials = d.pop("has_source_credentials", UNSET)

        has_target_credentials = d.pop("has_target_credentials", UNSET)

        def _parse_credentials_deleted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                credentials_deleted_at_type_0 = datetime.datetime.fromisoformat(data)

                return credentials_deleted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        credentials_deleted_at = _parse_credentials_deleted_at(d.pop("credentials_deleted_at", UNSET))

        contact_name = d.pop("contact_name", UNSET)

        contact_email = d.pop("contact_email", UNSET)

        contact_phone = d.pop("contact_phone", UNSET)

        def _parse_preferred_start_date(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                preferred_start_date_type_0 = datetime.date.fromisoformat(data)

                return preferred_start_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        preferred_start_date = _parse_preferred_start_date(d.pop("preferred_start_date", UNSET))

        preferred_window = d.pop("preferred_window", UNSET)

        _intake_checks = d.pop("intake_checks", UNSET)
        intake_checks: PlatformTransferIntakeChecks | Unset
        if isinstance(_intake_checks, Unset):
            intake_checks = UNSET
        else:
            intake_checks = PlatformTransferIntakeChecks.from_dict(_intake_checks)

        intake_missing = cast(list[str], d.pop("intake_missing", UNSET))

        def _parse_intake_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                intake_completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return intake_completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        intake_completed_at = _parse_intake_completed_at(d.pop("intake_completed_at", UNSET))

        preview_url = d.pop("preview_url", UNSET)

        _events = d.pop("events", UNSET)
        events: list[PlatformTransferEvent] | Unset = UNSET
        if _events is not UNSET:
            events = []
            for events_item_data in _events:
                events_item = PlatformTransferEvent.from_dict(events_item_data)

                events.append(events_item)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        org_name = d.pop("org_name", UNSET)

        vendor_code = d.pop("vendor_code", UNSET)

        def _parse_vendor_cost_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        vendor_cost_amount_minor = _parse_vendor_cost_amount_minor(d.pop("vendor_cost_amount_minor", UNSET))

        vendor_cost_currency = d.pop("vendor_cost_currency", UNSET)

        def _parse_margin_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        margin_amount_minor = _parse_margin_amount_minor(d.pop("margin_amount_minor", UNSET))

        outstanding_seo_checks = cast(list[str], d.pop("outstanding_seo_checks", UNSET))

        assigned_to = d.pop("assigned_to", UNSET)

        staff_note = d.pop("staff_note", UNSET)

        def _parse_extra_purchase_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                extra_purchase_id_type_0 = UUID(data)

                return extra_purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        extra_purchase_id = _parse_extra_purchase_id(d.pop("extra_purchase_id", UNSET))

        _all_events = d.pop("all_events", UNSET)
        all_events: list[PlatformTransferEvent] | Unset = UNSET
        if _all_events is not UNSET:
            all_events = []
            for all_events_item_data in _all_events:
                all_events_item = PlatformTransferEvent.from_dict(all_events_item_data)

                all_events.append(all_events_item)

        def _parse_quoted_supplier_cost_usd_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        quoted_supplier_cost_usd_minor = _parse_quoted_supplier_cost_usd_minor(
            d.pop("quoted_supplier_cost_usd_minor", UNSET)
        )

        _supplier_prices = d.pop("supplier_prices", UNSET)
        supplier_prices: list[StaffPlatformTransferSupplierPricesItem] | Unset = UNSET
        if _supplier_prices is not UNSET:
            supplier_prices = []
            for supplier_prices_item_data in _supplier_prices:
                supplier_prices_item = StaffPlatformTransferSupplierPricesItem.from_dict(supplier_prices_item_data)

                supplier_prices.append(supplier_prices_item)

        staff_platform_transfer = cls(
            id=id,
            source_platform=source_platform,
            target_platform=target_platform,
            source_url=source_url,
            tier_code=tier_code,
            status=status,
            price_amount_minor=price_amount_minor,
            price_currency=price_currency,
            created_at=created_at,
            source_platform_name=source_platform_name,
            target_platform_name=target_platform_name,
            target_site_id=target_site_id,
            tier_name=tier_name,
            entity_count_estimate=entity_count_estimate,
            status_label=status_label,
            redirects_mapped=redirects_mapped,
            redirect_count=redirect_count,
            canonicals_verified=canonicals_verified,
            sitemap_submitted=sitemap_submitted,
            structured_data_preserved=structured_data_preserved,
            seo_checks_complete=seo_checks_complete,
            customer_note=customer_note,
            sla_due_at=sla_due_at,
            completed_at=completed_at,
            products=products,
            customers=customers,
            orders=orders,
            blog_posts=blog_posts,
            cms_pages=cms_pages,
            addons=addons,
            aftercare=aftercare,
            aftercare_reruns=aftercare_reruns,
            aftercare_days=aftercare_days,
            seo_promised=seo_promised,
            target_mode=target_mode,
            target_url=target_url,
            source_access_method=source_access_method,
            target_access_method=target_access_method,
            source_login_hint=source_login_hint,
            target_login_hint=target_login_hint,
            has_source_credentials=has_source_credentials,
            has_target_credentials=has_target_credentials,
            credentials_deleted_at=credentials_deleted_at,
            contact_name=contact_name,
            contact_email=contact_email,
            contact_phone=contact_phone,
            preferred_start_date=preferred_start_date,
            preferred_window=preferred_window,
            intake_checks=intake_checks,
            intake_missing=intake_missing,
            intake_completed_at=intake_completed_at,
            preview_url=preview_url,
            events=events,
            org_id=org_id,
            org_name=org_name,
            vendor_code=vendor_code,
            vendor_cost_amount_minor=vendor_cost_amount_minor,
            vendor_cost_currency=vendor_cost_currency,
            margin_amount_minor=margin_amount_minor,
            outstanding_seo_checks=outstanding_seo_checks,
            assigned_to=assigned_to,
            staff_note=staff_note,
            extra_purchase_id=extra_purchase_id,
            all_events=all_events,
            quoted_supplier_cost_usd_minor=quoted_supplier_cost_usd_minor,
            supplier_prices=supplier_prices,
        )

        staff_platform_transfer.additional_properties = d
        return staff_platform_transfer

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
