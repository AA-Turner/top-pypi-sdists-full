from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoEdgeUpdateResultPurgeType0")


@_attrs_define
class SeoEdgeUpdateResultPurgeType0:
    """
    Attributes:
        site_id (UUID | Unset):
        purged (Any | Unset): `everything`, or the number of pages purged.
        server (bool | Unset): The server's own cache was cleared too.
        edge (bool | Unset): The CDN cache was purged.
    """

    site_id: UUID | Unset = UNSET
    purged: Any | Unset = UNSET
    server: bool | Unset = UNSET
    edge: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        purged = self.purged

        server = self.server

        edge = self.edge

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if purged is not UNSET:
            field_dict["purged"] = purged
        if server is not UNSET:
            field_dict["server"] = server
        if edge is not UNSET:
            field_dict["edge"] = edge

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        purged = d.pop("purged", UNSET)

        server = d.pop("server", UNSET)

        edge = d.pop("edge", UNSET)

        seo_edge_update_result_purge_type_0 = cls(
            site_id=site_id,
            purged=purged,
            server=server,
            edge=edge,
        )

        seo_edge_update_result_purge_type_0.additional_properties = d
        return seo_edge_update_result_purge_type_0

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
