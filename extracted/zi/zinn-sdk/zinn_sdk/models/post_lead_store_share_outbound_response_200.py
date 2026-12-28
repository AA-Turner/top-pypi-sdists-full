from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.post_lead_store_share_outbound_response_200_held_reasons import (
        PostLeadStoreShareOutboundResponse200HeldReasons,
    )
    from ..models.post_lead_store_share_outbound_response_200_refused_item import (
        PostLeadStoreShareOutboundResponse200RefusedItem,
    )
    from ..models.post_lead_store_share_outbound_response_200_waits_item import (
        PostLeadStoreShareOutboundResponse200WaitsItem,
    )


T = TypeVar("T", bound="PostLeadStoreShareOutboundResponse200")


@_attrs_define
class PostLeadStoreShareOutboundResponse200:
    """
    Attributes:
        accepted (int):
        duplicate (int):
        refused (list[PostLeadStoreShareOutboundResponse200RefusedItem]):
        held (int | Unset): Only present when a row was HELD: queued with a reason, never refused and never mailed until
            released. `zh_launch_claim_store` rows from GB are held.
        waits (list[PostLeadStoreShareOutboundResponse200WaitsItem] | Unset): Only present when a queued row waits: the
            person has an open thread or a recent mail from another of our pools or projects. The row stays queued and is
            sent after `until`; the caller may offer another person now.
        held_reasons (PostLeadStoreShareOutboundResponse200HeldReasons | Unset):
    """

    accepted: int
    duplicate: int
    refused: list[PostLeadStoreShareOutboundResponse200RefusedItem]
    held: int | Unset = UNSET
    waits: list[PostLeadStoreShareOutboundResponse200WaitsItem] | Unset = UNSET
    held_reasons: PostLeadStoreShareOutboundResponse200HeldReasons | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        duplicate = self.duplicate

        refused = []
        for refused_item_data in self.refused:
            refused_item = refused_item_data.to_dict()
            refused.append(refused_item)

        held = self.held

        waits: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.waits, Unset):
            waits = []
            for waits_item_data in self.waits:
                waits_item = waits_item_data.to_dict()
                waits.append(waits_item)

        held_reasons: dict[str, Any] | Unset = UNSET
        if not isinstance(self.held_reasons, Unset):
            held_reasons = self.held_reasons.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
                "duplicate": duplicate,
                "refused": refused,
            }
        )
        if held is not UNSET:
            field_dict["held"] = held
        if waits is not UNSET:
            field_dict["waits"] = waits
        if held_reasons is not UNSET:
            field_dict["held_reasons"] = held_reasons

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_outbound_response_200_held_reasons import (
            PostLeadStoreShareOutboundResponse200HeldReasons,  # noqa: PLC0415
        )
        from ..models.post_lead_store_share_outbound_response_200_refused_item import (
            PostLeadStoreShareOutboundResponse200RefusedItem,  # noqa: PLC0415
        )
        from ..models.post_lead_store_share_outbound_response_200_waits_item import (
            PostLeadStoreShareOutboundResponse200WaitsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        accepted = d.pop("accepted")

        duplicate = d.pop("duplicate")

        refused = []
        _refused = d.pop("refused")
        for refused_item_data in _refused:
            refused_item = PostLeadStoreShareOutboundResponse200RefusedItem.from_dict(refused_item_data)

            refused.append(refused_item)

        held = d.pop("held", UNSET)

        _waits = d.pop("waits", UNSET)
        waits: list[PostLeadStoreShareOutboundResponse200WaitsItem] | Unset = UNSET
        if _waits is not UNSET:
            waits = []
            for waits_item_data in _waits:
                waits_item = PostLeadStoreShareOutboundResponse200WaitsItem.from_dict(waits_item_data)

                waits.append(waits_item)

        _held_reasons = d.pop("held_reasons", UNSET)
        held_reasons: PostLeadStoreShareOutboundResponse200HeldReasons | Unset
        if isinstance(_held_reasons, Unset):
            held_reasons = UNSET
        else:
            held_reasons = PostLeadStoreShareOutboundResponse200HeldReasons.from_dict(_held_reasons)

        post_lead_store_share_outbound_response_200 = cls(
            accepted=accepted,
            duplicate=duplicate,
            refused=refused,
            held=held,
            waits=waits,
            held_reasons=held_reasons,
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
