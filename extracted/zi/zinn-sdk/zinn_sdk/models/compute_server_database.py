from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerDatabase")


@_attrs_define
class ComputeServerDatabase:
    """
    Attributes:
        name (str):
        size_bytes (int): Data plus indexes, as MariaDB accounts them.
        site_domain (None | str): The site this database belongs to, or null for a free database.
        deletable (bool): False for a site's database, which is deleted with its site.
    """

    name: str
    size_bytes: int
    site_domain: None | str
    deletable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        size_bytes = self.size_bytes

        site_domain: None | str
        site_domain = self.site_domain

        deletable = self.deletable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "size_bytes": size_bytes,
                "site_domain": site_domain,
                "deletable": deletable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        size_bytes = d.pop("size_bytes")

        def _parse_site_domain(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        site_domain = _parse_site_domain(d.pop("site_domain"))

        deletable = d.pop("deletable")

        compute_server_database = cls(
            name=name,
            size_bytes=size_bytes,
            site_domain=site_domain,
            deletable=deletable,
        )

        compute_server_database.additional_properties = d
        return compute_server_database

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
