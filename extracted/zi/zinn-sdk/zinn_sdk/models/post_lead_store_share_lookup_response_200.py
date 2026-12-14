from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.post_lead_store_share_lookup_response_200_results_item import (
        PostLeadStoreShareLookupResponse200ResultsItem,
    )


T = TypeVar("T", bound="PostLeadStoreShareLookupResponse200")


@_attrs_define
class PostLeadStoreShareLookupResponse200:
    """
    Attributes:
        project (str):
        results (list[PostLeadStoreShareLookupResponse200ResultsItem]):
    """

    project: str
    results: list[PostLeadStoreShareLookupResponse200ResultsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        project = self.project

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "project": project,
                "results": results,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_lookup_response_200_results_item import (
            PostLeadStoreShareLookupResponse200ResultsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        project = d.pop("project")

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = PostLeadStoreShareLookupResponse200ResultsItem.from_dict(results_item_data)

            results.append(results_item)

        post_lead_store_share_lookup_response_200 = cls(
            project=project,
            results=results,
        )

        post_lead_store_share_lookup_response_200.additional_properties = d
        return post_lead_store_share_lookup_response_200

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
