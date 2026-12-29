from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_addons_addons_item_key import ContainerAddonsAddonsItemKey
from ..models.container_addons_addons_item_state import ContainerAddonsAddonsItemState

if TYPE_CHECKING:
    from ..models.container_addons_addons_item_price_from_type_1 import ContainerAddonsAddonsItemPriceFromType1


T = TypeVar("T", bound="ContainerAddonsAddonsItem")


@_attrs_define
class ContainerAddonsAddonsItem:
    """
    Attributes:
        key (ContainerAddonsAddonsItemKey):
        name (str):
        state (ContainerAddonsAddonsItemState):
        price_from (ContainerAddonsAddonsItemPriceFromType1 | None): Lowest monthly price; null when it costs nothing
            extra.
        monitor_id (None | UUID):
        status_page_slug (None | str):
        status_page_public (bool | None): Whether anyone with the address can read the page; null without one.
    """

    key: ContainerAddonsAddonsItemKey
    name: str
    state: ContainerAddonsAddonsItemState
    price_from: ContainerAddonsAddonsItemPriceFromType1 | None
    monitor_id: None | UUID
    status_page_slug: None | str
    status_page_public: bool | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_addons_addons_item_price_from_type_1 import ContainerAddonsAddonsItemPriceFromType1  # noqa: PLC0415

        key = self.key.value

        name = self.name

        state = self.state.value

        price_from: dict[str, Any] | None
        if isinstance(self.price_from, ContainerAddonsAddonsItemPriceFromType1):
            price_from = self.price_from.to_dict()
        else:
            price_from = self.price_from

        monitor_id: None | str
        if isinstance(self.monitor_id, UUID):
            monitor_id = str(self.monitor_id)
        else:
            monitor_id = self.monitor_id

        status_page_slug: None | str
        status_page_slug = self.status_page_slug

        status_page_public: bool | None
        status_page_public = self.status_page_public

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "state": state,
                "price_from": price_from,
                "monitor_id": monitor_id,
                "status_page_slug": status_page_slug,
                "status_page_public": status_page_public,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_addons_addons_item_price_from_type_1 import ContainerAddonsAddonsItemPriceFromType1  # noqa: PLC0415

        d = dict(src_dict)
        key = ContainerAddonsAddonsItemKey(d.pop("key"))

        name = d.pop("name")

        state = ContainerAddonsAddonsItemState(d.pop("state"))

        def _parse_price_from(data: object) -> ContainerAddonsAddonsItemPriceFromType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_from_type_1 = ContainerAddonsAddonsItemPriceFromType1.from_dict(data)

                return price_from_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerAddonsAddonsItemPriceFromType1 | None, data)

        price_from = _parse_price_from(d.pop("price_from"))

        def _parse_monitor_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                monitor_id_type_0 = UUID(data)

                return monitor_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        monitor_id = _parse_monitor_id(d.pop("monitor_id"))

        def _parse_status_page_slug(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        status_page_slug = _parse_status_page_slug(d.pop("status_page_slug"))

        def _parse_status_page_public(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        status_page_public = _parse_status_page_public(d.pop("status_page_public"))

        container_addons_addons_item = cls(
            key=key,
            name=name,
            state=state,
            price_from=price_from,
            monitor_id=monitor_id,
            status_page_slug=status_page_slug,
            status_page_public=status_page_public,
        )

        container_addons_addons_item.additional_properties = d
        return container_addons_addons_item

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
