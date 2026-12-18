from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_own_vps_quote_web_server import SiteOwnVpsQuoteWebServer

if TYPE_CHECKING:
    from ..models.site_own_vps_quote_lines_item import SiteOwnVpsQuoteLinesItem


T = TypeVar("T", bound="SiteOwnVpsQuote")


@_attrs_define
class SiteOwnVpsQuote:
    """The open basket that moves the website — one server line, nothing charged.

    Attributes:
        site_id (UUID):
        cart_id (UUID): Pay it through the ordinary checkout.
        web_server (SiteOwnVpsQuoteWebServer):
        licence_minor (int): The LiteSpeed Enterprise licence part of the server line's amount (already inside it),
            minor units a month; 0 for OpenLiteSpeed.
        currency (str):
        total_minor (int): Monthly total before tax, minor units.
        charged (bool): Always false — a quote never charges.
        lines (list[SiteOwnVpsQuoteLinesItem]):
    """

    site_id: UUID
    cart_id: UUID
    web_server: SiteOwnVpsQuoteWebServer
    licence_minor: int
    currency: str
    total_minor: int
    charged: bool
    lines: list[SiteOwnVpsQuoteLinesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        cart_id = str(self.cart_id)

        web_server = self.web_server.value

        licence_minor = self.licence_minor

        currency = self.currency

        total_minor = self.total_minor

        charged = self.charged

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "cart_id": cart_id,
                "web_server": web_server,
                "licence_minor": licence_minor,
                "currency": currency,
                "total_minor": total_minor,
                "charged": charged,
                "lines": lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_own_vps_quote_lines_item import SiteOwnVpsQuoteLinesItem  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        cart_id = UUID(d.pop("cart_id"))

        web_server = SiteOwnVpsQuoteWebServer(d.pop("web_server"))

        licence_minor = d.pop("licence_minor")

        currency = d.pop("currency")

        total_minor = d.pop("total_minor")

        charged = d.pop("charged")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = SiteOwnVpsQuoteLinesItem.from_dict(lines_item_data)

            lines.append(lines_item)

        site_own_vps_quote = cls(
            site_id=site_id,
            cart_id=cart_id,
            web_server=web_server,
            licence_minor=licence_minor,
            currency=currency,
            total_minor=total_minor,
            charged=charged,
            lines=lines,
        )

        site_own_vps_quote.additional_properties = d
        return site_own_vps_quote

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
