from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_warmup_paused_code import EmailMarketingColdWarmupPausedCode
from ..models.email_marketing_cold_warmup_state import EmailMarketingColdWarmupState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_warmup_series_item import EmailMarketingColdWarmupSeriesItem
    from ..models.email_marketing_cold_warmup_spam_by_provider_item import EmailMarketingColdWarmupSpamByProviderItem
    from ..models.email_marketing_cold_warmup_window import EmailMarketingColdWarmupWindow


T = TypeVar("T", bound="EmailMarketingColdWarmup")


@_attrs_define
class EmailMarketingColdWarmup:
    """
    Attributes:
        mailbox_id (UUID):
        state (EmailMarketingColdWarmupState):
        available (bool): False when warm-up is not offered for this mailbox: a customer's Google account (Gmail or
            Google Workspace, by Sign in with Google or app password). Turning it on is refused with
            refusal.campaigns.coldWarmupNotForGoogle (409).
        paused_code (EmailMarketingColdWarmupPausedCode):
        started_at (datetime.datetime | None):
        ramp_day (int | None): Days since the ramp started (0 = first day).
        today_target (int): Warm-up sends allowed today (0 while off).
        ceiling (int): The most warm-up sends a day the ramp reaches.
        partners (int): The org's other warming mailboxes this one mails.
        window (EmailMarketingColdWarmupWindow): The auto-pause window's counts.
        series (list[EmailMarketingColdWarmupSeriesItem]): One point per day, oldest first.
        spam_by_provider (list[EmailMarketingColdWarmupSpamByProviderItem]): Warm-up placement over the window per
            receiving provider (gmail, microsoft, other IMAP): seen = mail the partner read back, rescued = the part it
            moved out of spam. spam_pct is null when nothing was read back (never a blind 0%). Only providers with sends
            appear.
        network (bool | Unset): The mailbox is opted in to the shared warm-up network (PATCH network).
        network_qualified (bool | Unset): Opted in AND qualified right now (verified, unpaused, in good standing, three
            days into its warm-up, clean spam record). False while it waits or after any stop.
        network_partners (int | Unset): How many other customers' mailboxes it warms up with (a count, never addresses).
    """

    mailbox_id: UUID
    state: EmailMarketingColdWarmupState
    available: bool
    paused_code: EmailMarketingColdWarmupPausedCode
    started_at: datetime.datetime | None
    ramp_day: int | None
    today_target: int
    ceiling: int
    partners: int
    window: EmailMarketingColdWarmupWindow
    series: list[EmailMarketingColdWarmupSeriesItem]
    spam_by_provider: list[EmailMarketingColdWarmupSpamByProviderItem]
    network: bool | Unset = UNSET
    network_qualified: bool | Unset = UNSET
    network_partners: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mailbox_id = str(self.mailbox_id)

        state = self.state.value

        available = self.available

        paused_code = self.paused_code.value

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        ramp_day: int | None
        ramp_day = self.ramp_day

        today_target = self.today_target

        ceiling = self.ceiling

        partners = self.partners

        window = self.window.to_dict()

        series = []
        for series_item_data in self.series:
            series_item = series_item_data.to_dict()
            series.append(series_item)

        spam_by_provider = []
        for spam_by_provider_item_data in self.spam_by_provider:
            spam_by_provider_item = spam_by_provider_item_data.to_dict()
            spam_by_provider.append(spam_by_provider_item)

        network = self.network

        network_qualified = self.network_qualified

        network_partners = self.network_partners

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mailbox_id": mailbox_id,
                "state": state,
                "available": available,
                "paused_code": paused_code,
                "started_at": started_at,
                "ramp_day": ramp_day,
                "today_target": today_target,
                "ceiling": ceiling,
                "partners": partners,
                "window": window,
                "series": series,
                "spam_by_provider": spam_by_provider,
            }
        )
        if network is not UNSET:
            field_dict["network"] = network
        if network_qualified is not UNSET:
            field_dict["network_qualified"] = network_qualified
        if network_partners is not UNSET:
            field_dict["network_partners"] = network_partners

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_warmup_series_item import EmailMarketingColdWarmupSeriesItem  # noqa: PLC0415
        from ..models.email_marketing_cold_warmup_spam_by_provider_item import (
            EmailMarketingColdWarmupSpamByProviderItem,  # noqa: PLC0415
        )
        from ..models.email_marketing_cold_warmup_window import EmailMarketingColdWarmupWindow  # noqa: PLC0415

        d = dict(src_dict)
        mailbox_id = UUID(d.pop("mailbox_id"))

        state = EmailMarketingColdWarmupState(d.pop("state"))

        available = d.pop("available")

        paused_code = EmailMarketingColdWarmupPausedCode(d.pop("paused_code"))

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

        def _parse_ramp_day(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ramp_day = _parse_ramp_day(d.pop("ramp_day"))

        today_target = d.pop("today_target")

        ceiling = d.pop("ceiling")

        partners = d.pop("partners")

        window = EmailMarketingColdWarmupWindow.from_dict(d.pop("window"))

        series = []
        _series = d.pop("series")
        for series_item_data in _series:
            series_item = EmailMarketingColdWarmupSeriesItem.from_dict(series_item_data)

            series.append(series_item)

        spam_by_provider = []
        _spam_by_provider = d.pop("spam_by_provider")
        for spam_by_provider_item_data in _spam_by_provider:
            spam_by_provider_item = EmailMarketingColdWarmupSpamByProviderItem.from_dict(spam_by_provider_item_data)

            spam_by_provider.append(spam_by_provider_item)

        network = d.pop("network", UNSET)

        network_qualified = d.pop("network_qualified", UNSET)

        network_partners = d.pop("network_partners", UNSET)

        email_marketing_cold_warmup = cls(
            mailbox_id=mailbox_id,
            state=state,
            available=available,
            paused_code=paused_code,
            started_at=started_at,
            ramp_day=ramp_day,
            today_target=today_target,
            ceiling=ceiling,
            partners=partners,
            window=window,
            series=series,
            spam_by_provider=spam_by_provider,
            network=network,
            network_qualified=network_qualified,
            network_partners=network_partners,
        )

        email_marketing_cold_warmup.additional_properties = d
        return email_marketing_cold_warmup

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
