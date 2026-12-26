from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingContactExportFlowsItem")


@_attrs_define
class EmailMarketingContactExportFlowsItem:
    """
    Attributes:
        flow_id (UUID):
        anchor_at (datetime.datetime):
        next_position (int):
        created_at (datetime.datetime):
    """

    flow_id: UUID
    anchor_at: datetime.datetime
    next_position: int
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        flow_id = str(self.flow_id)

        anchor_at = self.anchor_at.isoformat()

        next_position = self.next_position

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "flow_id": flow_id,
                "anchor_at": anchor_at,
                "next_position": next_position,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        flow_id = UUID(d.pop("flow_id"))

        anchor_at = datetime.datetime.fromisoformat(d.pop("anchor_at"))

        next_position = d.pop("next_position")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        email_marketing_contact_export_flows_item = cls(
            flow_id=flow_id,
            anchor_at=anchor_at,
            next_position=next_position,
            created_at=created_at,
        )

        email_marketing_contact_export_flows_item.additional_properties = d
        return email_marketing_contact_export_flows_item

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
