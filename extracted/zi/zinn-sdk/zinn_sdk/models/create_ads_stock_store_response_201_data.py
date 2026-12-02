from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_stock_product import AdsStockProduct


T = TypeVar("T", bound="CreateAdsStockStoreResponse201Data")


@_attrs_define
class CreateAdsStockStoreResponse201Data:
    """
    Attributes:
        id (UUID):
        host (str):
        label (str):
        enabled (bool):
        webhook_path (str):
        webhook_url (str):
        deliveries (int):
        products (list[AdsStockProduct]):
        secret (str):
        created_at (datetime.datetime | None | Unset):
        last_delivery_at (datetime.datetime | None | Unset):
        last_delivery_note (str | Unset):
    """

    id: UUID
    host: str
    label: str
    enabled: bool
    webhook_path: str
    webhook_url: str
    deliveries: int
    products: list[AdsStockProduct]
    secret: str
    created_at: datetime.datetime | None | Unset = UNSET
    last_delivery_at: datetime.datetime | None | Unset = UNSET
    last_delivery_note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        host = self.host

        label = self.label

        enabled = self.enabled

        webhook_path = self.webhook_path

        webhook_url = self.webhook_url

        deliveries = self.deliveries

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        secret = self.secret

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        last_delivery_at: None | str | Unset
        if isinstance(self.last_delivery_at, Unset):
            last_delivery_at = UNSET
        elif isinstance(self.last_delivery_at, datetime.datetime):
            last_delivery_at = self.last_delivery_at.isoformat()
        else:
            last_delivery_at = self.last_delivery_at

        last_delivery_note = self.last_delivery_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "host": host,
                "label": label,
                "enabled": enabled,
                "webhook_path": webhook_path,
                "webhook_url": webhook_url,
                "deliveries": deliveries,
                "products": products,
                "secret": secret,
            }
        )
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if last_delivery_at is not UNSET:
            field_dict["last_delivery_at"] = last_delivery_at
        if last_delivery_note is not UNSET:
            field_dict["last_delivery_note"] = last_delivery_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_stock_product import AdsStockProduct  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        host = d.pop("host")

        label = d.pop("label")

        enabled = d.pop("enabled")

        webhook_path = d.pop("webhook_path")

        webhook_url = d.pop("webhook_url")

        deliveries = d.pop("deliveries")

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = AdsStockProduct.from_dict(products_item_data)

            products.append(products_item)

        secret = d.pop("secret")

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        def _parse_last_delivery_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delivery_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delivery_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_delivery_at = _parse_last_delivery_at(d.pop("last_delivery_at", UNSET))

        last_delivery_note = d.pop("last_delivery_note", UNSET)

        create_ads_stock_store_response_201_data = cls(
            id=id,
            host=host,
            label=label,
            enabled=enabled,
            webhook_path=webhook_path,
            webhook_url=webhook_url,
            deliveries=deliveries,
            products=products,
            secret=secret,
            created_at=created_at,
            last_delivery_at=last_delivery_at,
            last_delivery_note=last_delivery_note,
        )

        create_ads_stock_store_response_201_data.additional_properties = d
        return create_ads_stock_store_response_201_data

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
