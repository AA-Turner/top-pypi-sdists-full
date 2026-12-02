from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_transfer_create_target_mode import PlatformTransferCreateTargetMode
from ..models.transfer_addon_code import TransferAddonCode
from ..models.transfer_aftercare_code import TransferAftercareCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformTransferCreate")


@_attrs_define
class PlatformTransferCreate:
    """
    Attributes:
        source_platform (str):
        target_platform (str):
        source_url (str):
        contact_email (str):
        products (int | Unset):  Default: 0.
        customers (int | Unset):  Default: 0.
        orders (int | Unset):  Default: 0.
        blog_posts (int | Unset):  Default: 0.
        cms_pages (int | Unset):  Default: 0.
        addons (list[TransferAddonCode] | Unset):
        aftercare (TransferAftercareCode | Unset): Free re-runs after the move — standard 1 in 14 days, extended 2 in
            28, premium 3 in 60.
        target_mode (PlatformTransferCreateTargetMode | Unset): The new store already exists, or we build it on our
            hosting. Default: PlatformTransferCreateTargetMode.EXISTING.
        target_url (str | Unset):
        contact_name (str | Unset):
        contact_phone (str | Unset):
        preferred_start_date (datetime.date | None | Unset):
        preferred_window (str | Unset):
        customer_note (str | Unset):
        org_id (None | Unset | UUID):
        target_site_id (None | Unset | UUID): Where it lands. May be omitted — a customer often buys the transfer before
            the destination site exists, which is the point of an on-ramp.
    """

    source_platform: str
    target_platform: str
    source_url: str
    contact_email: str
    products: int | Unset = 0
    customers: int | Unset = 0
    orders: int | Unset = 0
    blog_posts: int | Unset = 0
    cms_pages: int | Unset = 0
    addons: list[TransferAddonCode] | Unset = UNSET
    aftercare: TransferAftercareCode | Unset = UNSET
    target_mode: PlatformTransferCreateTargetMode | Unset = PlatformTransferCreateTargetMode.EXISTING
    target_url: str | Unset = UNSET
    contact_name: str | Unset = UNSET
    contact_phone: str | Unset = UNSET
    preferred_start_date: datetime.date | None | Unset = UNSET
    preferred_window: str | Unset = UNSET
    customer_note: str | Unset = UNSET
    org_id: None | Unset | UUID = UNSET
    target_site_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_platform = self.source_platform

        target_platform = self.target_platform

        source_url = self.source_url

        contact_email = self.contact_email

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

        aftercare: str | Unset = UNSET
        if not isinstance(self.aftercare, Unset):
            aftercare = self.aftercare.value

        target_mode: str | Unset = UNSET
        if not isinstance(self.target_mode, Unset):
            target_mode = self.target_mode.value

        target_url = self.target_url

        contact_name = self.contact_name

        contact_phone = self.contact_phone

        preferred_start_date: None | str | Unset
        if isinstance(self.preferred_start_date, Unset):
            preferred_start_date = UNSET
        elif isinstance(self.preferred_start_date, datetime.date):
            preferred_start_date = self.preferred_start_date.isoformat()
        else:
            preferred_start_date = self.preferred_start_date

        preferred_window = self.preferred_window

        customer_note = self.customer_note

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        target_site_id: None | str | Unset
        if isinstance(self.target_site_id, Unset):
            target_site_id = UNSET
        elif isinstance(self.target_site_id, UUID):
            target_site_id = str(self.target_site_id)
        else:
            target_site_id = self.target_site_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_platform": source_platform,
                "target_platform": target_platform,
                "source_url": source_url,
                "contact_email": contact_email,
            }
        )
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
        if target_mode is not UNSET:
            field_dict["target_mode"] = target_mode
        if target_url is not UNSET:
            field_dict["target_url"] = target_url
        if contact_name is not UNSET:
            field_dict["contact_name"] = contact_name
        if contact_phone is not UNSET:
            field_dict["contact_phone"] = contact_phone
        if preferred_start_date is not UNSET:
            field_dict["preferred_start_date"] = preferred_start_date
        if preferred_window is not UNSET:
            field_dict["preferred_window"] = preferred_window
        if customer_note is not UNSET:
            field_dict["customer_note"] = customer_note
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if target_site_id is not UNSET:
            field_dict["target_site_id"] = target_site_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_platform = d.pop("source_platform")

        target_platform = d.pop("target_platform")

        source_url = d.pop("source_url")

        contact_email = d.pop("contact_email")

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

        _aftercare = d.pop("aftercare", UNSET)
        aftercare: TransferAftercareCode | Unset
        if isinstance(_aftercare, Unset):
            aftercare = UNSET
        else:
            aftercare = TransferAftercareCode(_aftercare)

        _target_mode = d.pop("target_mode", UNSET)
        target_mode: PlatformTransferCreateTargetMode | Unset
        if isinstance(_target_mode, Unset):
            target_mode = UNSET
        else:
            target_mode = PlatformTransferCreateTargetMode(_target_mode)

        target_url = d.pop("target_url", UNSET)

        contact_name = d.pop("contact_name", UNSET)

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

        customer_note = d.pop("customer_note", UNSET)

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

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

        platform_transfer_create = cls(
            source_platform=source_platform,
            target_platform=target_platform,
            source_url=source_url,
            contact_email=contact_email,
            products=products,
            customers=customers,
            orders=orders,
            blog_posts=blog_posts,
            cms_pages=cms_pages,
            addons=addons,
            aftercare=aftercare,
            target_mode=target_mode,
            target_url=target_url,
            contact_name=contact_name,
            contact_phone=contact_phone,
            preferred_start_date=preferred_start_date,
            preferred_window=preferred_window,
            customer_note=customer_note,
            org_id=org_id,
            target_site_id=target_site_id,
        )

        platform_transfer_create.additional_properties = d
        return platform_transfer_create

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
