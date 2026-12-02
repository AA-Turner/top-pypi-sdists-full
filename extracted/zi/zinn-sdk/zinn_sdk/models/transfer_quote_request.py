from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transfer_addon_code import TransferAddonCode
from ..models.transfer_aftercare_code import TransferAftercareCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="TransferQuoteRequest")


@_attrs_define
class TransferQuoteRequest:
    """
    Attributes:
        source_platform (str):
        target_platform (str):
        products (int | Unset):  Default: 0.
        customers (int | Unset):  Default: 0.
        orders (int | Unset):  Default: 0.
        blog_posts (int | Unset):  Default: 0.
        cms_pages (int | Unset):  Default: 0.
        addons (list[TransferAddonCode] | Unset):
        aftercare (TransferAftercareCode | Unset): Free re-runs after the move — standard 1 in 14 days, extended 2 in
            28, premium 3 in 60.
    """

    source_platform: str
    target_platform: str
    products: int | Unset = 0
    customers: int | Unset = 0
    orders: int | Unset = 0
    blog_posts: int | Unset = 0
    cms_pages: int | Unset = 0
    addons: list[TransferAddonCode] | Unset = UNSET
    aftercare: TransferAftercareCode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_platform = self.source_platform

        target_platform = self.target_platform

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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_platform": source_platform,
                "target_platform": target_platform,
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_platform = d.pop("source_platform")

        target_platform = d.pop("target_platform")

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

        transfer_quote_request = cls(
            source_platform=source_platform,
            target_platform=target_platform,
            products=products,
            customers=customers,
            orders=orders,
            blog_posts=blog_posts,
            cms_pages=cms_pages,
            addons=addons,
            aftercare=aftercare,
        )

        transfer_quote_request.additional_properties = d
        return transfer_quote_request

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
