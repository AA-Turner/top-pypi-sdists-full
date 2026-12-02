from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_stock_product_state import AdsStockProductState

if TYPE_CHECKING:
    from ..models.ads_stock_product_held_item import AdsStockProductHeldItem
    from ..models.ads_stock_product_last_result import AdsStockProductLastResult


T = TypeVar("T", bound="AdsStockProduct")


@_attrs_define
class AdsStockProduct:
    """
    Attributes:
        id (UUID):
        product_id (str):
        name (str):
        url (str): The product page, normalised (host/path).
        in_stock (bool):
        changed_at (datetime.datetime | None):
        state (AdsStockProductState):
        held (list[AdsStockProductHeldItem]):
        last_result (AdsStockProductLastResult):
    """

    id: UUID
    product_id: str
    name: str
    url: str
    in_stock: bool
    changed_at: datetime.datetime | None
    state: AdsStockProductState
    held: list[AdsStockProductHeldItem]
    last_result: AdsStockProductLastResult
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        product_id = self.product_id

        name = self.name

        url = self.url

        in_stock = self.in_stock

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        state = self.state.value

        held = []
        for held_item_data in self.held:
            held_item = held_item_data.to_dict()
            held.append(held_item)

        last_result = self.last_result.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "product_id": product_id,
                "name": name,
                "url": url,
                "in_stock": in_stock,
                "changed_at": changed_at,
                "state": state,
                "held": held,
                "last_result": last_result,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_stock_product_held_item import AdsStockProductHeldItem  # noqa: PLC0415
        from ..models.ads_stock_product_last_result import AdsStockProductLastResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        product_id = d.pop("product_id")

        name = d.pop("name")

        url = d.pop("url")

        in_stock = d.pop("in_stock")

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        state = AdsStockProductState(d.pop("state"))

        held = []
        _held = d.pop("held")
        for held_item_data in _held:
            held_item = AdsStockProductHeldItem.from_dict(held_item_data)

            held.append(held_item)

        last_result = AdsStockProductLastResult.from_dict(d.pop("last_result"))

        ads_stock_product = cls(
            id=id,
            product_id=product_id,
            name=name,
            url=url,
            in_stock=in_stock,
            changed_at=changed_at,
            state=state,
            held=held,
            last_result=last_result,
        )

        ads_stock_product.additional_properties = d
        return ads_stock_product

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
