from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.email_marketing_sender_request_status import EmailMarketingSenderRequestStatus

T = TypeVar("T", bound="EmailMarketingSenderRequest")


@_attrs_define
class EmailMarketingSenderRequest:
    """A request to register this organisation's own SMS sender name in a country that needs one (`docs/1052` §3.5d).
    `pending` until our team has the carrier's answer, which can take a few days; `approved` opens the country for this
    organisation alone.

        Attributes:
            id (UUID):
            country (str):
            sender_id (str):
            status (EmailMarketingSenderRequestStatus):
            reason (str): The carrier's reason when rejected.
            created_at (datetime.datetime):
            decided_at (datetime.datetime | None):
    """

    id: UUID
    country: str
    sender_id: str
    status: EmailMarketingSenderRequestStatus
    reason: str
    created_at: datetime.datetime
    decided_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        country = self.country

        sender_id = self.sender_id

        status = self.status.value

        reason = self.reason

        created_at = self.created_at.isoformat()

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "country": country,
                "sender_id": sender_id,
                "status": status,
                "reason": reason,
                "created_at": created_at,
                "decided_at": decided_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        country = d.pop("country")

        sender_id = d.pop("sender_id")

        status = EmailMarketingSenderRequestStatus(d.pop("status"))

        reason = d.pop("reason")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        email_marketing_sender_request = cls(
            id=id,
            country=country,
            sender_id=sender_id,
            status=status,
            reason=reason,
            created_at=created_at,
            decided_at=decided_at,
        )

        return email_marketing_sender_request
