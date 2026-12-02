from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_mailbox_warmup_paused_code import EmailMarketingColdMailboxWarmupPausedCode

T = TypeVar("T", bound="EmailMarketingColdMailboxWarmup")


@_attrs_define
class EmailMarketingColdMailboxWarmup:
    """Warm-up at a glance; the full panel is `GET …/warmup`.

    Attributes:
        enabled (bool):
        paused_code (EmailMarketingColdMailboxWarmupPausedCode): Why it auto-paused (too many failed sends, or too many
            landed in spam).
        started_at (datetime.datetime | None):
    """

    enabled: bool
    paused_code: EmailMarketingColdMailboxWarmupPausedCode
    started_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        paused_code = self.paused_code.value

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "paused_code": paused_code,
                "started_at": started_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        paused_code = EmailMarketingColdMailboxWarmupPausedCode(d.pop("paused_code"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        email_marketing_cold_mailbox_warmup = cls(
            enabled=enabled,
            paused_code=paused_code,
            started_at=started_at,
        )

        email_marketing_cold_mailbox_warmup.additional_properties = d
        return email_marketing_cold_mailbox_warmup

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
