from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_own_vps_move_type_0 import SiteOwnVpsMoveType0
    from ..models.site_own_vps_refusal_type_0 import SiteOwnVpsRefusalType0
    from ..models.site_own_vps_sizes_item import SiteOwnVpsSizesItem
    from ..models.site_own_vps_web_servers_item import SiteOwnVpsWebServersItem


T = TypeVar("T", bound="SiteOwnVps")


@_attrs_define
class SiteOwnVps:
    """A website's move onto the customer's own server (docs/88 §11): the offer, and the latest move. See `getSiteOwnVps`.

    Attributes:
        site_id (UUID):
        offered (bool):
        web_servers (list[SiteOwnVpsWebServersItem]): The web servers the move can run (s1014 row 114), empty while no
            size is offered. `openlitespeed` is free and always first (the default). `litespeed` (LiteSpeed Enterprise, a
            monthly licence added to the server line) is listed only with its licence price per currency the sizes are shown
            in; absent when it cannot be priced.
        refusal (None | SiteOwnVpsRefusalType0): Why this site cannot move now (null when it can): `message` in English
            for SDKs, `key` the refusal catalogue key a screen translates, with `params`.
        enrol_open (bool): Whether a paid basket would be enrolled today. While false, checkout refuses it.
        sizes (list[SiteOwnVpsSizesItem]):
        move (None | SiteOwnVpsMoveType0):
    """

    site_id: UUID
    offered: bool
    web_servers: list[SiteOwnVpsWebServersItem]
    refusal: None | SiteOwnVpsRefusalType0
    enrol_open: bool
    sizes: list[SiteOwnVpsSizesItem]
    move: None | SiteOwnVpsMoveType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_own_vps_move_type_0 import SiteOwnVpsMoveType0  # noqa: PLC0415
        from ..models.site_own_vps_refusal_type_0 import SiteOwnVpsRefusalType0  # noqa: PLC0415

        site_id = str(self.site_id)

        offered = self.offered

        web_servers = []
        for web_servers_item_data in self.web_servers:
            web_servers_item = web_servers_item_data.to_dict()
            web_servers.append(web_servers_item)

        refusal: dict[str, Any] | None
        if isinstance(self.refusal, SiteOwnVpsRefusalType0):
            refusal = self.refusal.to_dict()
        else:
            refusal = self.refusal

        enrol_open = self.enrol_open

        sizes = []
        for sizes_item_data in self.sizes:
            sizes_item = sizes_item_data.to_dict()
            sizes.append(sizes_item)

        move: dict[str, Any] | None
        if isinstance(self.move, SiteOwnVpsMoveType0):
            move = self.move.to_dict()
        else:
            move = self.move

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "offered": offered,
                "web_servers": web_servers,
                "refusal": refusal,
                "enrol_open": enrol_open,
                "sizes": sizes,
                "move": move,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_own_vps_move_type_0 import SiteOwnVpsMoveType0  # noqa: PLC0415
        from ..models.site_own_vps_refusal_type_0 import SiteOwnVpsRefusalType0  # noqa: PLC0415
        from ..models.site_own_vps_sizes_item import SiteOwnVpsSizesItem  # noqa: PLC0415
        from ..models.site_own_vps_web_servers_item import SiteOwnVpsWebServersItem  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        offered = d.pop("offered")

        web_servers = []
        _web_servers = d.pop("web_servers")
        for web_servers_item_data in _web_servers:
            web_servers_item = SiteOwnVpsWebServersItem.from_dict(web_servers_item_data)

            web_servers.append(web_servers_item)

        def _parse_refusal(data: object) -> None | SiteOwnVpsRefusalType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refusal_type_0 = SiteOwnVpsRefusalType0.from_dict(data)

                return refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteOwnVpsRefusalType0, data)

        refusal = _parse_refusal(d.pop("refusal"))

        enrol_open = d.pop("enrol_open")

        sizes = []
        _sizes = d.pop("sizes")
        for sizes_item_data in _sizes:
            sizes_item = SiteOwnVpsSizesItem.from_dict(sizes_item_data)

            sizes.append(sizes_item)

        def _parse_move(data: object) -> None | SiteOwnVpsMoveType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                move_type_0 = SiteOwnVpsMoveType0.from_dict(data)

                return move_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteOwnVpsMoveType0, data)

        move = _parse_move(d.pop("move"))

        site_own_vps = cls(
            site_id=site_id,
            offered=offered,
            web_servers=web_servers,
            refusal=refusal,
            enrol_open=enrol_open,
            sizes=sizes,
            move=move,
        )

        site_own_vps.additional_properties = d
        return site_own_vps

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
