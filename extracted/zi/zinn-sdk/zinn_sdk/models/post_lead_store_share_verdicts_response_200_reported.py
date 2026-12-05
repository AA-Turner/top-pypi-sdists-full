from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PostLeadStoreShareVerdictsResponse200Reported")


@_attrs_define
class PostLeadStoreShareVerdictsResponse200Reported:
    """
    Attributes:
        written (int):
        stale (int):
        rejected (int):
    """

    written: int
    stale: int
    rejected: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        written = self.written

        stale = self.stale

        rejected = self.rejected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "written": written,
                "stale": stale,
                "rejected": rejected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        written = d.pop("written")

        stale = d.pop("stale")

        rejected = d.pop("rejected")

        post_lead_store_share_verdicts_response_200_reported = cls(
            written=written,
            stale=stale,
            rejected=rejected,
        )

        post_lead_store_share_verdicts_response_200_reported.additional_properties = d
        return post_lead_store_share_verdicts_response_200_reported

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
