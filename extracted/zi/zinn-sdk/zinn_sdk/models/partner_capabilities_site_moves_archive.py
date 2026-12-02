from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerCapabilitiesSiteMovesArchive")


@_attrs_define
class PartnerCapabilitiesSiteMovesArchive:
    """
    Attributes:
        formats (list[str]):
        layout (str):
        max_bytes (int | None): Always `null`: a move has NO size limit (D28455). Room is made for a large archive (the
            site's disk quota is raised, the target box is waited on); it is slower, never refused. `archive_too_large` is
            no longer returned.
    """

    formats: list[str]
    layout: str
    max_bytes: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        formats = self.formats

        layout = self.layout

        max_bytes: int | None
        max_bytes = self.max_bytes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "formats": formats,
                "layout": layout,
                "max_bytes": max_bytes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        formats = cast(list[str], d.pop("formats"))

        layout = d.pop("layout")

        def _parse_max_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_bytes = _parse_max_bytes(d.pop("max_bytes"))

        partner_capabilities_site_moves_archive = cls(
            formats=formats,
            layout=layout,
            max_bytes=max_bytes,
        )

        partner_capabilities_site_moves_archive.additional_properties = d
        return partner_capabilities_site_moves_archive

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
