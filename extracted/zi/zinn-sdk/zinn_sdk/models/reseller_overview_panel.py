from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_overview_panel_dns_records_item import ResellerOverviewPanelDnsRecordsItem


T = TypeVar("T", bound="ResellerOverviewPanel")


@_attrs_define
class ResellerOverviewPanel:
    """
    Attributes:
        default_url (str):
        custom_hostname (str):
        custom_hostname_active (bool): Serving, not merely typed. `live_url` falls back to ours until this is true,
            because linking a client at a host that does not answer locks them out of their own account.
        live_url (str):
        status (str):
        dns_records (list[ResellerOverviewPanelDnsRecordsItem]):
        brand_name (str):
        logo_url (str):
        primary_colour (str):
        manage_route (str):
    """

    default_url: str
    custom_hostname: str
    custom_hostname_active: bool
    live_url: str
    status: str
    dns_records: list[ResellerOverviewPanelDnsRecordsItem]
    brand_name: str
    logo_url: str
    primary_colour: str
    manage_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        default_url = self.default_url

        custom_hostname = self.custom_hostname

        custom_hostname_active = self.custom_hostname_active

        live_url = self.live_url

        status = self.status

        dns_records = []
        for dns_records_item_data in self.dns_records:
            dns_records_item = dns_records_item_data.to_dict()
            dns_records.append(dns_records_item)

        brand_name = self.brand_name

        logo_url = self.logo_url

        primary_colour = self.primary_colour

        manage_route = self.manage_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "default_url": default_url,
                "custom_hostname": custom_hostname,
                "custom_hostname_active": custom_hostname_active,
                "live_url": live_url,
                "status": status,
                "dns_records": dns_records,
                "brand_name": brand_name,
                "logo_url": logo_url,
                "primary_colour": primary_colour,
                "manage_route": manage_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_overview_panel_dns_records_item import ResellerOverviewPanelDnsRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        default_url = d.pop("default_url")

        custom_hostname = d.pop("custom_hostname")

        custom_hostname_active = d.pop("custom_hostname_active")

        live_url = d.pop("live_url")

        status = d.pop("status")

        dns_records = []
        _dns_records = d.pop("dns_records")
        for dns_records_item_data in _dns_records:
            dns_records_item = ResellerOverviewPanelDnsRecordsItem.from_dict(dns_records_item_data)

            dns_records.append(dns_records_item)

        brand_name = d.pop("brand_name")

        logo_url = d.pop("logo_url")

        primary_colour = d.pop("primary_colour")

        manage_route = d.pop("manage_route")

        reseller_overview_panel = cls(
            default_url=default_url,
            custom_hostname=custom_hostname,
            custom_hostname_active=custom_hostname_active,
            live_url=live_url,
            status=status,
            dns_records=dns_records,
            brand_name=brand_name,
            logo_url=logo_url,
            primary_colour=primary_colour,
            manage_route=manage_route,
        )

        reseller_overview_panel.additional_properties = d
        return reseller_overview_panel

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
