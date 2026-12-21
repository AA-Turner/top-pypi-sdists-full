from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_warmup_spam_by_provider_item_provider import (
    EmailMarketingColdWarmupSpamByProviderItemProvider,
)

T = TypeVar("T", bound="EmailMarketingColdWarmupSpamByProviderItem")


@_attrs_define
class EmailMarketingColdWarmupSpamByProviderItem:
    """
    Attributes:
        provider (EmailMarketingColdWarmupSpamByProviderItemProvider):
        sent (int):
        seen (int):
        rescued (int):
        unread (int):
        spam_pct (float | None):
    """

    provider: EmailMarketingColdWarmupSpamByProviderItemProvider
    sent: int
    seen: int
    rescued: int
    unread: int
    spam_pct: float | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        sent = self.sent

        seen = self.seen

        rescued = self.rescued

        unread = self.unread

        spam_pct: float | None
        spam_pct = self.spam_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "sent": sent,
                "seen": seen,
                "rescued": rescued,
                "unread": unread,
                "spam_pct": spam_pct,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = EmailMarketingColdWarmupSpamByProviderItemProvider(d.pop("provider"))

        sent = d.pop("sent")

        seen = d.pop("seen")

        rescued = d.pop("rescued")

        unread = d.pop("unread")

        def _parse_spam_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        spam_pct = _parse_spam_pct(d.pop("spam_pct"))

        email_marketing_cold_warmup_spam_by_provider_item = cls(
            provider=provider,
            sent=sent,
            seen=seen,
            rescued=rescued,
            unread=unread,
            spam_pct=spam_pct,
        )

        email_marketing_cold_warmup_spam_by_provider_item.additional_properties = d
        return email_marketing_cold_warmup_spam_by_provider_item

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
