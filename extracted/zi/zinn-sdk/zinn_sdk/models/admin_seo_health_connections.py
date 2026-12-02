from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_seo_health_connections_versions_item import AdminSeoHealthConnectionsVersionsItem


T = TypeVar("T", bound="AdminSeoHealthConnections")


@_attrs_define
class AdminSeoHealthConnections:
    """
    Attributes:
        active (int | Unset):
        revoked (int | Unset):
        versions (list[AdminSeoHealthConnectionsVersionsItem] | Unset): Zinn® SEO versions in the field: ACTIVE
            connections grouped by the plugin version their last call reported (refreshed from the plugin's User-Agent on
            every authenticated call, P5-067), most-used first. An empty version means the site has not called since it
            connected with no version.
    """

    active: int | Unset = UNSET
    revoked: int | Unset = UNSET
    versions: list[AdminSeoHealthConnectionsVersionsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        active = self.active

        revoked = self.revoked

        versions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.versions, Unset):
            versions = []
            for versions_item_data in self.versions:
                versions_item = versions_item_data.to_dict()
                versions.append(versions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if active is not UNSET:
            field_dict["active"] = active
        if revoked is not UNSET:
            field_dict["revoked"] = revoked
        if versions is not UNSET:
            field_dict["versions"] = versions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_seo_health_connections_versions_item import AdminSeoHealthConnectionsVersionsItem  # noqa: PLC0415

        d = dict(src_dict)
        active = d.pop("active", UNSET)

        revoked = d.pop("revoked", UNSET)

        _versions = d.pop("versions", UNSET)
        versions: list[AdminSeoHealthConnectionsVersionsItem] | Unset = UNSET
        if _versions is not UNSET:
            versions = []
            for versions_item_data in _versions:
                versions_item = AdminSeoHealthConnectionsVersionsItem.from_dict(versions_item_data)

                versions.append(versions_item)

        admin_seo_health_connections = cls(
            active=active,
            revoked=revoked,
            versions=versions,
        )

        admin_seo_health_connections.additional_properties = d
        return admin_seo_health_connections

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
