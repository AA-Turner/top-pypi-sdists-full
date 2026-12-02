from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SendCampaignBody")


@_attrs_define
class SendCampaignBody:
    """
    Attributes:
        confirm (str | Unset):
        org_id (UUID | Unset):
        scheduled_for (datetime.datetime | None | Unset): docs/1000 §3 — send later: a time zone-aware moment more than
            2 minutes and at most 90 days ahead. The campaign reads `scheduled` until then (Temporal holds the delay);
            cancelling it before then stops it without sending.
    """

    confirm: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    scheduled_for: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        confirm = self.confirm

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        scheduled_for: None | str | Unset
        if isinstance(self.scheduled_for, Unset):
            scheduled_for = UNSET
        elif isinstance(self.scheduled_for, datetime.datetime):
            scheduled_for = self.scheduled_for.isoformat()
        else:
            scheduled_for = self.scheduled_for

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if confirm is not UNSET:
            field_dict["confirm"] = confirm
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if scheduled_for is not UNSET:
            field_dict["scheduled_for"] = scheduled_for

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirm = d.pop("confirm", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        def _parse_scheduled_for(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scheduled_for_type_0 = datetime.datetime.fromisoformat(data)

                return scheduled_for_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        scheduled_for = _parse_scheduled_for(d.pop("scheduled_for", UNSET))

        send_campaign_body = cls(
            confirm=confirm,
            org_id=org_id,
            scheduled_for=scheduled_for,
        )

        return send_campaign_body
