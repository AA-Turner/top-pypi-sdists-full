from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ConnectorBrand")


@_attrs_define
class ConnectorBrand:
    """Which face the Zinn® Connector plugin wears on a paired site (ANS-209 / P7-229). `white_label` is true only when the
    site's organisation is a CLIENT of a white-label reseller: the plugin then shows `name` (or neutral wording when it
    is empty) and never our name, links or adverts. The reseller itself, a client of an unbranded reseller and a direct
    customer all get `white_label: false` and the plugin's own copy.

        Attributes:
            white_label (bool):
            name (str): The reseller's name; empty when not white-labelled or when it has no usable name.
            support_url (str): Where the site owner gets help under the brand; empty when none is set.
            dashboard_url (str): The reseller's own dashboard (`https://<host>`, no trailing slash) the plugin's dashboard
                links point at; empty when the reseller serves none (the plugin keeps its own link). Never one of our hosts.
    """

    white_label: bool
    name: str
    support_url: str
    dashboard_url: str

    def to_dict(self) -> dict[str, Any]:
        white_label = self.white_label

        name = self.name

        support_url = self.support_url

        dashboard_url = self.dashboard_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "white_label": white_label,
                "name": name,
                "support_url": support_url,
                "dashboard_url": dashboard_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        white_label = d.pop("white_label")

        name = d.pop("name")

        support_url = d.pop("support_url")

        dashboard_url = d.pop("dashboard_url")

        connector_brand = cls(
            white_label=white_label,
            name=name,
            support_url=support_url,
            dashboard_url=dashboard_url,
        )

        return connector_brand
