from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ZinnCampaignsChannelSettings")


@_attrs_define
class ZinnCampaignsChannelSettings:
    """
    Attributes:
        line_enabled (bool):
        sms_enabled (bool):
        whatsapp_enabled (bool):
        pilot_org_ids (list[UUID]):
        telnyx_messaging_profile_id (str):
        whatsapp_phone_number_id (str):
        channel_margin_bps (int): The margin row staff configured (basis points over vendor cost).
        effective_channel_margin_bps (int): The margin a message is CHARGED at: channel_margin_bps raised to the 3x-net
            credit floor (CREDIT3X).
        channel_margin_floor_bps (int): The credit floor margin (basis points) no channel price goes under.
        sms_spike_multiplier (int):
        sms_spike_floor_hourly (int):
        sms_baseline_days (int):
        telnyx_low_balance_usd_micros (int):
        tendlc_live (bool):
        tendlc_fee_probe_brand_id (str):
        review_monthly_emails (int):
        review_approved_org_ids (list[UUID]):
        bounce_pause_bps (int):
        complaint_pause_bps (int):
        bounce_pause_enabled (bool):
        complaint_pause_enabled (bool):
        bounce_warn_bps (int):
        complaint_warn_bps (int):
        pause_min_sample (int):
        managed_daily_quota_telnyx (int): Managed delivery: e-mails our Telnyx ACCOUNT may send per UTC day across every
            organisation (1,000 on a new account; a granted rise is an edit).
        managed_daily_quota_ses (int): Managed delivery: e-mails our Amazon SES ACCOUNT may send per UTC day across
            every organisation.
        managed_delivery_enabled (bool): Zinn® managed delivery (F47) open to every organisation Campaigns is open to;
            off = pilot organisations only.
    """

    line_enabled: bool
    sms_enabled: bool
    whatsapp_enabled: bool
    pilot_org_ids: list[UUID]
    telnyx_messaging_profile_id: str
    whatsapp_phone_number_id: str
    channel_margin_bps: int
    effective_channel_margin_bps: int
    channel_margin_floor_bps: int
    sms_spike_multiplier: int
    sms_spike_floor_hourly: int
    sms_baseline_days: int
    telnyx_low_balance_usd_micros: int
    tendlc_live: bool
    tendlc_fee_probe_brand_id: str
    review_monthly_emails: int
    review_approved_org_ids: list[UUID]
    bounce_pause_bps: int
    complaint_pause_bps: int
    bounce_pause_enabled: bool
    complaint_pause_enabled: bool
    bounce_warn_bps: int
    complaint_warn_bps: int
    pause_min_sample: int
    managed_daily_quota_telnyx: int
    managed_daily_quota_ses: int
    managed_delivery_enabled: bool

    def to_dict(self) -> dict[str, Any]:
        line_enabled = self.line_enabled

        sms_enabled = self.sms_enabled

        whatsapp_enabled = self.whatsapp_enabled

        pilot_org_ids = []
        for pilot_org_ids_item_data in self.pilot_org_ids:
            pilot_org_ids_item = str(pilot_org_ids_item_data)
            pilot_org_ids.append(pilot_org_ids_item)

        telnyx_messaging_profile_id = self.telnyx_messaging_profile_id

        whatsapp_phone_number_id = self.whatsapp_phone_number_id

        channel_margin_bps = self.channel_margin_bps

        effective_channel_margin_bps = self.effective_channel_margin_bps

        channel_margin_floor_bps = self.channel_margin_floor_bps

        sms_spike_multiplier = self.sms_spike_multiplier

        sms_spike_floor_hourly = self.sms_spike_floor_hourly

        sms_baseline_days = self.sms_baseline_days

        telnyx_low_balance_usd_micros = self.telnyx_low_balance_usd_micros

        tendlc_live = self.tendlc_live

        tendlc_fee_probe_brand_id = self.tendlc_fee_probe_brand_id

        review_monthly_emails = self.review_monthly_emails

        review_approved_org_ids = []
        for review_approved_org_ids_item_data in self.review_approved_org_ids:
            review_approved_org_ids_item = str(review_approved_org_ids_item_data)
            review_approved_org_ids.append(review_approved_org_ids_item)

        bounce_pause_bps = self.bounce_pause_bps

        complaint_pause_bps = self.complaint_pause_bps

        bounce_pause_enabled = self.bounce_pause_enabled

        complaint_pause_enabled = self.complaint_pause_enabled

        bounce_warn_bps = self.bounce_warn_bps

        complaint_warn_bps = self.complaint_warn_bps

        pause_min_sample = self.pause_min_sample

        managed_daily_quota_telnyx = self.managed_daily_quota_telnyx

        managed_daily_quota_ses = self.managed_daily_quota_ses

        managed_delivery_enabled = self.managed_delivery_enabled

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "line_enabled": line_enabled,
                "sms_enabled": sms_enabled,
                "whatsapp_enabled": whatsapp_enabled,
                "pilot_org_ids": pilot_org_ids,
                "telnyx_messaging_profile_id": telnyx_messaging_profile_id,
                "whatsapp_phone_number_id": whatsapp_phone_number_id,
                "channel_margin_bps": channel_margin_bps,
                "effective_channel_margin_bps": effective_channel_margin_bps,
                "channel_margin_floor_bps": channel_margin_floor_bps,
                "sms_spike_multiplier": sms_spike_multiplier,
                "sms_spike_floor_hourly": sms_spike_floor_hourly,
                "sms_baseline_days": sms_baseline_days,
                "telnyx_low_balance_usd_micros": telnyx_low_balance_usd_micros,
                "tendlc_live": tendlc_live,
                "tendlc_fee_probe_brand_id": tendlc_fee_probe_brand_id,
                "review_monthly_emails": review_monthly_emails,
                "review_approved_org_ids": review_approved_org_ids,
                "bounce_pause_bps": bounce_pause_bps,
                "complaint_pause_bps": complaint_pause_bps,
                "bounce_pause_enabled": bounce_pause_enabled,
                "complaint_pause_enabled": complaint_pause_enabled,
                "bounce_warn_bps": bounce_warn_bps,
                "complaint_warn_bps": complaint_warn_bps,
                "pause_min_sample": pause_min_sample,
                "managed_daily_quota_telnyx": managed_daily_quota_telnyx,
                "managed_daily_quota_ses": managed_daily_quota_ses,
                "managed_delivery_enabled": managed_delivery_enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        line_enabled = d.pop("line_enabled")

        sms_enabled = d.pop("sms_enabled")

        whatsapp_enabled = d.pop("whatsapp_enabled")

        pilot_org_ids = []
        _pilot_org_ids = d.pop("pilot_org_ids")
        for pilot_org_ids_item_data in _pilot_org_ids:
            pilot_org_ids_item = UUID(pilot_org_ids_item_data)

            pilot_org_ids.append(pilot_org_ids_item)

        telnyx_messaging_profile_id = d.pop("telnyx_messaging_profile_id")

        whatsapp_phone_number_id = d.pop("whatsapp_phone_number_id")

        channel_margin_bps = d.pop("channel_margin_bps")

        effective_channel_margin_bps = d.pop("effective_channel_margin_bps")

        channel_margin_floor_bps = d.pop("channel_margin_floor_bps")

        sms_spike_multiplier = d.pop("sms_spike_multiplier")

        sms_spike_floor_hourly = d.pop("sms_spike_floor_hourly")

        sms_baseline_days = d.pop("sms_baseline_days")

        telnyx_low_balance_usd_micros = d.pop("telnyx_low_balance_usd_micros")

        tendlc_live = d.pop("tendlc_live")

        tendlc_fee_probe_brand_id = d.pop("tendlc_fee_probe_brand_id")

        review_monthly_emails = d.pop("review_monthly_emails")

        review_approved_org_ids = []
        _review_approved_org_ids = d.pop("review_approved_org_ids")
        for review_approved_org_ids_item_data in _review_approved_org_ids:
            review_approved_org_ids_item = UUID(review_approved_org_ids_item_data)

            review_approved_org_ids.append(review_approved_org_ids_item)

        bounce_pause_bps = d.pop("bounce_pause_bps")

        complaint_pause_bps = d.pop("complaint_pause_bps")

        bounce_pause_enabled = d.pop("bounce_pause_enabled")

        complaint_pause_enabled = d.pop("complaint_pause_enabled")

        bounce_warn_bps = d.pop("bounce_warn_bps")

        complaint_warn_bps = d.pop("complaint_warn_bps")

        pause_min_sample = d.pop("pause_min_sample")

        managed_daily_quota_telnyx = d.pop("managed_daily_quota_telnyx")

        managed_daily_quota_ses = d.pop("managed_daily_quota_ses")

        managed_delivery_enabled = d.pop("managed_delivery_enabled")

        zinn_campaigns_channel_settings = cls(
            line_enabled=line_enabled,
            sms_enabled=sms_enabled,
            whatsapp_enabled=whatsapp_enabled,
            pilot_org_ids=pilot_org_ids,
            telnyx_messaging_profile_id=telnyx_messaging_profile_id,
            whatsapp_phone_number_id=whatsapp_phone_number_id,
            channel_margin_bps=channel_margin_bps,
            effective_channel_margin_bps=effective_channel_margin_bps,
            channel_margin_floor_bps=channel_margin_floor_bps,
            sms_spike_multiplier=sms_spike_multiplier,
            sms_spike_floor_hourly=sms_spike_floor_hourly,
            sms_baseline_days=sms_baseline_days,
            telnyx_low_balance_usd_micros=telnyx_low_balance_usd_micros,
            tendlc_live=tendlc_live,
            tendlc_fee_probe_brand_id=tendlc_fee_probe_brand_id,
            review_monthly_emails=review_monthly_emails,
            review_approved_org_ids=review_approved_org_ids,
            bounce_pause_bps=bounce_pause_bps,
            complaint_pause_bps=complaint_pause_bps,
            bounce_pause_enabled=bounce_pause_enabled,
            complaint_pause_enabled=complaint_pause_enabled,
            bounce_warn_bps=bounce_warn_bps,
            complaint_warn_bps=complaint_warn_bps,
            pause_min_sample=pause_min_sample,
            managed_daily_quota_telnyx=managed_daily_quota_telnyx,
            managed_daily_quota_ses=managed_daily_quota_ses,
            managed_delivery_enabled=managed_delivery_enabled,
        )

        return zinn_campaigns_channel_settings
