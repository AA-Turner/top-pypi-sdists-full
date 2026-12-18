from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.email_marketing_dedicated_ip_list_items_item_state import EmailMarketingDedicatedIpListItemsItemState
from ..models.email_marketing_dedicated_ip_list_items_item_waiting_for import (
    EmailMarketingDedicatedIpListItemsItemWaitingFor,
)

T = TypeVar("T", bound="EmailMarketingDedicatedIpListItemsItem")


@_attrs_define
class EmailMarketingDedicatedIpListItemsItem:
    """
    Attributes:
        id (UUID):
        state (EmailMarketingDedicatedIpListItemsItemState):
        waiting_for (EmailMarketingDedicatedIpListItemsItemWaitingFor):
        ip_address (None | str): Shown once the IP is in your pool.
        warmup_day (int | None): Day of the ramp while `warming`.
        warmup_days_total (int):
        release_at (datetime.datetime | None): While `held`, when the IP goes back to our pool.
    """

    id: UUID
    state: EmailMarketingDedicatedIpListItemsItemState
    waiting_for: EmailMarketingDedicatedIpListItemsItemWaitingFor
    ip_address: None | str
    warmup_day: int | None
    warmup_days_total: int
    release_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        state = self.state.value

        waiting_for = self.waiting_for.value

        ip_address: None | str
        ip_address = self.ip_address

        warmup_day: int | None
        warmup_day = self.warmup_day

        warmup_days_total = self.warmup_days_total

        release_at: None | str
        if isinstance(self.release_at, datetime.datetime):
            release_at = self.release_at.isoformat()
        else:
            release_at = self.release_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "state": state,
                "waiting_for": waiting_for,
                "ip_address": ip_address,
                "warmup_day": warmup_day,
                "warmup_days_total": warmup_days_total,
                "release_at": release_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = EmailMarketingDedicatedIpListItemsItemState(d.pop("state"))

        waiting_for = EmailMarketingDedicatedIpListItemsItemWaitingFor(d.pop("waiting_for"))

        def _parse_ip_address(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        ip_address = _parse_ip_address(d.pop("ip_address"))

        def _parse_warmup_day(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        warmup_day = _parse_warmup_day(d.pop("warmup_day"))

        warmup_days_total = d.pop("warmup_days_total")

        def _parse_release_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                release_at_type_0 = datetime.datetime.fromisoformat(data)

                return release_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        release_at = _parse_release_at(d.pop("release_at"))

        email_marketing_dedicated_ip_list_items_item = cls(
            id=id,
            state=state,
            waiting_for=waiting_for,
            ip_address=ip_address,
            warmup_day=warmup_day,
            warmup_days_total=warmup_days_total,
            release_at=release_at,
        )

        return email_marketing_dedicated_ip_list_items_item
