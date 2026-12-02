from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_google_ads_update_consent_ad_personalization import AdminGoogleAdsUpdateConsentAdPersonalization
from ..models.admin_google_ads_update_consent_ad_user_data import AdminGoogleAdsUpdateConsentAdUserData
from ..models.admin_google_ads_update_lapsed_months import AdminGoogleAdsUpdateLapsedMonths
from ..models.admin_google_ads_update_lists_item import AdminGoogleAdsUpdateListsItem
from ..models.admin_google_ads_update_mode import AdminGoogleAdsUpdateMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_google_ads_audience import AdminGoogleAdsAudience
    from ..models.admin_google_ads_conversions import AdminGoogleAdsConversions
    from ..models.admin_google_ads_downloads_item import AdminGoogleAdsDownloadsItem
    from ..models.admin_google_ads_plugin_store import AdminGoogleAdsPluginStore
    from ..models.admin_google_ads_readiness import AdminGoogleAdsReadiness
    from ..models.admin_google_ads_runs_item import AdminGoogleAdsRunsItem


T = TypeVar("T", bound="AdminGoogleAds")


@_attrs_define
class AdminGoogleAds:
    """
    Attributes:
        mode (AdminGoogleAdsUpdateMode):
        readiness (AdminGoogleAdsReadiness):
        audiences (list[AdminGoogleAdsAudience]):
        runs (list[AdminGoogleAdsRunsItem]):
        conversions (AdminGoogleAdsConversions):
        downloads (list[AdminGoogleAdsDownloadsItem]):
        customer_id (str | Unset):
        login_customer_id (str | Unset):
        consent_ad_user_data (AdminGoogleAdsUpdateConsentAdUserData | Unset):
        consent_ad_personalization (AdminGoogleAdsUpdateConsentAdPersonalization | Unset):
        privacy_policy_updated (datetime.date | None | Unset):
        customer_match_terms_accepted (str | Unset):
        lapsed_months (AdminGoogleAdsUpdateLapsedMonths | Unset):
        lists (list[AdminGoogleAdsUpdateListsItem] | Unset):
        signup_conversion_action (str | Unset):
        purchase_conversion_action (str | Unset):
        plugin_purchase_conversion_action (str | Unset): docs/1002 §5 — the PRIMARY action every Pro plugin's first
            purchase at the plugin store is sent to (and a refund retracted from). Blank = purchases wait, unsent, until one
            is set.
        plugin_trial_conversion_action (str | Unset): docs/1002 §5 — secondary action for a plugin trial started. Blank
            = not sent yet.
        free_plan_conversion_action (str | Unset): docs/1003 §3 — secondary action (value £1) for a free plan taken
            (owner 2026-10-16). Blank = not sent yet.
        domain_live_conversion_action (str | Unset): docs/1006 — secondary UPLOAD_CLICKS action "Zinn® hosting real
            domain live" (BUILDL4) — the customer's own domain first observed reaching our hosting, once per org; a preview
            address never counts. Blank = not sent yet.
        verified_conversion_action (str | Unset): docs/1006 — secondary UPLOAD_CLICKS action "Zinn® e-mail verified" — a
            member of the org verified their e-mail address (za-176), once per org, from our own data. Blank = not sent yet.
        used_app_1h_conversion_action (str | Unset): docs/1006 — secondary UPLOAD_CLICKS action "Zinn® used the app
            after 1 hour" — a member signed in to the app again at least 1 hour after the org was created (za-176), once per
            org, from our own data. Blank = not sent yet.
        used_app_24h_conversion_action (str | Unset): docs/1006 — secondary UPLOAD_CLICKS action "Zinn® used the app
            after 24 hours" — a member signed in to the app again at least 24 hours after the org was created (za-176), once
            per org, from our own data. Blank = not sent yet.
        site_built_conversion_action (str | Unset): docs/1006 — secondary UPLOAD_CLICKS action "Zinn® site built" — the
            org created a site (not deleted; a preview site counts as built, never as a domain) (za-176), once per org, from
            our own data. Blank = not sent yet.
        cloud_trial_conversion_action (str | Unset): docs/1124 — secondary UPLOAD_CLICKS action "Zinn® Cloud trial
            started" (the Cloud trial funnel), once per org, from our own data. Blank = not sent yet.
        cloud_deploy_conversion_action (str | Unset): docs/1124 — secondary UPLOAD_CLICKS action "Zinn® Cloud first
            server built" (the Cloud trial funnel), once per org, from our own data. Blank = not sent yet.
        cloud_paid_conversion_action (str | Unset): docs/1124 — secondary UPLOAD_CLICKS action "Zinn® Cloud first
            payment" (the Cloud trial funnel), once per org, from our own data. Blank = not sent yet.
        uptime_monitor_conversion_action (str | Unset): docs/1006 — secondary UPLOAD_CLICKS action "Zinn® Uptime monitor
            added" — the org added its FIRST uptime monitor (ZUPTIME1), once per org, from our own data. Blank = not sent
            yet.
        ads_trial_conversion_action (str | Unset): za-300 — PRIMARY UPLOAD_CLICKS action "Zinn® Ads trial started"
            (owner ruling 2026-11-03) — the org started the Zinn® Ads 14-day free trial, once per org, from our own data. A
            one-click proposal swaps it with the converted action at ~15 paid a month; never automatic. Blank = not sent
            yet.
        ads_paid_conversion_action (str | Unset): za-300 — secondary UPLOAD_CLICKS action "Zinn® Ads trial converted" —
            the org's Zinn® Ads trial became a paid plan, once per org, valued at its first paid invoice net of tax (integer
            minor units + currency); withdrawn by a RETRACTION when that invoice is refunded. Blank = not sent yet.
        plugin_install_conversion_action (str | Unset): docs/1002 §5 — secondary action for a free plugin install. Blank
            = not sent yet.
        plugin_renewal_conversion_action (str | Unset): docs/1002 §5 — secondary action for a plugin renewal. Blank =
            not sent yet.
        note (str | Unset):
        updated_by (str | Unset):
        updated_at (datetime.datetime | None | Unset):
        plugin_store (AdminGoogleAdsPluginStore | Unset): docs/1002 — the plugin-store feed's conversions by outcome per
            destination (`pending`, `sent`, `test`, `skipped`, `failed`) for Google Ads and GA4.
    """

    mode: AdminGoogleAdsUpdateMode
    readiness: AdminGoogleAdsReadiness
    audiences: list[AdminGoogleAdsAudience]
    runs: list[AdminGoogleAdsRunsItem]
    conversions: AdminGoogleAdsConversions
    downloads: list[AdminGoogleAdsDownloadsItem]
    customer_id: str | Unset = UNSET
    login_customer_id: str | Unset = UNSET
    consent_ad_user_data: AdminGoogleAdsUpdateConsentAdUserData | Unset = UNSET
    consent_ad_personalization: AdminGoogleAdsUpdateConsentAdPersonalization | Unset = UNSET
    privacy_policy_updated: datetime.date | None | Unset = UNSET
    customer_match_terms_accepted: str | Unset = UNSET
    lapsed_months: AdminGoogleAdsUpdateLapsedMonths | Unset = UNSET
    lists: list[AdminGoogleAdsUpdateListsItem] | Unset = UNSET
    signup_conversion_action: str | Unset = UNSET
    purchase_conversion_action: str | Unset = UNSET
    plugin_purchase_conversion_action: str | Unset = UNSET
    plugin_trial_conversion_action: str | Unset = UNSET
    free_plan_conversion_action: str | Unset = UNSET
    domain_live_conversion_action: str | Unset = UNSET
    verified_conversion_action: str | Unset = UNSET
    used_app_1h_conversion_action: str | Unset = UNSET
    used_app_24h_conversion_action: str | Unset = UNSET
    site_built_conversion_action: str | Unset = UNSET
    cloud_trial_conversion_action: str | Unset = UNSET
    cloud_deploy_conversion_action: str | Unset = UNSET
    cloud_paid_conversion_action: str | Unset = UNSET
    uptime_monitor_conversion_action: str | Unset = UNSET
    ads_trial_conversion_action: str | Unset = UNSET
    ads_paid_conversion_action: str | Unset = UNSET
    plugin_install_conversion_action: str | Unset = UNSET
    plugin_renewal_conversion_action: str | Unset = UNSET
    note: str | Unset = UNSET
    updated_by: str | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    plugin_store: AdminGoogleAdsPluginStore | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        readiness = self.readiness.to_dict()

        audiences = []
        for audiences_item_data in self.audiences:
            audiences_item = audiences_item_data.to_dict()
            audiences.append(audiences_item)

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        conversions = self.conversions.to_dict()

        downloads = []
        for downloads_item_data in self.downloads:
            downloads_item = downloads_item_data.to_dict()
            downloads.append(downloads_item)

        customer_id = self.customer_id

        login_customer_id = self.login_customer_id

        consent_ad_user_data: str | Unset = UNSET
        if not isinstance(self.consent_ad_user_data, Unset):
            consent_ad_user_data = self.consent_ad_user_data.value

        consent_ad_personalization: str | Unset = UNSET
        if not isinstance(self.consent_ad_personalization, Unset):
            consent_ad_personalization = self.consent_ad_personalization.value

        privacy_policy_updated: None | str | Unset
        if isinstance(self.privacy_policy_updated, Unset):
            privacy_policy_updated = UNSET
        elif isinstance(self.privacy_policy_updated, datetime.date):
            privacy_policy_updated = self.privacy_policy_updated.isoformat()
        else:
            privacy_policy_updated = self.privacy_policy_updated

        customer_match_terms_accepted = self.customer_match_terms_accepted

        lapsed_months: int | Unset = UNSET
        if not isinstance(self.lapsed_months, Unset):
            lapsed_months = self.lapsed_months.value

        lists: list[str] | Unset = UNSET
        if not isinstance(self.lists, Unset):
            lists = []
            for lists_item_data in self.lists:
                lists_item = lists_item_data.value
                lists.append(lists_item)

        signup_conversion_action = self.signup_conversion_action

        purchase_conversion_action = self.purchase_conversion_action

        plugin_purchase_conversion_action = self.plugin_purchase_conversion_action

        plugin_trial_conversion_action = self.plugin_trial_conversion_action

        free_plan_conversion_action = self.free_plan_conversion_action

        domain_live_conversion_action = self.domain_live_conversion_action

        verified_conversion_action = self.verified_conversion_action

        used_app_1h_conversion_action = self.used_app_1h_conversion_action

        used_app_24h_conversion_action = self.used_app_24h_conversion_action

        site_built_conversion_action = self.site_built_conversion_action

        cloud_trial_conversion_action = self.cloud_trial_conversion_action

        cloud_deploy_conversion_action = self.cloud_deploy_conversion_action

        cloud_paid_conversion_action = self.cloud_paid_conversion_action

        uptime_monitor_conversion_action = self.uptime_monitor_conversion_action

        ads_trial_conversion_action = self.ads_trial_conversion_action

        ads_paid_conversion_action = self.ads_paid_conversion_action

        plugin_install_conversion_action = self.plugin_install_conversion_action

        plugin_renewal_conversion_action = self.plugin_renewal_conversion_action

        note = self.note

        updated_by = self.updated_by

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        plugin_store: dict[str, Any] | Unset = UNSET
        if not isinstance(self.plugin_store, Unset):
            plugin_store = self.plugin_store.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "readiness": readiness,
                "audiences": audiences,
                "runs": runs,
                "conversions": conversions,
                "downloads": downloads,
            }
        )
        if customer_id is not UNSET:
            field_dict["customer_id"] = customer_id
        if login_customer_id is not UNSET:
            field_dict["login_customer_id"] = login_customer_id
        if consent_ad_user_data is not UNSET:
            field_dict["consent_ad_user_data"] = consent_ad_user_data
        if consent_ad_personalization is not UNSET:
            field_dict["consent_ad_personalization"] = consent_ad_personalization
        if privacy_policy_updated is not UNSET:
            field_dict["privacy_policy_updated"] = privacy_policy_updated
        if customer_match_terms_accepted is not UNSET:
            field_dict["customer_match_terms_accepted"] = customer_match_terms_accepted
        if lapsed_months is not UNSET:
            field_dict["lapsed_months"] = lapsed_months
        if lists is not UNSET:
            field_dict["lists"] = lists
        if signup_conversion_action is not UNSET:
            field_dict["signup_conversion_action"] = signup_conversion_action
        if purchase_conversion_action is not UNSET:
            field_dict["purchase_conversion_action"] = purchase_conversion_action
        if plugin_purchase_conversion_action is not UNSET:
            field_dict["plugin_purchase_conversion_action"] = plugin_purchase_conversion_action
        if plugin_trial_conversion_action is not UNSET:
            field_dict["plugin_trial_conversion_action"] = plugin_trial_conversion_action
        if free_plan_conversion_action is not UNSET:
            field_dict["free_plan_conversion_action"] = free_plan_conversion_action
        if domain_live_conversion_action is not UNSET:
            field_dict["domain_live_conversion_action"] = domain_live_conversion_action
        if verified_conversion_action is not UNSET:
            field_dict["verified_conversion_action"] = verified_conversion_action
        if used_app_1h_conversion_action is not UNSET:
            field_dict["used_app_1h_conversion_action"] = used_app_1h_conversion_action
        if used_app_24h_conversion_action is not UNSET:
            field_dict["used_app_24h_conversion_action"] = used_app_24h_conversion_action
        if site_built_conversion_action is not UNSET:
            field_dict["site_built_conversion_action"] = site_built_conversion_action
        if cloud_trial_conversion_action is not UNSET:
            field_dict["cloud_trial_conversion_action"] = cloud_trial_conversion_action
        if cloud_deploy_conversion_action is not UNSET:
            field_dict["cloud_deploy_conversion_action"] = cloud_deploy_conversion_action
        if cloud_paid_conversion_action is not UNSET:
            field_dict["cloud_paid_conversion_action"] = cloud_paid_conversion_action
        if uptime_monitor_conversion_action is not UNSET:
            field_dict["uptime_monitor_conversion_action"] = uptime_monitor_conversion_action
        if ads_trial_conversion_action is not UNSET:
            field_dict["ads_trial_conversion_action"] = ads_trial_conversion_action
        if ads_paid_conversion_action is not UNSET:
            field_dict["ads_paid_conversion_action"] = ads_paid_conversion_action
        if plugin_install_conversion_action is not UNSET:
            field_dict["plugin_install_conversion_action"] = plugin_install_conversion_action
        if plugin_renewal_conversion_action is not UNSET:
            field_dict["plugin_renewal_conversion_action"] = plugin_renewal_conversion_action
        if note is not UNSET:
            field_dict["note"] = note
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if plugin_store is not UNSET:
            field_dict["plugin_store"] = plugin_store

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_google_ads_audience import AdminGoogleAdsAudience  # noqa: PLC0415
        from ..models.admin_google_ads_conversions import AdminGoogleAdsConversions  # noqa: PLC0415
        from ..models.admin_google_ads_downloads_item import AdminGoogleAdsDownloadsItem  # noqa: PLC0415
        from ..models.admin_google_ads_plugin_store import AdminGoogleAdsPluginStore  # noqa: PLC0415
        from ..models.admin_google_ads_readiness import AdminGoogleAdsReadiness  # noqa: PLC0415
        from ..models.admin_google_ads_runs_item import AdminGoogleAdsRunsItem  # noqa: PLC0415

        d = dict(src_dict)
        mode = AdminGoogleAdsUpdateMode(d.pop("mode"))

        readiness = AdminGoogleAdsReadiness.from_dict(d.pop("readiness"))

        audiences = []
        _audiences = d.pop("audiences")
        for audiences_item_data in _audiences:
            audiences_item = AdminGoogleAdsAudience.from_dict(audiences_item_data)

            audiences.append(audiences_item)

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = AdminGoogleAdsRunsItem.from_dict(runs_item_data)

            runs.append(runs_item)

        conversions = AdminGoogleAdsConversions.from_dict(d.pop("conversions"))

        downloads = []
        _downloads = d.pop("downloads")
        for downloads_item_data in _downloads:
            downloads_item = AdminGoogleAdsDownloadsItem.from_dict(downloads_item_data)

            downloads.append(downloads_item)

        customer_id = d.pop("customer_id", UNSET)

        login_customer_id = d.pop("login_customer_id", UNSET)

        _consent_ad_user_data = d.pop("consent_ad_user_data", UNSET)
        consent_ad_user_data: AdminGoogleAdsUpdateConsentAdUserData | Unset
        if isinstance(_consent_ad_user_data, Unset):
            consent_ad_user_data = UNSET
        else:
            consent_ad_user_data = AdminGoogleAdsUpdateConsentAdUserData(_consent_ad_user_data)

        _consent_ad_personalization = d.pop("consent_ad_personalization", UNSET)
        consent_ad_personalization: AdminGoogleAdsUpdateConsentAdPersonalization | Unset
        if isinstance(_consent_ad_personalization, Unset):
            consent_ad_personalization = UNSET
        else:
            consent_ad_personalization = AdminGoogleAdsUpdateConsentAdPersonalization(_consent_ad_personalization)

        def _parse_privacy_policy_updated(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                privacy_policy_updated_type_0 = datetime.date.fromisoformat(data)

                return privacy_policy_updated_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        privacy_policy_updated = _parse_privacy_policy_updated(d.pop("privacy_policy_updated", UNSET))

        customer_match_terms_accepted = d.pop("customer_match_terms_accepted", UNSET)

        _lapsed_months = d.pop("lapsed_months", UNSET)
        lapsed_months: AdminGoogleAdsUpdateLapsedMonths | Unset
        if isinstance(_lapsed_months, Unset):
            lapsed_months = UNSET
        else:
            lapsed_months = AdminGoogleAdsUpdateLapsedMonths(_lapsed_months)

        _lists = d.pop("lists", UNSET)
        lists: list[AdminGoogleAdsUpdateListsItem] | Unset = UNSET
        if _lists is not UNSET:
            lists = []
            for lists_item_data in _lists:
                lists_item = AdminGoogleAdsUpdateListsItem(lists_item_data)

                lists.append(lists_item)

        signup_conversion_action = d.pop("signup_conversion_action", UNSET)

        purchase_conversion_action = d.pop("purchase_conversion_action", UNSET)

        plugin_purchase_conversion_action = d.pop("plugin_purchase_conversion_action", UNSET)

        plugin_trial_conversion_action = d.pop("plugin_trial_conversion_action", UNSET)

        free_plan_conversion_action = d.pop("free_plan_conversion_action", UNSET)

        domain_live_conversion_action = d.pop("domain_live_conversion_action", UNSET)

        verified_conversion_action = d.pop("verified_conversion_action", UNSET)

        used_app_1h_conversion_action = d.pop("used_app_1h_conversion_action", UNSET)

        used_app_24h_conversion_action = d.pop("used_app_24h_conversion_action", UNSET)

        site_built_conversion_action = d.pop("site_built_conversion_action", UNSET)

        cloud_trial_conversion_action = d.pop("cloud_trial_conversion_action", UNSET)

        cloud_deploy_conversion_action = d.pop("cloud_deploy_conversion_action", UNSET)

        cloud_paid_conversion_action = d.pop("cloud_paid_conversion_action", UNSET)

        uptime_monitor_conversion_action = d.pop("uptime_monitor_conversion_action", UNSET)

        ads_trial_conversion_action = d.pop("ads_trial_conversion_action", UNSET)

        ads_paid_conversion_action = d.pop("ads_paid_conversion_action", UNSET)

        plugin_install_conversion_action = d.pop("plugin_install_conversion_action", UNSET)

        plugin_renewal_conversion_action = d.pop("plugin_renewal_conversion_action", UNSET)

        note = d.pop("note", UNSET)

        updated_by = d.pop("updated_by", UNSET)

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

        _plugin_store = d.pop("plugin_store", UNSET)
        plugin_store: AdminGoogleAdsPluginStore | Unset
        if isinstance(_plugin_store, Unset):
            plugin_store = UNSET
        else:
            plugin_store = AdminGoogleAdsPluginStore.from_dict(_plugin_store)

        admin_google_ads = cls(
            mode=mode,
            readiness=readiness,
            audiences=audiences,
            runs=runs,
            conversions=conversions,
            downloads=downloads,
            customer_id=customer_id,
            login_customer_id=login_customer_id,
            consent_ad_user_data=consent_ad_user_data,
            consent_ad_personalization=consent_ad_personalization,
            privacy_policy_updated=privacy_policy_updated,
            customer_match_terms_accepted=customer_match_terms_accepted,
            lapsed_months=lapsed_months,
            lists=lists,
            signup_conversion_action=signup_conversion_action,
            purchase_conversion_action=purchase_conversion_action,
            plugin_purchase_conversion_action=plugin_purchase_conversion_action,
            plugin_trial_conversion_action=plugin_trial_conversion_action,
            free_plan_conversion_action=free_plan_conversion_action,
            domain_live_conversion_action=domain_live_conversion_action,
            verified_conversion_action=verified_conversion_action,
            used_app_1h_conversion_action=used_app_1h_conversion_action,
            used_app_24h_conversion_action=used_app_24h_conversion_action,
            site_built_conversion_action=site_built_conversion_action,
            cloud_trial_conversion_action=cloud_trial_conversion_action,
            cloud_deploy_conversion_action=cloud_deploy_conversion_action,
            cloud_paid_conversion_action=cloud_paid_conversion_action,
            uptime_monitor_conversion_action=uptime_monitor_conversion_action,
            ads_trial_conversion_action=ads_trial_conversion_action,
            ads_paid_conversion_action=ads_paid_conversion_action,
            plugin_install_conversion_action=plugin_install_conversion_action,
            plugin_renewal_conversion_action=plugin_renewal_conversion_action,
            note=note,
            updated_by=updated_by,
            updated_at=updated_at,
            plugin_store=plugin_store,
        )

        admin_google_ads.additional_properties = d
        return admin_google_ads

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
