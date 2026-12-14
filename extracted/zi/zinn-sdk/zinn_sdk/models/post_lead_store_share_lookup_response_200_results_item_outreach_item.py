from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_lead_store_share_lookup_response_200_results_item_outreach_item_source import (
    PostLeadStoreShareLookupResponse200ResultsItemOutreachItemSource,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareLookupResponse200ResultsItemOutreachItem")


@_attrs_define
class PostLeadStoreShareLookupResponse200ResultsItemOutreachItem:
    """
    Attributes:
        source (PostLeadStoreShareLookupResponse200ResultsItemOutreachItemSource):
        status (str):
        project (None | str | Unset):
        campaign (None | str | Unset):
    """

    source: PostLeadStoreShareLookupResponse200ResultsItemOutreachItemSource
    status: str
    project: None | str | Unset = UNSET
    campaign: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        status = self.status

        project: None | str | Unset
        if isinstance(self.project, Unset):
            project = UNSET
        else:
            project = self.project

        campaign: None | str | Unset
        if isinstance(self.campaign, Unset):
            campaign = UNSET
        else:
            campaign = self.campaign

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "status": status,
            }
        )
        if project is not UNSET:
            field_dict["project"] = project
        if campaign is not UNSET:
            field_dict["campaign"] = campaign

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = PostLeadStoreShareLookupResponse200ResultsItemOutreachItemSource(d.pop("source"))

        status = d.pop("status")

        def _parse_project(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        project = _parse_project(d.pop("project", UNSET))

        def _parse_campaign(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        campaign = _parse_campaign(d.pop("campaign", UNSET))

        post_lead_store_share_lookup_response_200_results_item_outreach_item = cls(
            source=source,
            status=status,
            project=project,
            campaign=campaign,
        )

        post_lead_store_share_lookup_response_200_results_item_outreach_item.additional_properties = d
        return post_lead_store_share_lookup_response_200_results_item_outreach_item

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
