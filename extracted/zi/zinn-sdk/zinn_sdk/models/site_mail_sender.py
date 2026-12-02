from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_mail_sender_last_held_mode import SiteMailSenderLastHeldMode
from ..models.site_mail_sender_last_held_reason import SiteMailSenderLastHeldReason
from ..models.site_mail_sender_mode import SiteMailSenderMode
from ..models.site_mail_sender_status import SiteMailSenderStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteMailSender")


@_attrs_define
class SiteMailSender:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        site_id (UUID):
        site_domain (str):
        address (str): The relay login and envelope sender.
        mode (SiteMailSenderMode): `byo`: the site sends through the customer's own SMTP server (Q128).
        status (SiteMailSenderStatus):
        delivered_total (int):
        refused_total (int):
        blocked_at (datetime.datetime | None | Unset):
        blocked_reason (str | Unset):
        proven_at (datetime.datetime | None | Unset):
        attempted_at (datetime.datetime | None | Unset):
        last_error (str | Unset):
        held_total (int | Unset): Messages the relay held (or, while the switch is on measure, would have held) — once
            per message, however often the box retries it (#8822).
        last_held_at (datetime.datetime | None | Unset):
        last_held_reason (SiteMailSenderLastHeldReason | Unset):
        last_held_score (float | None | Unset): rspamd's score; null for a cap hold.
        last_held_mode (SiteMailSenderLastHeldMode | Unset):
        released_until (datetime.datetime | None | Unset): Staff released this site's held mail; the relay skips the
            check until then.
    """

    id: UUID
    org_id: UUID
    site_id: UUID
    site_domain: str
    address: str
    mode: SiteMailSenderMode
    status: SiteMailSenderStatus
    delivered_total: int
    refused_total: int
    blocked_at: datetime.datetime | None | Unset = UNSET
    blocked_reason: str | Unset = UNSET
    proven_at: datetime.datetime | None | Unset = UNSET
    attempted_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    held_total: int | Unset = UNSET
    last_held_at: datetime.datetime | None | Unset = UNSET
    last_held_reason: SiteMailSenderLastHeldReason | Unset = UNSET
    last_held_score: float | None | Unset = UNSET
    last_held_mode: SiteMailSenderLastHeldMode | Unset = UNSET
    released_until: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        site_id = str(self.site_id)

        site_domain = self.site_domain

        address = self.address

        mode = self.mode.value

        status = self.status.value

        delivered_total = self.delivered_total

        refused_total = self.refused_total

        blocked_at: None | str | Unset
        if isinstance(self.blocked_at, Unset):
            blocked_at = UNSET
        elif isinstance(self.blocked_at, datetime.datetime):
            blocked_at = self.blocked_at.isoformat()
        else:
            blocked_at = self.blocked_at

        blocked_reason = self.blocked_reason

        proven_at: None | str | Unset
        if isinstance(self.proven_at, Unset):
            proven_at = UNSET
        elif isinstance(self.proven_at, datetime.datetime):
            proven_at = self.proven_at.isoformat()
        else:
            proven_at = self.proven_at

        attempted_at: None | str | Unset
        if isinstance(self.attempted_at, Unset):
            attempted_at = UNSET
        elif isinstance(self.attempted_at, datetime.datetime):
            attempted_at = self.attempted_at.isoformat()
        else:
            attempted_at = self.attempted_at

        last_error = self.last_error

        held_total = self.held_total

        last_held_at: None | str | Unset
        if isinstance(self.last_held_at, Unset):
            last_held_at = UNSET
        elif isinstance(self.last_held_at, datetime.datetime):
            last_held_at = self.last_held_at.isoformat()
        else:
            last_held_at = self.last_held_at

        last_held_reason: str | Unset = UNSET
        if not isinstance(self.last_held_reason, Unset):
            last_held_reason = self.last_held_reason.value

        last_held_score: float | None | Unset
        if isinstance(self.last_held_score, Unset):
            last_held_score = UNSET
        else:
            last_held_score = self.last_held_score

        last_held_mode: str | Unset = UNSET
        if not isinstance(self.last_held_mode, Unset):
            last_held_mode = self.last_held_mode.value

        released_until: None | str | Unset
        if isinstance(self.released_until, Unset):
            released_until = UNSET
        elif isinstance(self.released_until, datetime.datetime):
            released_until = self.released_until.isoformat()
        else:
            released_until = self.released_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "site_id": site_id,
                "site_domain": site_domain,
                "address": address,
                "mode": mode,
                "status": status,
                "delivered_total": delivered_total,
                "refused_total": refused_total,
            }
        )
        if blocked_at is not UNSET:
            field_dict["blocked_at"] = blocked_at
        if blocked_reason is not UNSET:
            field_dict["blocked_reason"] = blocked_reason
        if proven_at is not UNSET:
            field_dict["proven_at"] = proven_at
        if attempted_at is not UNSET:
            field_dict["attempted_at"] = attempted_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if held_total is not UNSET:
            field_dict["held_total"] = held_total
        if last_held_at is not UNSET:
            field_dict["last_held_at"] = last_held_at
        if last_held_reason is not UNSET:
            field_dict["last_held_reason"] = last_held_reason
        if last_held_score is not UNSET:
            field_dict["last_held_score"] = last_held_score
        if last_held_mode is not UNSET:
            field_dict["last_held_mode"] = last_held_mode
        if released_until is not UNSET:
            field_dict["released_until"] = released_until

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        site_id = UUID(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        address = d.pop("address")

        mode = SiteMailSenderMode(d.pop("mode"))

        status = SiteMailSenderStatus(d.pop("status"))

        delivered_total = d.pop("delivered_total")

        refused_total = d.pop("refused_total")

        def _parse_blocked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blocked_at_type_0 = datetime.datetime.fromisoformat(data)

                return blocked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        blocked_at = _parse_blocked_at(d.pop("blocked_at", UNSET))

        blocked_reason = d.pop("blocked_reason", UNSET)

        def _parse_proven_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proven_at_type_0 = datetime.datetime.fromisoformat(data)

                return proven_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        proven_at = _parse_proven_at(d.pop("proven_at", UNSET))

        def _parse_attempted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        attempted_at = _parse_attempted_at(d.pop("attempted_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        held_total = d.pop("held_total", UNSET)

        def _parse_last_held_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_held_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_held_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_held_at = _parse_last_held_at(d.pop("last_held_at", UNSET))

        _last_held_reason = d.pop("last_held_reason", UNSET)
        last_held_reason: SiteMailSenderLastHeldReason | Unset
        if isinstance(_last_held_reason, Unset):
            last_held_reason = UNSET
        else:
            last_held_reason = SiteMailSenderLastHeldReason(_last_held_reason)

        def _parse_last_held_score(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        last_held_score = _parse_last_held_score(d.pop("last_held_score", UNSET))

        _last_held_mode = d.pop("last_held_mode", UNSET)
        last_held_mode: SiteMailSenderLastHeldMode | Unset
        if isinstance(_last_held_mode, Unset):
            last_held_mode = UNSET
        else:
            last_held_mode = SiteMailSenderLastHeldMode(_last_held_mode)

        def _parse_released_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_until_type_0 = datetime.datetime.fromisoformat(data)

                return released_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        released_until = _parse_released_until(d.pop("released_until", UNSET))

        site_mail_sender = cls(
            id=id,
            org_id=org_id,
            site_id=site_id,
            site_domain=site_domain,
            address=address,
            mode=mode,
            status=status,
            delivered_total=delivered_total,
            refused_total=refused_total,
            blocked_at=blocked_at,
            blocked_reason=blocked_reason,
            proven_at=proven_at,
            attempted_at=attempted_at,
            last_error=last_error,
            held_total=held_total,
            last_held_at=last_held_at,
            last_held_reason=last_held_reason,
            last_held_score=last_held_score,
            last_held_mode=last_held_mode,
            released_until=released_until,
        )

        site_mail_sender.additional_properties = d
        return site_mail_sender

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
