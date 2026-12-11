from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_hub_seo_autopilot_order_status import ZinnHubSeoAutopilotOrderStatus

T = TypeVar("T", bound="ZinnHubSeoAutopilotOrder")


@_attrs_define
class ZinnHubSeoAutopilotOrder:
    """
    Attributes:
        ref (str):
        code (str):
        status (ZinnHubSeoAutopilotOrderStatus):
        created_at (datetime.datetime):
        updated_at (datetime.datetime): When the order last changed (the purchase or its renewal).
    """

    ref: str
    code: str
    status: ZinnHubSeoAutopilotOrderStatus
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        code = self.code

        status = self.status.value

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
                "code": code,
                "status": status,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref = d.pop("ref")

        code = d.pop("code")

        status = ZinnHubSeoAutopilotOrderStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        zinn_hub_seo_autopilot_order = cls(
            ref=ref,
            code=code,
            status=status,
            created_at=created_at,
            updated_at=updated_at,
        )

        zinn_hub_seo_autopilot_order.additional_properties = d
        return zinn_hub_seo_autopilot_order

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
