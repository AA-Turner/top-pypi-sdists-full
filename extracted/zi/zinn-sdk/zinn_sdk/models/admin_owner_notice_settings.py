from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_owner_notice_settings_channels import AdminOwnerNoticeSettingsChannels
    from ..models.admin_owner_notice_settings_dry_run_item import AdminOwnerNoticeSettingsDryRunItem


T = TypeVar("T", bound="AdminOwnerNoticeSettings")


@_attrs_define
class AdminOwnerNoticeSettings:
    """
    Attributes:
        trial_activated (bool):
        trial_ended_unconverted (bool):
        trial_late_conversion (bool):
        summary_telegram (bool):
        channels (AdminOwnerNoticeSettingsChannels): Channels per live notice kind; `business_live` is the one batched
            Business live message (all five `live_*` switches share it).
        updated_by (str):
        free_plan_signup (bool | Unset):
        free_plan_upgrade (bool | Unset):
        live_orders (bool | Unset): Business live ping: a paid order (s1014 L54).
        live_failed_payments (bool | Unset): Business live ping: a checkout or renewal declined.
        live_refunds (bool | Unset): Business live ping: a refund (orders and plugin store).
        live_marketplace_orders (bool | Unset): Business live ping: a marketplace order placed.
        live_plugin_sales (bool | Unset): Business live ping: a plugin purchase, renewal or trial.
        live_free_downloads (bool | Unset): Business live ping: a free plugin install or a free download on our sites,
            per plugin, marked from an advert or not (s1014 L72).
        ai_move_started (bool | Unset): AI Move started (e-mail + Telegram, once per move; s1014 MIGRATE2).
        ai_move_completed (bool | Unset): AI Move completed (e-mail + Telegram, once per move), and AI Move cancelled
            (e-mail only, once per move).
        ai_move_big_issue (bool | Unset): AI Move needs a person (e-mail + Telegram, once per move).
        chatgpt_ads_conversion (bool | Unset): A sign-up, trial start or payment whose first touch came from the ChatGPT
            ads (utm_source=chatgpt or an oppref click id): e-mail + Telegram, once per conversion, the org name and the
            value only (za-321, ON by default — the owner asked for it).
        card_trial_funnel (bool | Unset): Card-trial funnel failure: a visitor at a card-required trial's card step
            whose card is declined or lost, whose trial is not granted, or whose site does not deploy (e-mail, once per
            failure per funnel; za-151, ON by default — the owner asked for it).
        updated_at (datetime.datetime | None | Unset):
        dry_run (list[AdminOwnerNoticeSettingsDryRunItem] | Unset):
    """

    trial_activated: bool
    trial_ended_unconverted: bool
    trial_late_conversion: bool
    summary_telegram: bool
    channels: AdminOwnerNoticeSettingsChannels
    updated_by: str
    free_plan_signup: bool | Unset = UNSET
    free_plan_upgrade: bool | Unset = UNSET
    live_orders: bool | Unset = UNSET
    live_failed_payments: bool | Unset = UNSET
    live_refunds: bool | Unset = UNSET
    live_marketplace_orders: bool | Unset = UNSET
    live_plugin_sales: bool | Unset = UNSET
    live_free_downloads: bool | Unset = UNSET
    ai_move_started: bool | Unset = UNSET
    ai_move_completed: bool | Unset = UNSET
    ai_move_big_issue: bool | Unset = UNSET
    chatgpt_ads_conversion: bool | Unset = UNSET
    card_trial_funnel: bool | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    dry_run: list[AdminOwnerNoticeSettingsDryRunItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial_activated = self.trial_activated

        trial_ended_unconverted = self.trial_ended_unconverted

        trial_late_conversion = self.trial_late_conversion

        summary_telegram = self.summary_telegram

        channels = self.channels.to_dict()

        updated_by = self.updated_by

        free_plan_signup = self.free_plan_signup

        free_plan_upgrade = self.free_plan_upgrade

        live_orders = self.live_orders

        live_failed_payments = self.live_failed_payments

        live_refunds = self.live_refunds

        live_marketplace_orders = self.live_marketplace_orders

        live_plugin_sales = self.live_plugin_sales

        live_free_downloads = self.live_free_downloads

        ai_move_started = self.ai_move_started

        ai_move_completed = self.ai_move_completed

        ai_move_big_issue = self.ai_move_big_issue

        chatgpt_ads_conversion = self.chatgpt_ads_conversion

        card_trial_funnel = self.card_trial_funnel

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        dry_run: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.dry_run, Unset):
            dry_run = []
            for dry_run_item_data in self.dry_run:
                dry_run_item = dry_run_item_data.to_dict()
                dry_run.append(dry_run_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trial_activated": trial_activated,
                "trial_ended_unconverted": trial_ended_unconverted,
                "trial_late_conversion": trial_late_conversion,
                "summary_telegram": summary_telegram,
                "channels": channels,
                "updated_by": updated_by,
            }
        )
        if free_plan_signup is not UNSET:
            field_dict["free_plan_signup"] = free_plan_signup
        if free_plan_upgrade is not UNSET:
            field_dict["free_plan_upgrade"] = free_plan_upgrade
        if live_orders is not UNSET:
            field_dict["live_orders"] = live_orders
        if live_failed_payments is not UNSET:
            field_dict["live_failed_payments"] = live_failed_payments
        if live_refunds is not UNSET:
            field_dict["live_refunds"] = live_refunds
        if live_marketplace_orders is not UNSET:
            field_dict["live_marketplace_orders"] = live_marketplace_orders
        if live_plugin_sales is not UNSET:
            field_dict["live_plugin_sales"] = live_plugin_sales
        if live_free_downloads is not UNSET:
            field_dict["live_free_downloads"] = live_free_downloads
        if ai_move_started is not UNSET:
            field_dict["ai_move_started"] = ai_move_started
        if ai_move_completed is not UNSET:
            field_dict["ai_move_completed"] = ai_move_completed
        if ai_move_big_issue is not UNSET:
            field_dict["ai_move_big_issue"] = ai_move_big_issue
        if chatgpt_ads_conversion is not UNSET:
            field_dict["chatgpt_ads_conversion"] = chatgpt_ads_conversion
        if card_trial_funnel is not UNSET:
            field_dict["card_trial_funnel"] = card_trial_funnel
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_owner_notice_settings_channels import AdminOwnerNoticeSettingsChannels  # noqa: PLC0415
        from ..models.admin_owner_notice_settings_dry_run_item import AdminOwnerNoticeSettingsDryRunItem  # noqa: PLC0415

        d = dict(src_dict)
        trial_activated = d.pop("trial_activated")

        trial_ended_unconverted = d.pop("trial_ended_unconverted")

        trial_late_conversion = d.pop("trial_late_conversion")

        summary_telegram = d.pop("summary_telegram")

        channels = AdminOwnerNoticeSettingsChannels.from_dict(d.pop("channels"))

        updated_by = d.pop("updated_by")

        free_plan_signup = d.pop("free_plan_signup", UNSET)

        free_plan_upgrade = d.pop("free_plan_upgrade", UNSET)

        live_orders = d.pop("live_orders", UNSET)

        live_failed_payments = d.pop("live_failed_payments", UNSET)

        live_refunds = d.pop("live_refunds", UNSET)

        live_marketplace_orders = d.pop("live_marketplace_orders", UNSET)

        live_plugin_sales = d.pop("live_plugin_sales", UNSET)

        live_free_downloads = d.pop("live_free_downloads", UNSET)

        ai_move_started = d.pop("ai_move_started", UNSET)

        ai_move_completed = d.pop("ai_move_completed", UNSET)

        ai_move_big_issue = d.pop("ai_move_big_issue", UNSET)

        chatgpt_ads_conversion = d.pop("chatgpt_ads_conversion", UNSET)

        card_trial_funnel = d.pop("card_trial_funnel", UNSET)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        _dry_run = d.pop("dry_run", UNSET)
        dry_run: list[AdminOwnerNoticeSettingsDryRunItem] | Unset = UNSET
        if _dry_run is not UNSET:
            dry_run = []
            for dry_run_item_data in _dry_run:
                dry_run_item = AdminOwnerNoticeSettingsDryRunItem.from_dict(dry_run_item_data)

                dry_run.append(dry_run_item)

        admin_owner_notice_settings = cls(
            trial_activated=trial_activated,
            trial_ended_unconverted=trial_ended_unconverted,
            trial_late_conversion=trial_late_conversion,
            summary_telegram=summary_telegram,
            channels=channels,
            updated_by=updated_by,
            free_plan_signup=free_plan_signup,
            free_plan_upgrade=free_plan_upgrade,
            live_orders=live_orders,
            live_failed_payments=live_failed_payments,
            live_refunds=live_refunds,
            live_marketplace_orders=live_marketplace_orders,
            live_plugin_sales=live_plugin_sales,
            live_free_downloads=live_free_downloads,
            ai_move_started=ai_move_started,
            ai_move_completed=ai_move_completed,
            ai_move_big_issue=ai_move_big_issue,
            chatgpt_ads_conversion=chatgpt_ads_conversion,
            card_trial_funnel=card_trial_funnel,
            updated_at=updated_at,
            dry_run=dry_run,
        )

        admin_owner_notice_settings.additional_properties = d
        return admin_owner_notice_settings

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
