from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailServiceSite")


@_attrs_define
class MailServiceSite:
    """The site serving a mail service's domain. Placement details (which fleet worker, which machine) are deliberately
    absent: they name our own infrastructure and answer no question a customer has.

        Attributes:
            id (str): The site's id.
            name (str): The site's name, falling back to its domain.
            status (str): The site's lifecycle state.
            product_line (str): The product line the site is on — what decides `mailbox_provisioning`.
    """

    id: str
    name: str
    status: str
    product_line: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        status = self.status

        product_line = self.product_line

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "product_line": product_line,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        status = d.pop("status")

        product_line = d.pop("product_line")

        mail_service_site = cls(
            id=id,
            name=name,
            status=status,
            product_line=product_line,
        )

        mail_service_site.additional_properties = d
        return mail_service_site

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
