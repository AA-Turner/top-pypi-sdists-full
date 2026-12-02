from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.preview_ads_microsoft_import_google_response_200_data_item_state import (
    PreviewAdsMicrosoftImportGoogleResponse200DataItemState,
)

T = TypeVar("T", bound="PreviewAdsMicrosoftImportGoogleResponse200DataItem")


@_attrs_define
class PreviewAdsMicrosoftImportGoogleResponse200DataItem:
    """
    Attributes:
        google_campaign_id (str):
        name (str):
        state (PreviewAdsMicrosoftImportGoogleResponse200DataItemState):
        daily_budget_micros (int): Account currency micros; a shared Google budget split between its campaigns.
        max_cpc_micros (int):
        ad_groups (int):
        keywords (int):
        negatives (int):
        dropped_targets (int): Google location targets with no Microsoft equivalent (regions, cities).
        change_id (None | UUID): The pending Microsoft change (after POST).
    """

    google_campaign_id: str
    name: str
    state: PreviewAdsMicrosoftImportGoogleResponse200DataItemState
    daily_budget_micros: int
    max_cpc_micros: int
    ad_groups: int
    keywords: int
    negatives: int
    dropped_targets: int
    change_id: None | UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        google_campaign_id = self.google_campaign_id

        name = self.name

        state = self.state.value

        daily_budget_micros = self.daily_budget_micros

        max_cpc_micros = self.max_cpc_micros

        ad_groups = self.ad_groups

        keywords = self.keywords

        negatives = self.negatives

        dropped_targets = self.dropped_targets

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "google_campaign_id": google_campaign_id,
                "name": name,
                "state": state,
                "daily_budget_micros": daily_budget_micros,
                "max_cpc_micros": max_cpc_micros,
                "ad_groups": ad_groups,
                "keywords": keywords,
                "negatives": negatives,
                "dropped_targets": dropped_targets,
                "change_id": change_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        google_campaign_id = d.pop("google_campaign_id")

        name = d.pop("name")

        state = PreviewAdsMicrosoftImportGoogleResponse200DataItemState(d.pop("state"))

        daily_budget_micros = d.pop("daily_budget_micros")

        max_cpc_micros = d.pop("max_cpc_micros")

        ad_groups = d.pop("ad_groups")

        keywords = d.pop("keywords")

        negatives = d.pop("negatives")

        dropped_targets = d.pop("dropped_targets")

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        preview_ads_microsoft_import_google_response_200_data_item = cls(
            google_campaign_id=google_campaign_id,
            name=name,
            state=state,
            daily_budget_micros=daily_budget_micros,
            max_cpc_micros=max_cpc_micros,
            ad_groups=ad_groups,
            keywords=keywords,
            negatives=negatives,
            dropped_targets=dropped_targets,
            change_id=change_id,
        )

        preview_ads_microsoft_import_google_response_200_data_item.additional_properties = d
        return preview_ads_microsoft_import_google_response_200_data_item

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
