from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_site_move_switch_records_item import PartnerSiteMoveSwitchRecordsItem


T = TypeVar("T", bound="PartnerSiteMoveSwitch")


@_attrs_define
class PartnerSiteMoveSwitch:
    """EXACTLY what to publish for the domain to be served by us.

    Attributes:
        records (list[PartnerSiteMoveSwitchRecordsItem]):
        ssl_mode (None | str):
        ssl_mode_after_live (None | str):
        www (bool):
        no_ipv6 (bool): Publish no AAAA — the hosting box has no IPv6 address.
    """

    records: list[PartnerSiteMoveSwitchRecordsItem]
    ssl_mode: None | str
    ssl_mode_after_live: None | str
    www: bool
    no_ipv6: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        ssl_mode: None | str
        ssl_mode = self.ssl_mode

        ssl_mode_after_live: None | str
        ssl_mode_after_live = self.ssl_mode_after_live

        www = self.www

        no_ipv6 = self.no_ipv6

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "records": records,
                "ssl_mode": ssl_mode,
                "ssl_mode_after_live": ssl_mode_after_live,
                "www": www,
                "no_ipv6": no_ipv6,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_site_move_switch_records_item import PartnerSiteMoveSwitchRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = PartnerSiteMoveSwitchRecordsItem.from_dict(records_item_data)

            records.append(records_item)

        def _parse_ssl_mode(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        ssl_mode = _parse_ssl_mode(d.pop("ssl_mode"))

        def _parse_ssl_mode_after_live(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        ssl_mode_after_live = _parse_ssl_mode_after_live(d.pop("ssl_mode_after_live"))

        www = d.pop("www")

        no_ipv6 = d.pop("no_ipv6")

        partner_site_move_switch = cls(
            records=records,
            ssl_mode=ssl_mode,
            ssl_mode_after_live=ssl_mode_after_live,
            www=www,
            no_ipv6=no_ipv6,
        )

        partner_site_move_switch.additional_properties = d
        return partner_site_move_switch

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
