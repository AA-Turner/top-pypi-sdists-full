from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_sending_ip_pool import MailSendingIpPool
from ..models.mail_sending_ip_warmup_stage import MailSendingIpWarmupStage

T = TypeVar("T", bound="MailSendingIp")


@_attrs_define
class MailSendingIp:
    """
    Attributes:
        address (str):
        pool (MailSendingIpPool):
        warmup_stage (MailSendingIpWarmupStage):
        held_reason (str):
        ptr (str):
        ptr_observed (str):
        ptr_matches (bool | None): null = never checked.
        blocklists (list[str]):
        reputation_checked_at (datetime.datetime | None):
        complaint_bps (int):
        messages_reported_7d (int):
        dmarc_failed_7d (int):
        complaints_7d (int):
    """

    address: str
    pool: MailSendingIpPool
    warmup_stage: MailSendingIpWarmupStage
    held_reason: str
    ptr: str
    ptr_observed: str
    ptr_matches: bool | None
    blocklists: list[str]
    reputation_checked_at: datetime.datetime | None
    complaint_bps: int
    messages_reported_7d: int
    dmarc_failed_7d: int
    complaints_7d: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        address = self.address

        pool = self.pool.value

        warmup_stage = self.warmup_stage.value

        held_reason = self.held_reason

        ptr = self.ptr

        ptr_observed = self.ptr_observed

        ptr_matches: bool | None
        ptr_matches = self.ptr_matches

        blocklists = self.blocklists

        reputation_checked_at: None | str
        if isinstance(self.reputation_checked_at, datetime.datetime):
            reputation_checked_at = self.reputation_checked_at.isoformat()
        else:
            reputation_checked_at = self.reputation_checked_at

        complaint_bps = self.complaint_bps

        messages_reported_7d = self.messages_reported_7d

        dmarc_failed_7d = self.dmarc_failed_7d

        complaints_7d = self.complaints_7d

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "address": address,
                "pool": pool,
                "warmup_stage": warmup_stage,
                "held_reason": held_reason,
                "ptr": ptr,
                "ptr_observed": ptr_observed,
                "ptr_matches": ptr_matches,
                "blocklists": blocklists,
                "reputation_checked_at": reputation_checked_at,
                "complaint_bps": complaint_bps,
                "messages_reported_7d": messages_reported_7d,
                "dmarc_failed_7d": dmarc_failed_7d,
                "complaints_7d": complaints_7d,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        address = d.pop("address")

        pool = MailSendingIpPool(d.pop("pool"))

        warmup_stage = MailSendingIpWarmupStage(d.pop("warmup_stage"))

        held_reason = d.pop("held_reason")

        ptr = d.pop("ptr")

        ptr_observed = d.pop("ptr_observed")

        def _parse_ptr_matches(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        ptr_matches = _parse_ptr_matches(d.pop("ptr_matches"))

        blocklists = cast(list[str], d.pop("blocklists"))

        def _parse_reputation_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reputation_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return reputation_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reputation_checked_at = _parse_reputation_checked_at(d.pop("reputation_checked_at"))

        complaint_bps = d.pop("complaint_bps")

        messages_reported_7d = d.pop("messages_reported_7d")

        dmarc_failed_7d = d.pop("dmarc_failed_7d")

        complaints_7d = d.pop("complaints_7d")

        mail_sending_ip = cls(
            address=address,
            pool=pool,
            warmup_stage=warmup_stage,
            held_reason=held_reason,
            ptr=ptr,
            ptr_observed=ptr_observed,
            ptr_matches=ptr_matches,
            blocklists=blocklists,
            reputation_checked_at=reputation_checked_at,
            complaint_bps=complaint_bps,
            messages_reported_7d=messages_reported_7d,
            dmarc_failed_7d=dmarc_failed_7d,
            complaints_7d=complaints_7d,
        )

        mail_sending_ip.additional_properties = d
        return mail_sending_ip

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
