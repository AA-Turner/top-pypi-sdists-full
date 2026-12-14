from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PostLeadStoreShareOutboundCheckResponse200ResultsItem")


@_attrs_define
class PostLeadStoreShareOutboundCheckResponse200ResultsItem:
    """
    Attributes:
        index (int):
        request_id (str):
        verdict (str): `ok`, or why V2 would refuse or not send it (`duplicate_person`, `in_v2_outreach`,
            `not_importable`, `bad_campaign`, `invalid_syntax`, or a push-intake reason).
    """

    index: int
    request_id: str
    verdict: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        index = self.index

        request_id = self.request_id

        verdict = self.verdict

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "index": index,
                "request_id": request_id,
                "verdict": verdict,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        index = d.pop("index")

        request_id = d.pop("request_id")

        verdict = d.pop("verdict")

        post_lead_store_share_outbound_check_response_200_results_item = cls(
            index=index,
            request_id=request_id,
            verdict=verdict,
        )

        post_lead_store_share_outbound_check_response_200_results_item.additional_properties = d
        return post_lead_store_share_outbound_check_response_200_results_item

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
