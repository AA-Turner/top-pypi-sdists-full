from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FootprintRunDetailSitesItem")


@_attrs_define
class FootprintRunDetailSitesItem:
    """
    Attributes:
        domain (str):
        hosted (bool):
        measured (bool):
        reachable (bool):
        https (bool):
        site_id (None | Unset | UUID): The hosted site's id, so a finding's fix opens that site's panel; null for a site
            hosted elsewhere.
    """

    domain: str
    hosted: bool
    measured: bool
    reachable: bool
    https: bool
    site_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        hosted = self.hosted

        measured = self.measured

        reachable = self.reachable

        https = self.https

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "hosted": hosted,
                "measured": measured,
                "reachable": reachable,
                "https": https,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        hosted = d.pop("hosted")

        measured = d.pop("measured")

        reachable = d.pop("reachable")

        https = d.pop("https")

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        footprint_run_detail_sites_item = cls(
            domain=domain,
            hosted=hosted,
            measured=measured,
            reachable=reachable,
            https=https,
            site_id=site_id,
        )

        footprint_run_detail_sites_item.additional_properties = d
        return footprint_run_detail_sites_item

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
