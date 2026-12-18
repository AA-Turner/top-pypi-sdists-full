from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_bought_link_state import SeoBoughtLinkState

if TYPE_CHECKING:
    from ..models.seo_bought_link_monitor_type_0 import SeoBoughtLinkMonitorType0


T = TypeVar("T", bound="SeoBoughtLink")


@_attrs_define
class SeoBoughtLink:
    """A link the customer bought themselves on Zinn Hub®, read from Zinn Hub®'s order-links feed and checked every month
    like a planned link.

        Attributes:
            id (UUID):
            origin (str): Where it was bought; `zinnhub`.
            order_id (str): The Zinn Hub® order.
            category (str):
            link_type (str):
            target_url (str):
            anchor (str):
            dofollow (bool):
            state (SeoBoughtLinkState): `ordered` until the seller placed it.
            source_status (str): The order status on Zinn Hub®, as Zinn Hub® reports it.
            live_url (str): The page the link sits on; empty until placed.
            placed_at (str): When the seller placed it, as Zinn Hub® reports it (ISO 8601); empty until placed.
            delivery_state (str): Zinn Hub®'s delivery state of the link itself (`delivered`, ...); empty when it sends
                none.
            monitor (None | SeoBoughtLinkMonitorType0): The last monthly check, null before the first one (same shape as a
                planned link's).
    """

    id: UUID
    origin: str
    order_id: str
    category: str
    link_type: str
    target_url: str
    anchor: str
    dofollow: bool
    state: SeoBoughtLinkState
    source_status: str
    live_url: str
    placed_at: str
    delivery_state: str
    monitor: None | SeoBoughtLinkMonitorType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_bought_link_monitor_type_0 import SeoBoughtLinkMonitorType0  # noqa: PLC0415

        id = str(self.id)

        origin = self.origin

        order_id = self.order_id

        category = self.category

        link_type = self.link_type

        target_url = self.target_url

        anchor = self.anchor

        dofollow = self.dofollow

        state = self.state.value

        source_status = self.source_status

        live_url = self.live_url

        placed_at = self.placed_at

        delivery_state = self.delivery_state

        monitor: dict[str, Any] | None
        if isinstance(self.monitor, SeoBoughtLinkMonitorType0):
            monitor = self.monitor.to_dict()
        else:
            monitor = self.monitor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "origin": origin,
                "order_id": order_id,
                "category": category,
                "link_type": link_type,
                "target_url": target_url,
                "anchor": anchor,
                "dofollow": dofollow,
                "state": state,
                "source_status": source_status,
                "live_url": live_url,
                "placed_at": placed_at,
                "delivery_state": delivery_state,
                "monitor": monitor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_bought_link_monitor_type_0 import SeoBoughtLinkMonitorType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        origin = d.pop("origin")

        order_id = d.pop("order_id")

        category = d.pop("category")

        link_type = d.pop("link_type")

        target_url = d.pop("target_url")

        anchor = d.pop("anchor")

        dofollow = d.pop("dofollow")

        state = SeoBoughtLinkState(d.pop("state"))

        source_status = d.pop("source_status")

        live_url = d.pop("live_url")

        placed_at = d.pop("placed_at")

        delivery_state = d.pop("delivery_state")

        def _parse_monitor(data: object) -> None | SeoBoughtLinkMonitorType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                monitor_type_0 = SeoBoughtLinkMonitorType0.from_dict(data)

                return monitor_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoBoughtLinkMonitorType0, data)

        monitor = _parse_monitor(d.pop("monitor"))

        seo_bought_link = cls(
            id=id,
            origin=origin,
            order_id=order_id,
            category=category,
            link_type=link_type,
            target_url=target_url,
            anchor=anchor,
            dofollow=dofollow,
            state=state,
            source_status=source_status,
            live_url=live_url,
            placed_at=placed_at,
            delivery_state=delivery_state,
            monitor=monitor,
        )

        seo_bought_link.additional_properties = d
        return seo_bought_link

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
