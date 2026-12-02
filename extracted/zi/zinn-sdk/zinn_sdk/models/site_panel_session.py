from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePanelSession")


@_attrs_define
class SitePanelSession:
    """One freshly minted, single-use HTTPS link into a per-site panel (see `createSitePanelSession`). Valid for 180
    seconds and destroyed by the box on first use, so it is meant to be opened immediately and never stored.

        Attributes:
            url (str): The HTTPS single-use SSO link. Never null on a `200` — a site with no panel to open is a `409`.
            reason (str | Unset): Empty on success; present so one client component can render both shapes.
    """

    url: str
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        reason = d.pop("reason", UNSET)

        site_panel_session = cls(
            url=url,
            reason=reason,
        )

        site_panel_session.additional_properties = d
        return site_panel_session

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
