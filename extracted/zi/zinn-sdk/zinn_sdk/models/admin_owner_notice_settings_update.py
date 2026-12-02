from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_owner_notice_settings_update_channels import AdminOwnerNoticeSettingsUpdateChannels


T = TypeVar("T", bound="AdminOwnerNoticeSettingsUpdate")


@_attrs_define
class AdminOwnerNoticeSettingsUpdate:
    """
    Attributes:
        trial_activated (bool | Unset):
        trial_ended_unconverted (bool | Unset):
        trial_late_conversion (bool | Unset):
        summary_telegram (bool | Unset):
        free_plan_signup (bool | Unset):
        free_plan_upgrade (bool | Unset):
        live_orders (bool | Unset):
        live_failed_payments (bool | Unset):
        live_refunds (bool | Unset):
        live_marketplace_orders (bool | Unset):
        live_plugin_sales (bool | Unset):
        live_free_downloads (bool | Unset):
        ai_move_started (bool | Unset):
        ai_move_completed (bool | Unset):
        ai_move_big_issue (bool | Unset):
        card_trial_funnel (bool | Unset):
        chatgpt_ads_conversion (bool | Unset):
        channels (AdminOwnerNoticeSettingsUpdateChannels | Unset):
    """

    trial_activated: bool | Unset = UNSET
    trial_ended_unconverted: bool | Unset = UNSET
    trial_late_conversion: bool | Unset = UNSET
    summary_telegram: bool | Unset = UNSET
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
    card_trial_funnel: bool | Unset = UNSET
    chatgpt_ads_conversion: bool | Unset = UNSET
    channels: AdminOwnerNoticeSettingsUpdateChannels | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial_activated = self.trial_activated

        trial_ended_unconverted = self.trial_ended_unconverted

        trial_late_conversion = self.trial_late_conversion

        summary_telegram = self.summary_telegram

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

        card_trial_funnel = self.card_trial_funnel

        chatgpt_ads_conversion = self.chatgpt_ads_conversion

        channels: dict[str, Any] | Unset = UNSET
        if not isinstance(self.channels, Unset):
            channels = self.channels.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if trial_activated is not UNSET:
            field_dict["trial_activated"] = trial_activated
        if trial_ended_unconverted is not UNSET:
            field_dict["trial_ended_unconverted"] = trial_ended_unconverted
        if trial_late_conversion is not UNSET:
            field_dict["trial_late_conversion"] = trial_late_conversion
        if summary_telegram is not UNSET:
            field_dict["summary_telegram"] = summary_telegram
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
        if card_trial_funnel is not UNSET:
            field_dict["card_trial_funnel"] = card_trial_funnel
        if chatgpt_ads_conversion is not UNSET:
            field_dict["chatgpt_ads_conversion"] = chatgpt_ads_conversion
        if channels is not UNSET:
            field_dict["channels"] = channels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_owner_notice_settings_update_channels import AdminOwnerNoticeSettingsUpdateChannels  # noqa: PLC0415

        d = dict(src_dict)
        trial_activated = d.pop("trial_activated", UNSET)

        trial_ended_unconverted = d.pop("trial_ended_unconverted", UNSET)

        trial_late_conversion = d.pop("trial_late_conversion", UNSET)

        summary_telegram = d.pop("summary_telegram", UNSET)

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

        card_trial_funnel = d.pop("card_trial_funnel", UNSET)

        chatgpt_ads_conversion = d.pop("chatgpt_ads_conversion", UNSET)

        _channels = d.pop("channels", UNSET)
        channels: AdminOwnerNoticeSettingsUpdateChannels | Unset
        if isinstance(_channels, Unset):
            channels = UNSET
        else:
            channels = AdminOwnerNoticeSettingsUpdateChannels.from_dict(_channels)

        admin_owner_notice_settings_update = cls(
            trial_activated=trial_activated,
            trial_ended_unconverted=trial_ended_unconverted,
            trial_late_conversion=trial_late_conversion,
            summary_telegram=summary_telegram,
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
            card_trial_funnel=card_trial_funnel,
            chatgpt_ads_conversion=chatgpt_ads_conversion,
            channels=channels,
        )

        admin_owner_notice_settings_update.additional_properties = d
        return admin_owner_notice_settings_update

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
