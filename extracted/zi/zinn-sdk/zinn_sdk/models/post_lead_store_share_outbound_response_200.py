from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.post_lead_store_share_outbound_response_200_refused_item import (
        PostLeadStoreShareOutboundResponse200RefusedItem,
    )


T = TypeVar("T", bound="PostLeadStoreShareOutboundResponse200")


@_attrs_define
class PostLeadStoreShareOutboundResponse200:
    """
    Attributes:
        accepted (int):
        duplicate (int):
        refused (list[PostLeadStoreShareOutboundResponse200RefusedItem]):
    """

    accepted: int
    duplicate: int
    refused: list[PostLeadStoreShareOutboundResponse200RefusedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        duplicate = self.duplicate

        refused = []
        for refused_item_data in self.refused:
            refused_item = refused_item_data.to_dict()
            refused.append(refused_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
                "duplicate": duplicate,
                "refused": refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_outbound_response_200_refused_item import (
            PostLeadStoreShareOutboundResponse200RefusedItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        accepted = d.pop("accepted")

        duplicate = d.pop("duplicate")

        refused = []
        _refused = d.pop("refused")
        for refused_item_data in _refused:
            refused_item = PostLeadStoreShareOutboundResponse200RefusedItem.from_dict(refused_item_data)

            refused.append(refused_item)

        post_lead_store_share_outbound_response_200 = cls(
            accepted=accepted,
            duplicate=duplicate,
            refused=refused,
        )

        post_lead_store_share_outbound_response_200.additional_properties = d
        return post_lead_store_share_outbound_response_200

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
