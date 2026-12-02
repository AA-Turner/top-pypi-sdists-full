from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.extend_site_cleanup_response_200_data_kind import ExtendSiteCleanupResponse200DataKind

T = TypeVar("T", bound="ExtendSiteCleanupResponse200Data")


@_attrs_define
class ExtendSiteCleanupResponse200Data:
    """
    Attributes:
        id (UUID):
        kind (ExtendSiteCleanupResponse200DataKind):
        org_id (UUID):
        extended_days (int):
    """

    id: UUID
    kind: ExtendSiteCleanupResponse200DataKind
    org_id: UUID
    extended_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        org_id = str(self.org_id)

        extended_days = self.extended_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "org_id": org_id,
                "extended_days": extended_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = ExtendSiteCleanupResponse200DataKind(d.pop("kind"))

        org_id = UUID(d.pop("org_id"))

        extended_days = d.pop("extended_days")

        extend_site_cleanup_response_200_data = cls(
            id=id,
            kind=kind,
            org_id=org_id,
            extended_days=extended_days,
        )

        extend_site_cleanup_response_200_data.additional_properties = d
        return extend_site_cleanup_response_200_data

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
