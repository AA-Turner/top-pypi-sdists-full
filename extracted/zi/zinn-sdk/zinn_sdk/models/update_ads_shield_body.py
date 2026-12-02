from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsShieldBody")


@_attrs_define
class UpdateAdsShieldBody:
    """
    Attributes:
        org_id (UUID | Unset):
        enabled (bool | Unset):
        avg_cpc_minor (int | Unset):
        currency (str | Unset):
        conversion_paths (list[str] | Unset):
        exclusions_enabled (bool | Unset): Propose IP and placement exclusions to the connected Google Ads accounts.
        placements_enabled (bool | Unset): The placement guard (za-N18): propose excluding Display, Video and
            Performance Max placements (websites, apps, YouTube channels and videos) that spend with no result, and junk
            classes (mobile apps, children's videos). Approve-first by default; the first batch on a connection always waits
            for a person.
    """

    org_id: UUID | Unset = UNSET
    enabled: bool | Unset = UNSET
    avg_cpc_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    conversion_paths: list[str] | Unset = UNSET
    exclusions_enabled: bool | Unset = UNSET
    placements_enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        enabled = self.enabled

        avg_cpc_minor = self.avg_cpc_minor

        currency = self.currency

        conversion_paths: list[str] | Unset = UNSET
        if not isinstance(self.conversion_paths, Unset):
            conversion_paths = self.conversion_paths

        exclusions_enabled = self.exclusions_enabled

        placements_enabled = self.placements_enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if avg_cpc_minor is not UNSET:
            field_dict["avg_cpc_minor"] = avg_cpc_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if conversion_paths is not UNSET:
            field_dict["conversion_paths"] = conversion_paths
        if exclusions_enabled is not UNSET:
            field_dict["exclusions_enabled"] = exclusions_enabled
        if placements_enabled is not UNSET:
            field_dict["placements_enabled"] = placements_enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        enabled = d.pop("enabled", UNSET)

        avg_cpc_minor = d.pop("avg_cpc_minor", UNSET)

        currency = d.pop("currency", UNSET)

        conversion_paths = cast(list[str], d.pop("conversion_paths", UNSET))

        exclusions_enabled = d.pop("exclusions_enabled", UNSET)

        placements_enabled = d.pop("placements_enabled", UNSET)

        update_ads_shield_body = cls(
            org_id=org_id,
            enabled=enabled,
            avg_cpc_minor=avg_cpc_minor,
            currency=currency,
            conversion_paths=conversion_paths,
            exclusions_enabled=exclusions_enabled,
            placements_enabled=placements_enabled,
        )

        update_ads_shield_body.additional_properties = d
        return update_ads_shield_body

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
