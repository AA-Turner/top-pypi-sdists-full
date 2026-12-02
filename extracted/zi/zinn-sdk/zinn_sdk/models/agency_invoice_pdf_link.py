from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgencyInvoicePdfLink")


@_attrs_define
class AgencyInvoicePdfLink:
    """
    Attributes:
        url (str): ⛔ A signed URL, and therefore a **credential** until it expires. Do not log it, persist it or put it
            in a query string of your own — hand it to the thing that will fetch it and let it lapse.
        expires_at (datetime.datetime): When the signature stops verifying. ⛔ An absolute instant, not a duration — the
            spec said `expires_in` for one commit and the handler read a field that does not exist, which was an
            `AttributeError` inside the view and a **500 on every PDF download**.
    """

    url: str
    expires_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        agency_invoice_pdf_link = cls(
            url=url,
            expires_at=expires_at,
        )

        agency_invoice_pdf_link.additional_properties = d
        return agency_invoice_pdf_link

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
