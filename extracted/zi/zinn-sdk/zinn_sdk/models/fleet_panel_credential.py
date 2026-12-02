from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_panel_credential_panel import FleetPanelCredentialPanel

T = TypeVar("T", bound="FleetPanelCredential")


@_attrs_define
class FleetPanelCredential:
    """One panel's address and sign-in. ⚠️ `note` is load-bearing: "this panel has no standalone login" and "we do not hold
    this box's credential" are different facts, and an empty `password` alone renders them identically.

        Attributes:
            panel (FleetPanelCredentialPanel):
            title (str): Human name, e.g. "LiteSpeed WebAdmin".
            url (str): `https://<panel>-<hostname>.zinndigital.com`. Empty only for a panel kind that is not published.
            username (str):
            password (str):
            note (str): Why a blank username/password is blank. Empty when both are supplied.
    """

    panel: FleetPanelCredentialPanel
    title: str
    url: str
    username: str
    password: str
    note: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        panel = self.panel.value

        title = self.title

        url = self.url

        username = self.username

        password = self.password

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "panel": panel,
                "title": title,
                "url": url,
                "username": username,
                "password": password,
                "note": note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        panel = FleetPanelCredentialPanel(d.pop("panel"))

        title = d.pop("title")

        url = d.pop("url")

        username = d.pop("username")

        password = d.pop("password")

        note = d.pop("note")

        fleet_panel_credential = cls(
            panel=panel,
            title=title,
            url=url,
            username=username,
            password=password,
            note=note,
        )

        fleet_panel_credential.additional_properties = d
        return fleet_panel_credential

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
