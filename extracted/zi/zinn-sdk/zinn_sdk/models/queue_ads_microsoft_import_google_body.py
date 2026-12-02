from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="QueueAdsMicrosoftImportGoogleBody")


@_attrs_define
class QueueAdsMicrosoftImportGoogleBody:
    """
    Attributes:
        google_connection_id (UUID):
        campaign_ids (list[str] | Unset):
        max_cpc_micros (int | Unset):
    """

    google_connection_id: UUID
    campaign_ids: list[str] | Unset = UNSET
    max_cpc_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        google_connection_id = str(self.google_connection_id)

        campaign_ids: list[str] | Unset = UNSET
        if not isinstance(self.campaign_ids, Unset):
            campaign_ids = self.campaign_ids

        max_cpc_micros = self.max_cpc_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "google_connection_id": google_connection_id,
            }
        )
        if campaign_ids is not UNSET:
            field_dict["campaign_ids"] = campaign_ids
        if max_cpc_micros is not UNSET:
            field_dict["max_cpc_micros"] = max_cpc_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        google_connection_id = UUID(d.pop("google_connection_id"))

        campaign_ids = cast(list[str], d.pop("campaign_ids", UNSET))

        max_cpc_micros = d.pop("max_cpc_micros", UNSET)

        queue_ads_microsoft_import_google_body = cls(
            google_connection_id=google_connection_id,
            campaign_ids=campaign_ids,
            max_cpc_micros=max_cpc_micros,
        )

        queue_ads_microsoft_import_google_body.additional_properties = d
        return queue_ads_microsoft_import_google_body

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
