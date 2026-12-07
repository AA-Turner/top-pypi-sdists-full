from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_lead_store_share_outbound_status_response_200_rows_item_state import (
    GetLeadStoreShareOutboundStatusResponse200RowsItemState,
)

T = TypeVar("T", bound="GetLeadStoreShareOutboundStatusResponse200RowsItem")


@_attrs_define
class GetLeadStoreShareOutboundStatusResponse200RowsItem:
    """
    Attributes:
        request_id (str):
        state (GetLeadStoreShareOutboundStatusResponse200RowsItemState):
        reason (str):
        not_before (datetime.datetime | None):
        message_id (str):
        at (datetime.datetime):
    """

    request_id: str
    state: GetLeadStoreShareOutboundStatusResponse200RowsItemState
    reason: str
    not_before: datetime.datetime | None
    message_id: str
    at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        request_id = self.request_id

        state = self.state.value

        reason = self.reason

        not_before: None | str
        if isinstance(self.not_before, datetime.datetime):
            not_before = self.not_before.isoformat()
        else:
            not_before = self.not_before

        message_id = self.message_id

        at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "request_id": request_id,
                "state": state,
                "reason": reason,
                "not_before": not_before,
                "message_id": message_id,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        request_id = d.pop("request_id")

        state = GetLeadStoreShareOutboundStatusResponse200RowsItemState(d.pop("state"))

        reason = d.pop("reason")

        def _parse_not_before(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                not_before_type_0 = datetime.datetime.fromisoformat(data)

                return not_before_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        not_before = _parse_not_before(d.pop("not_before"))

        message_id = d.pop("message_id")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        get_lead_store_share_outbound_status_response_200_rows_item = cls(
            request_id=request_id,
            state=state,
            reason=reason,
            not_before=not_before,
            message_id=message_id,
            at=at,
        )

        get_lead_store_share_outbound_status_response_200_rows_item.additional_properties = d
        return get_lead_store_share_outbound_status_response_200_rows_item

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
