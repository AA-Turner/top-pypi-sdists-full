from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeMonitorCreate")


@_attrs_define
class UptimeMonitorCreate:
    """
    Attributes:
        url (str): Any public http(s) address. Stored canonicalised — userinfo stripped, fragment dropped, default port
            removed — so what is measured, cached and shown are the same string. Example: https://example.com/.
        name (str | Unset): What to call it on screen. Blank falls back to the host. ⛔ `name`, not `label`: `label` is
            an attribute of DRF's `Field` and cannot be a serializer field name, and a read key that differs from its write
            key is worse than renaming both.
        expect_text (str | Unset): Text that must appear in the response for the check to pass. ⭐ This is what catches
            the failure a status code cannot — a site whose database has gone but whose index still answers `200` with an
            empty page.
        check_from (None | str | Unset): ISO 3166-1 alpha-2 country the second-opinion check runs from, for a site that
            answers only visitors in one country. Empty or null checks from any of our locations. ⛔ A country we cannot
            check from is refused with 422 naming the countries we can (`check_from_countries` on the list) — never a silent
            fallback to another country, which would read a geofenced site as down.
    """

    url: str
    name: str | Unset = UNSET
    expect_text: str | Unset = UNSET
    check_from: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        name = self.name

        expect_text = self.expect_text

        check_from: None | str | Unset
        if isinstance(self.check_from, Unset):
            check_from = UNSET
        else:
            check_from = self.check_from

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if expect_text is not UNSET:
            field_dict["expect_text"] = expect_text
        if check_from is not UNSET:
            field_dict["check_from"] = check_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        name = d.pop("name", UNSET)

        expect_text = d.pop("expect_text", UNSET)

        def _parse_check_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        check_from = _parse_check_from(d.pop("check_from", UNSET))

        uptime_monitor_create = cls(
            url=url,
            name=name,
            expect_text=expect_text,
            check_from=check_from,
        )

        uptime_monitor_create.additional_properties = d
        return uptime_monitor_create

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
