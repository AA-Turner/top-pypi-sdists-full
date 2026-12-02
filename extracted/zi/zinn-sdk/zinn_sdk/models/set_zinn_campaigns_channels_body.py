from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetZinnCampaignsChannelsBody")


@_attrs_define
class SetZinnCampaignsChannelsBody:
    """
    Attributes:
        sms_enabled (bool | Unset):
        whatsapp_enabled (bool | Unset):
        pilot_org_ids (list[UUID] | Unset):
        telnyx_messaging_profile_id (str | Unset):
        whatsapp_phone_number_id (str | Unset):
        tendlc_live (bool | Unset): Off (the default): every US 10DLC registration a customer submits is made as a free
            provider MOCK (never sent to The Campaign Registry, never charged, never opens US). On: submissions are real and
            charged.
        tendlc_fee_probe_brand_id (str | Unset): Our own free provider MOCK brand, used only by the weekly fee re-check
            to read the live campaign fee.
        review_approved_org_ids (list[UUID] | Unset): Organisations staff approved to send more e-mail in a month than
            the review line (`review_monthly_emails`).
        bounce_pause_enabled (bool | Unset): Platform default. Off (owner 2026-11-08) — bounces do not pause sending.
        complaint_pause_enabled (bool | Unset): Platform default. On.
        managed_delivery_enabled (bool | Unset): Zinn® managed delivery (F47) for every organisation Campaigns is open
            to. Off: only pilot organisations are offered a managed sender (refusal `managedNotOpen`).
        bounce_pause_bps (int | Unset): Platform bounce pause line, basis points (500 = 5%).
        complaint_pause_bps (int | Unset): Platform complaint pause line, basis points (30 = 0.3%, the default).
        bounce_warn_bps (int | Unset): Soft guard: over it staff are alerted, never a pause (500 = 5%).
        complaint_warn_bps (int | Unset): Soft guard: over it staff are alerted, never a pause (10 = 0.1%).
        managed_daily_quota_telnyx (int | Unset): Our Telnyx account's managed sends per UTC day (refusal
            `managedQuotaInvalid` outside 0..10,000,000).
        managed_daily_quota_ses (int | Unset): Our SES account's managed sends per UTC day (refusal
            `managedQuotaInvalid` outside 0..10,000,000).
    """

    sms_enabled: bool | Unset = UNSET
    whatsapp_enabled: bool | Unset = UNSET
    pilot_org_ids: list[UUID] | Unset = UNSET
    telnyx_messaging_profile_id: str | Unset = UNSET
    whatsapp_phone_number_id: str | Unset = UNSET
    tendlc_live: bool | Unset = UNSET
    tendlc_fee_probe_brand_id: str | Unset = UNSET
    review_approved_org_ids: list[UUID] | Unset = UNSET
    bounce_pause_enabled: bool | Unset = UNSET
    complaint_pause_enabled: bool | Unset = UNSET
    managed_delivery_enabled: bool | Unset = UNSET
    bounce_pause_bps: int | Unset = UNSET
    complaint_pause_bps: int | Unset = UNSET
    bounce_warn_bps: int | Unset = UNSET
    complaint_warn_bps: int | Unset = UNSET
    managed_daily_quota_telnyx: int | Unset = UNSET
    managed_daily_quota_ses: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        sms_enabled = self.sms_enabled

        whatsapp_enabled = self.whatsapp_enabled

        pilot_org_ids: list[str] | Unset = UNSET
        if not isinstance(self.pilot_org_ids, Unset):
            pilot_org_ids = []
            for pilot_org_ids_item_data in self.pilot_org_ids:
                pilot_org_ids_item = str(pilot_org_ids_item_data)
                pilot_org_ids.append(pilot_org_ids_item)

        telnyx_messaging_profile_id = self.telnyx_messaging_profile_id

        whatsapp_phone_number_id = self.whatsapp_phone_number_id

        tendlc_live = self.tendlc_live

        tendlc_fee_probe_brand_id = self.tendlc_fee_probe_brand_id

        review_approved_org_ids: list[str] | Unset = UNSET
        if not isinstance(self.review_approved_org_ids, Unset):
            review_approved_org_ids = []
            for review_approved_org_ids_item_data in self.review_approved_org_ids:
                review_approved_org_ids_item = str(review_approved_org_ids_item_data)
                review_approved_org_ids.append(review_approved_org_ids_item)

        bounce_pause_enabled = self.bounce_pause_enabled

        complaint_pause_enabled = self.complaint_pause_enabled

        managed_delivery_enabled = self.managed_delivery_enabled

        bounce_pause_bps = self.bounce_pause_bps

        complaint_pause_bps = self.complaint_pause_bps

        bounce_warn_bps = self.bounce_warn_bps

        complaint_warn_bps = self.complaint_warn_bps

        managed_daily_quota_telnyx = self.managed_daily_quota_telnyx

        managed_daily_quota_ses = self.managed_daily_quota_ses

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if sms_enabled is not UNSET:
            field_dict["sms_enabled"] = sms_enabled
        if whatsapp_enabled is not UNSET:
            field_dict["whatsapp_enabled"] = whatsapp_enabled
        if pilot_org_ids is not UNSET:
            field_dict["pilot_org_ids"] = pilot_org_ids
        if telnyx_messaging_profile_id is not UNSET:
            field_dict["telnyx_messaging_profile_id"] = telnyx_messaging_profile_id
        if whatsapp_phone_number_id is not UNSET:
            field_dict["whatsapp_phone_number_id"] = whatsapp_phone_number_id
        if tendlc_live is not UNSET:
            field_dict["tendlc_live"] = tendlc_live
        if tendlc_fee_probe_brand_id is not UNSET:
            field_dict["tendlc_fee_probe_brand_id"] = tendlc_fee_probe_brand_id
        if review_approved_org_ids is not UNSET:
            field_dict["review_approved_org_ids"] = review_approved_org_ids
        if bounce_pause_enabled is not UNSET:
            field_dict["bounce_pause_enabled"] = bounce_pause_enabled
        if complaint_pause_enabled is not UNSET:
            field_dict["complaint_pause_enabled"] = complaint_pause_enabled
        if managed_delivery_enabled is not UNSET:
            field_dict["managed_delivery_enabled"] = managed_delivery_enabled
        if bounce_pause_bps is not UNSET:
            field_dict["bounce_pause_bps"] = bounce_pause_bps
        if complaint_pause_bps is not UNSET:
            field_dict["complaint_pause_bps"] = complaint_pause_bps
        if bounce_warn_bps is not UNSET:
            field_dict["bounce_warn_bps"] = bounce_warn_bps
        if complaint_warn_bps is not UNSET:
            field_dict["complaint_warn_bps"] = complaint_warn_bps
        if managed_daily_quota_telnyx is not UNSET:
            field_dict["managed_daily_quota_telnyx"] = managed_daily_quota_telnyx
        if managed_daily_quota_ses is not UNSET:
            field_dict["managed_daily_quota_ses"] = managed_daily_quota_ses

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sms_enabled = d.pop("sms_enabled", UNSET)

        whatsapp_enabled = d.pop("whatsapp_enabled", UNSET)

        _pilot_org_ids = d.pop("pilot_org_ids", UNSET)
        pilot_org_ids: list[UUID] | Unset = UNSET
        if _pilot_org_ids is not UNSET:
            pilot_org_ids = []
            for pilot_org_ids_item_data in _pilot_org_ids:
                pilot_org_ids_item = UUID(pilot_org_ids_item_data)

                pilot_org_ids.append(pilot_org_ids_item)

        telnyx_messaging_profile_id = d.pop("telnyx_messaging_profile_id", UNSET)

        whatsapp_phone_number_id = d.pop("whatsapp_phone_number_id", UNSET)

        tendlc_live = d.pop("tendlc_live", UNSET)

        tendlc_fee_probe_brand_id = d.pop("tendlc_fee_probe_brand_id", UNSET)

        _review_approved_org_ids = d.pop("review_approved_org_ids", UNSET)
        review_approved_org_ids: list[UUID] | Unset = UNSET
        if _review_approved_org_ids is not UNSET:
            review_approved_org_ids = []
            for review_approved_org_ids_item_data in _review_approved_org_ids:
                review_approved_org_ids_item = UUID(review_approved_org_ids_item_data)

                review_approved_org_ids.append(review_approved_org_ids_item)

        bounce_pause_enabled = d.pop("bounce_pause_enabled", UNSET)

        complaint_pause_enabled = d.pop("complaint_pause_enabled", UNSET)

        managed_delivery_enabled = d.pop("managed_delivery_enabled", UNSET)

        bounce_pause_bps = d.pop("bounce_pause_bps", UNSET)

        complaint_pause_bps = d.pop("complaint_pause_bps", UNSET)

        bounce_warn_bps = d.pop("bounce_warn_bps", UNSET)

        complaint_warn_bps = d.pop("complaint_warn_bps", UNSET)

        managed_daily_quota_telnyx = d.pop("managed_daily_quota_telnyx", UNSET)

        managed_daily_quota_ses = d.pop("managed_daily_quota_ses", UNSET)

        set_zinn_campaigns_channels_body = cls(
            sms_enabled=sms_enabled,
            whatsapp_enabled=whatsapp_enabled,
            pilot_org_ids=pilot_org_ids,
            telnyx_messaging_profile_id=telnyx_messaging_profile_id,
            whatsapp_phone_number_id=whatsapp_phone_number_id,
            tendlc_live=tendlc_live,
            tendlc_fee_probe_brand_id=tendlc_fee_probe_brand_id,
            review_approved_org_ids=review_approved_org_ids,
            bounce_pause_enabled=bounce_pause_enabled,
            complaint_pause_enabled=complaint_pause_enabled,
            managed_delivery_enabled=managed_delivery_enabled,
            bounce_pause_bps=bounce_pause_bps,
            complaint_pause_bps=complaint_pause_bps,
            bounce_warn_bps=bounce_warn_bps,
            complaint_warn_bps=complaint_warn_bps,
            managed_daily_quota_telnyx=managed_daily_quota_telnyx,
            managed_daily_quota_ses=managed_daily_quota_ses,
        )

        return set_zinn_campaigns_channels_body
