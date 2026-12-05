from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.post_lead_store_share_verdicts_response_200_reported import (
        PostLeadStoreShareVerdictsResponse200Reported,
    )
    from ..models.post_lead_store_share_verdicts_response_200_verdicts import (
        PostLeadStoreShareVerdictsResponse200Verdicts,
    )


T = TypeVar("T", bound="PostLeadStoreShareVerdictsResponse200")


@_attrs_define
class PostLeadStoreShareVerdictsResponse200:
    """
    Attributes:
        verdicts (PostLeadStoreShareVerdictsResponse200Verdicts):
        reported (PostLeadStoreShareVerdictsResponse200Reported):
    """

    verdicts: PostLeadStoreShareVerdictsResponse200Verdicts
    reported: PostLeadStoreShareVerdictsResponse200Reported
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verdicts = self.verdicts.to_dict()

        reported = self.reported.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verdicts": verdicts,
                "reported": reported,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_verdicts_response_200_reported import (
            PostLeadStoreShareVerdictsResponse200Reported,  # noqa: PLC0415
        )
        from ..models.post_lead_store_share_verdicts_response_200_verdicts import (
            PostLeadStoreShareVerdictsResponse200Verdicts,  # noqa: PLC0415
        )

        d = dict(src_dict)
        verdicts = PostLeadStoreShareVerdictsResponse200Verdicts.from_dict(d.pop("verdicts"))

        reported = PostLeadStoreShareVerdictsResponse200Reported.from_dict(d.pop("reported"))

        post_lead_store_share_verdicts_response_200 = cls(
            verdicts=verdicts,
            reported=reported,
        )

        post_lead_store_share_verdicts_response_200.additional_properties = d
        return post_lead_store_share_verdicts_response_200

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
