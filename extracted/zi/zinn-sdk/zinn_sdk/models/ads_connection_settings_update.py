from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_budget_raise_mode import AdsBudgetRaiseMode
from ..models.ads_business_type import AdsBusinessType
from ..models.ads_connection_settings_update_budget_raise_scope import AdsConnectionSettingsUpdateBudgetRaiseScope
from ..models.ads_connection_settings_update_collision_mode import AdsConnectionSettingsUpdateCollisionMode
from ..models.ads_connection_settings_update_country_waste_mode import AdsConnectionSettingsUpdateCountryWasteMode
from ..models.ads_connection_settings_update_rsa_test_metric import AdsConnectionSettingsUpdateRsaTestMetric
from ..models.ads_connection_settings_update_status import AdsConnectionSettingsUpdateStatus
from ..models.ads_connection_settings_update_tidy_paused_mode import AdsConnectionSettingsUpdateTidyPausedMode
from ..models.ads_pacing_mode import AdsPacingMode
from ..models.ads_pacing_strategy import AdsPacingStrategy
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_build_market import AdsBuildMarket
    from ..models.ads_campaign_ladder import AdsCampaignLadder
    from ..models.ads_connection_settings_update_budget_raise_campaigns import (
        AdsConnectionSettingsUpdateBudgetRaiseCampaigns,
    )
    from ..models.ads_connection_settings_update_modes import AdsConnectionSettingsUpdateModes
    from ..models.ads_connection_settings_update_offer_profiles import AdsConnectionSettingsUpdateOfferProfiles
    from ..models.ads_connection_settings_update_pacing_minimums import AdsConnectionSettingsUpdatePacingMinimums
    from ..models.ads_ladder_signals import AdsLadderSignals


T = TypeVar("T", bound="AdsConnectionSettingsUpdate")


@_attrs_define
class AdsConnectionSettingsUpdate:
    """One connected account's autopilot settings (UI1, za-18). Only what is sent changes. Plan rules: `auto` in `modes`,
    `hold_until_sale` and `roas_target_pct` need autopilot (Starter and above); more than one language in `markets` and
    turning `competitor_automation` on need Pro and above. Turning a thing off is never refused.

        Attributes:
            label (str | Unset):
            status (AdsConnectionSettingsUpdateStatus | Unset):
            modes (AdsConnectionSettingsUpdateModes | Unset):
            daily_ceiling_minor (int | None | Unset):
            monthly_ceiling_minor (int | None | Unset):
            ceiling_currency (str | Unset):
            hold_until_sale (bool | Unset):
            roas_target_pct (int | None | Unset):
            markets (list[AdsBuildMarket] | Unset):
            competitor_automation (bool | Unset):
            collision_mode (AdsConnectionSettingsUpdateCollisionMode | Unset):
            auto_new_countries (bool | Unset):
            new_country_max_per_month (int | Unset):
            new_country_budget_minor (int | None | Unset):
            new_country_min_conversions (int | Unset):
            new_country_min_clicks (int | Unset):
            auto_cap_raise (bool | Unset):
            auto_bid_switch (bool | Unset): LADDERFIX: let Zinn® Ads switch bidding automatically when there's enough data
                (default false: approve-first).
            auto_push_tests (bool | Unset):
            push_test_max_running (int | Unset):
            push_test_confidence_pct (int | Unset):
            budget_raise_mode (AdsBudgetRaiseMode | Unset): za-144 — a converting campaign held back by its budget (≥50% of
                impressions lost to budget at a cost per conversion at or below the account's, 7 days): `auto` raises it +25% by
                itself, `suggest` (the default) queues the raise for approval, `off` only flags it (za-142). Never a budget
                changed in the last 7 days; the spend ceiling always wins.
            budget_raise_scope (AdsConnectionSettingsUpdateBudgetRaiseScope | Unset):
            budget_raise_built (bool | Unset): za-111: campaigns Zinn® Ads built are raised by themselves while the
                autopilot is on. Turning it back on counts from that moment (nothing back-dated).
            budget_raise_campaigns (AdsConnectionSettingsUpdateBudgetRaiseCampaigns | Unset): Google campaign id (digits) →
                mode, at most 500. Setting `auto` (for all or for a campaign) needs autopilot (Starter and above).
            pacing_mode (AdsPacingMode | Unset): za-N17 — when the month-end spend forecast drifts beyond
                `pacing_deviation_pct` from the target: `auto` corrects the daily budgets by itself (at most
                `pacing_change_cap_pct`, default 30%, a step, once a week per budget, inside the spend ceiling, with the 30-day
                Undo; needs autopilot, Starter and above), `suggest` (the default) queues the correction for approval, `off`
                only warns.
            pacing_deviation_pct (int | Unset):
            pacing_target_minor (int | None | Unset):
            pacing_strategy (AdsPacingStrategy | Unset): za-199 (BUDGETMV1) — how the month's money is spread over its days:
                `even` (the same each day), `day_of_week` (the account's own weekday pattern over the last 28 days; the forecast
                runs on it too), `front_loaded` (each day weighted by the days left, the 1st heaviest). The correction scales
                the budgets to today's share of what is left.
            pacing_change_cap_pct (int | Unset):
            pacing_rollover (bool | Unset):
            pacing_pause_over (bool | Unset):
            pacing_minimums (AdsConnectionSettingsUpdatePacingMinimums | Unset):
            tidy_paused_days (int | None | Unset):
            shield_min_clicks (int | None | Unset): IPROTATE (za-59). null = recommended. `422 badShieldSetting` outside the
                bounds.
            shield_stale_days (int | None | Unset):
            shield_waste_min_clicks (int | None | Unset):
            tidy_paused_mode (AdsConnectionSettingsUpdateTidyPausedMode | Unset): Setting `auto` needs autopilot (Starter
                and above). `422 badTidyDays`.
            conversion_lag_days (int | None | Unset):
            cta_words (list[str] | Unset): Trimmed and de-duplicated; more than 10 or one over 60 characters is `422
                badCtaWords`.
            free_plan_campaigns (list[str] | Unset): za-251: Google campaign ids whose product has a free plan / free
                listing (replaces the list; digits only, de-duplicated). Anything else is `422 badFreePlanCampaigns`.
            offer_profiles (AdsConnectionSettingsUpdateOfferProfiles | Unset): OFFERFIT: `{campaign_id: profile | null}` —
                the customer's own words for what a campaign sells (`sells` required, up to 20 items of 120 characters each);
                `null` resets it to the automatic profile. Campaigns not named are unchanged. No `sells` is `422
                badOfferProfile` (field `offer_profile.sells`).
            waste_threshold_minor (int | None | Unset): WASTEFIX r3 — the customer's own waste threshold (minor units of the
                account currency); null = back to the recommended value. Out of range is `422 badWasteSetting`.
            cluster_min_terms (int | None | Unset): WASTEFIX r3 — the customer's own cluster size; null = back to the
                recommended 5. Out of range is `422 badWasteSetting`.
            focus_min_conversions (int | None | Unset): ADSFOCUS-GUARD (za-258) — the customer's own floor of account
                conversions for the campaign-focus switch; null = back to the recommended 15. Out of range is `422 badLimit`.
            excluded_countries (list[str] | Unset): ISO 3166-1 alpha-2 codes Google can target; anything else is `422
                badExcludedCountries`.
            country_waste_mode (AdsConnectionSettingsUpdateCountryWasteMode | Unset):
            country_cut_on (bool | Unset):
            country_cut_window_days (int | Unset):
            country_cut_spend_minor (int | None | Unset): null = the recommended £25 in the account currency ("Reset to
                recommended").
            country_cut_share_pct (int | Unset):
            country_cut_rate_pct (int | Unset):
            country_cut_keep (list[str] | Unset): ISO 3166-1 alpha-2 codes Google can target; anything else is `422
                badCountryCutSetting`.
            business_type (AdsBusinessType | Unset): BUILDL2 (za-153) — the kind of business the account sells for; it
                decides which conversion action is each signal-ladder stage's signal by default (by Google's conversion-action
                category) and how long the truth (stage 3) takes to arrive. `""` = not chosen (every category is read). Changes
                what is measured, never what is written.
            ladder_signals (AdsLadderSignals | Unset): BUILDL2 (za-153) — the customer's own choice of signal per stage:
                `"1"` (sign-up / lead), `"2"` (activation / qualified), `"3"` (paid) → conversion action resource names
                (`customers/<id>/conversionActions/<id>`), at most 50 each, an action on one stage only; a stage left out
                follows the business type. `422 badLadderSetting` otherwise.
            campaign_ladder (AdsCampaignLadder | Unset): BUILDL3 (gap a) — one account can sell two kinds of thing (hosting
                judged on a real domain going live, plugins on installs), so a campaign can carry its own `business_type` and/or
                `signals` (the `AdsLadderSignals` shape); the account's choice fills whatever it does not set, and a campaign
                not listed follows the account. Keyed by the network's campaign id (digits), at most 500; an empty entry is
                dropped. `422 badLadderSetting` otherwise.
            rsa_tests (bool | Unset):
            rsa_test_confidence_pct (int | Unset):
            rsa_test_min_impressions (int | Unset):
            rsa_test_min_clicks (int | Unset):
            rsa_test_min_days (int | Unset):
            rsa_test_metric (AdsConnectionSettingsUpdateRsaTestMetric | Unset):
            reach_min_searches (int | Unset):
            reach_test_days (int | Unset):
    """

    label: str | Unset = UNSET
    status: AdsConnectionSettingsUpdateStatus | Unset = UNSET
    modes: AdsConnectionSettingsUpdateModes | Unset = UNSET
    daily_ceiling_minor: int | None | Unset = UNSET
    monthly_ceiling_minor: int | None | Unset = UNSET
    ceiling_currency: str | Unset = UNSET
    hold_until_sale: bool | Unset = UNSET
    roas_target_pct: int | None | Unset = UNSET
    markets: list[AdsBuildMarket] | Unset = UNSET
    competitor_automation: bool | Unset = UNSET
    collision_mode: AdsConnectionSettingsUpdateCollisionMode | Unset = UNSET
    auto_new_countries: bool | Unset = UNSET
    new_country_max_per_month: int | Unset = UNSET
    new_country_budget_minor: int | None | Unset = UNSET
    new_country_min_conversions: int | Unset = UNSET
    new_country_min_clicks: int | Unset = UNSET
    auto_cap_raise: bool | Unset = UNSET
    auto_bid_switch: bool | Unset = UNSET
    auto_push_tests: bool | Unset = UNSET
    push_test_max_running: int | Unset = UNSET
    push_test_confidence_pct: int | Unset = UNSET
    budget_raise_mode: AdsBudgetRaiseMode | Unset = UNSET
    budget_raise_scope: AdsConnectionSettingsUpdateBudgetRaiseScope | Unset = UNSET
    budget_raise_built: bool | Unset = UNSET
    budget_raise_campaigns: AdsConnectionSettingsUpdateBudgetRaiseCampaigns | Unset = UNSET
    pacing_mode: AdsPacingMode | Unset = UNSET
    pacing_deviation_pct: int | Unset = UNSET
    pacing_target_minor: int | None | Unset = UNSET
    pacing_strategy: AdsPacingStrategy | Unset = UNSET
    pacing_change_cap_pct: int | Unset = UNSET
    pacing_rollover: bool | Unset = UNSET
    pacing_pause_over: bool | Unset = UNSET
    pacing_minimums: AdsConnectionSettingsUpdatePacingMinimums | Unset = UNSET
    tidy_paused_days: int | None | Unset = UNSET
    shield_min_clicks: int | None | Unset = UNSET
    shield_stale_days: int | None | Unset = UNSET
    shield_waste_min_clicks: int | None | Unset = UNSET
    tidy_paused_mode: AdsConnectionSettingsUpdateTidyPausedMode | Unset = UNSET
    conversion_lag_days: int | None | Unset = UNSET
    cta_words: list[str] | Unset = UNSET
    free_plan_campaigns: list[str] | Unset = UNSET
    offer_profiles: AdsConnectionSettingsUpdateOfferProfiles | Unset = UNSET
    waste_threshold_minor: int | None | Unset = UNSET
    cluster_min_terms: int | None | Unset = UNSET
    focus_min_conversions: int | None | Unset = UNSET
    excluded_countries: list[str] | Unset = UNSET
    country_waste_mode: AdsConnectionSettingsUpdateCountryWasteMode | Unset = UNSET
    country_cut_on: bool | Unset = UNSET
    country_cut_window_days: int | Unset = UNSET
    country_cut_spend_minor: int | None | Unset = UNSET
    country_cut_share_pct: int | Unset = UNSET
    country_cut_rate_pct: int | Unset = UNSET
    country_cut_keep: list[str] | Unset = UNSET
    business_type: AdsBusinessType | Unset = UNSET
    ladder_signals: AdsLadderSignals | Unset = UNSET
    campaign_ladder: AdsCampaignLadder | Unset = UNSET
    rsa_tests: bool | Unset = UNSET
    rsa_test_confidence_pct: int | Unset = UNSET
    rsa_test_min_impressions: int | Unset = UNSET
    rsa_test_min_clicks: int | Unset = UNSET
    rsa_test_min_days: int | Unset = UNSET
    rsa_test_metric: AdsConnectionSettingsUpdateRsaTestMetric | Unset = UNSET
    reach_min_searches: int | Unset = UNSET
    reach_test_days: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        modes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.modes, Unset):
            modes = self.modes.to_dict()

        daily_ceiling_minor: int | None | Unset
        if isinstance(self.daily_ceiling_minor, Unset):
            daily_ceiling_minor = UNSET
        else:
            daily_ceiling_minor = self.daily_ceiling_minor

        monthly_ceiling_minor: int | None | Unset
        if isinstance(self.monthly_ceiling_minor, Unset):
            monthly_ceiling_minor = UNSET
        else:
            monthly_ceiling_minor = self.monthly_ceiling_minor

        ceiling_currency = self.ceiling_currency

        hold_until_sale = self.hold_until_sale

        roas_target_pct: int | None | Unset
        if isinstance(self.roas_target_pct, Unset):
            roas_target_pct = UNSET
        else:
            roas_target_pct = self.roas_target_pct

        markets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.markets, Unset):
            markets = []
            for markets_item_data in self.markets:
                markets_item = markets_item_data.to_dict()
                markets.append(markets_item)

        competitor_automation = self.competitor_automation

        collision_mode: str | Unset = UNSET
        if not isinstance(self.collision_mode, Unset):
            collision_mode = self.collision_mode.value

        auto_new_countries = self.auto_new_countries

        new_country_max_per_month = self.new_country_max_per_month

        new_country_budget_minor: int | None | Unset
        if isinstance(self.new_country_budget_minor, Unset):
            new_country_budget_minor = UNSET
        else:
            new_country_budget_minor = self.new_country_budget_minor

        new_country_min_conversions = self.new_country_min_conversions

        new_country_min_clicks = self.new_country_min_clicks

        auto_cap_raise = self.auto_cap_raise

        auto_bid_switch = self.auto_bid_switch

        auto_push_tests = self.auto_push_tests

        push_test_max_running = self.push_test_max_running

        push_test_confidence_pct = self.push_test_confidence_pct

        budget_raise_mode: str | Unset = UNSET
        if not isinstance(self.budget_raise_mode, Unset):
            budget_raise_mode = self.budget_raise_mode.value

        budget_raise_scope: str | Unset = UNSET
        if not isinstance(self.budget_raise_scope, Unset):
            budget_raise_scope = self.budget_raise_scope.value

        budget_raise_built = self.budget_raise_built

        budget_raise_campaigns: dict[str, Any] | Unset = UNSET
        if not isinstance(self.budget_raise_campaigns, Unset):
            budget_raise_campaigns = self.budget_raise_campaigns.to_dict()

        pacing_mode: str | Unset = UNSET
        if not isinstance(self.pacing_mode, Unset):
            pacing_mode = self.pacing_mode.value

        pacing_deviation_pct = self.pacing_deviation_pct

        pacing_target_minor: int | None | Unset
        if isinstance(self.pacing_target_minor, Unset):
            pacing_target_minor = UNSET
        else:
            pacing_target_minor = self.pacing_target_minor

        pacing_strategy: str | Unset = UNSET
        if not isinstance(self.pacing_strategy, Unset):
            pacing_strategy = self.pacing_strategy.value

        pacing_change_cap_pct = self.pacing_change_cap_pct

        pacing_rollover = self.pacing_rollover

        pacing_pause_over = self.pacing_pause_over

        pacing_minimums: dict[str, Any] | Unset = UNSET
        if not isinstance(self.pacing_minimums, Unset):
            pacing_minimums = self.pacing_minimums.to_dict()

        tidy_paused_days: int | None | Unset
        if isinstance(self.tidy_paused_days, Unset):
            tidy_paused_days = UNSET
        else:
            tidy_paused_days = self.tidy_paused_days

        shield_min_clicks: int | None | Unset
        if isinstance(self.shield_min_clicks, Unset):
            shield_min_clicks = UNSET
        else:
            shield_min_clicks = self.shield_min_clicks

        shield_stale_days: int | None | Unset
        if isinstance(self.shield_stale_days, Unset):
            shield_stale_days = UNSET
        else:
            shield_stale_days = self.shield_stale_days

        shield_waste_min_clicks: int | None | Unset
        if isinstance(self.shield_waste_min_clicks, Unset):
            shield_waste_min_clicks = UNSET
        else:
            shield_waste_min_clicks = self.shield_waste_min_clicks

        tidy_paused_mode: str | Unset = UNSET
        if not isinstance(self.tidy_paused_mode, Unset):
            tidy_paused_mode = self.tidy_paused_mode.value

        conversion_lag_days: int | None | Unset
        if isinstance(self.conversion_lag_days, Unset):
            conversion_lag_days = UNSET
        else:
            conversion_lag_days = self.conversion_lag_days

        cta_words: list[str] | Unset = UNSET
        if not isinstance(self.cta_words, Unset):
            cta_words = self.cta_words

        free_plan_campaigns: list[str] | Unset = UNSET
        if not isinstance(self.free_plan_campaigns, Unset):
            free_plan_campaigns = self.free_plan_campaigns

        offer_profiles: dict[str, Any] | Unset = UNSET
        if not isinstance(self.offer_profiles, Unset):
            offer_profiles = self.offer_profiles.to_dict()

        waste_threshold_minor: int | None | Unset
        if isinstance(self.waste_threshold_minor, Unset):
            waste_threshold_minor = UNSET
        else:
            waste_threshold_minor = self.waste_threshold_minor

        cluster_min_terms: int | None | Unset
        if isinstance(self.cluster_min_terms, Unset):
            cluster_min_terms = UNSET
        else:
            cluster_min_terms = self.cluster_min_terms

        focus_min_conversions: int | None | Unset
        if isinstance(self.focus_min_conversions, Unset):
            focus_min_conversions = UNSET
        else:
            focus_min_conversions = self.focus_min_conversions

        excluded_countries: list[str] | Unset = UNSET
        if not isinstance(self.excluded_countries, Unset):
            excluded_countries = self.excluded_countries

        country_waste_mode: str | Unset = UNSET
        if not isinstance(self.country_waste_mode, Unset):
            country_waste_mode = self.country_waste_mode.value

        country_cut_on = self.country_cut_on

        country_cut_window_days = self.country_cut_window_days

        country_cut_spend_minor: int | None | Unset
        if isinstance(self.country_cut_spend_minor, Unset):
            country_cut_spend_minor = UNSET
        else:
            country_cut_spend_minor = self.country_cut_spend_minor

        country_cut_share_pct = self.country_cut_share_pct

        country_cut_rate_pct = self.country_cut_rate_pct

        country_cut_keep: list[str] | Unset = UNSET
        if not isinstance(self.country_cut_keep, Unset):
            country_cut_keep = self.country_cut_keep

        business_type: str | Unset = UNSET
        if not isinstance(self.business_type, Unset):
            business_type = self.business_type.value

        ladder_signals: dict[str, Any] | Unset = UNSET
        if not isinstance(self.ladder_signals, Unset):
            ladder_signals = self.ladder_signals.to_dict()

        campaign_ladder: dict[str, Any] | Unset = UNSET
        if not isinstance(self.campaign_ladder, Unset):
            campaign_ladder = self.campaign_ladder.to_dict()

        rsa_tests = self.rsa_tests

        rsa_test_confidence_pct = self.rsa_test_confidence_pct

        rsa_test_min_impressions = self.rsa_test_min_impressions

        rsa_test_min_clicks = self.rsa_test_min_clicks

        rsa_test_min_days = self.rsa_test_min_days

        rsa_test_metric: str | Unset = UNSET
        if not isinstance(self.rsa_test_metric, Unset):
            rsa_test_metric = self.rsa_test_metric.value

        reach_min_searches = self.reach_min_searches

        reach_test_days = self.reach_test_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if label is not UNSET:
            field_dict["label"] = label
        if status is not UNSET:
            field_dict["status"] = status
        if modes is not UNSET:
            field_dict["modes"] = modes
        if daily_ceiling_minor is not UNSET:
            field_dict["daily_ceiling_minor"] = daily_ceiling_minor
        if monthly_ceiling_minor is not UNSET:
            field_dict["monthly_ceiling_minor"] = monthly_ceiling_minor
        if ceiling_currency is not UNSET:
            field_dict["ceiling_currency"] = ceiling_currency
        if hold_until_sale is not UNSET:
            field_dict["hold_until_sale"] = hold_until_sale
        if roas_target_pct is not UNSET:
            field_dict["roas_target_pct"] = roas_target_pct
        if markets is not UNSET:
            field_dict["markets"] = markets
        if competitor_automation is not UNSET:
            field_dict["competitor_automation"] = competitor_automation
        if collision_mode is not UNSET:
            field_dict["collision_mode"] = collision_mode
        if auto_new_countries is not UNSET:
            field_dict["auto_new_countries"] = auto_new_countries
        if new_country_max_per_month is not UNSET:
            field_dict["new_country_max_per_month"] = new_country_max_per_month
        if new_country_budget_minor is not UNSET:
            field_dict["new_country_budget_minor"] = new_country_budget_minor
        if new_country_min_conversions is not UNSET:
            field_dict["new_country_min_conversions"] = new_country_min_conversions
        if new_country_min_clicks is not UNSET:
            field_dict["new_country_min_clicks"] = new_country_min_clicks
        if auto_cap_raise is not UNSET:
            field_dict["auto_cap_raise"] = auto_cap_raise
        if auto_bid_switch is not UNSET:
            field_dict["auto_bid_switch"] = auto_bid_switch
        if auto_push_tests is not UNSET:
            field_dict["auto_push_tests"] = auto_push_tests
        if push_test_max_running is not UNSET:
            field_dict["push_test_max_running"] = push_test_max_running
        if push_test_confidence_pct is not UNSET:
            field_dict["push_test_confidence_pct"] = push_test_confidence_pct
        if budget_raise_mode is not UNSET:
            field_dict["budget_raise_mode"] = budget_raise_mode
        if budget_raise_scope is not UNSET:
            field_dict["budget_raise_scope"] = budget_raise_scope
        if budget_raise_built is not UNSET:
            field_dict["budget_raise_built"] = budget_raise_built
        if budget_raise_campaigns is not UNSET:
            field_dict["budget_raise_campaigns"] = budget_raise_campaigns
        if pacing_mode is not UNSET:
            field_dict["pacing_mode"] = pacing_mode
        if pacing_deviation_pct is not UNSET:
            field_dict["pacing_deviation_pct"] = pacing_deviation_pct
        if pacing_target_minor is not UNSET:
            field_dict["pacing_target_minor"] = pacing_target_minor
        if pacing_strategy is not UNSET:
            field_dict["pacing_strategy"] = pacing_strategy
        if pacing_change_cap_pct is not UNSET:
            field_dict["pacing_change_cap_pct"] = pacing_change_cap_pct
        if pacing_rollover is not UNSET:
            field_dict["pacing_rollover"] = pacing_rollover
        if pacing_pause_over is not UNSET:
            field_dict["pacing_pause_over"] = pacing_pause_over
        if pacing_minimums is not UNSET:
            field_dict["pacing_minimums"] = pacing_minimums
        if tidy_paused_days is not UNSET:
            field_dict["tidy_paused_days"] = tidy_paused_days
        if shield_min_clicks is not UNSET:
            field_dict["shield_min_clicks"] = shield_min_clicks
        if shield_stale_days is not UNSET:
            field_dict["shield_stale_days"] = shield_stale_days
        if shield_waste_min_clicks is not UNSET:
            field_dict["shield_waste_min_clicks"] = shield_waste_min_clicks
        if tidy_paused_mode is not UNSET:
            field_dict["tidy_paused_mode"] = tidy_paused_mode
        if conversion_lag_days is not UNSET:
            field_dict["conversion_lag_days"] = conversion_lag_days
        if cta_words is not UNSET:
            field_dict["cta_words"] = cta_words
        if free_plan_campaigns is not UNSET:
            field_dict["free_plan_campaigns"] = free_plan_campaigns
        if offer_profiles is not UNSET:
            field_dict["offer_profiles"] = offer_profiles
        if waste_threshold_minor is not UNSET:
            field_dict["waste_threshold_minor"] = waste_threshold_minor
        if cluster_min_terms is not UNSET:
            field_dict["cluster_min_terms"] = cluster_min_terms
        if focus_min_conversions is not UNSET:
            field_dict["focus_min_conversions"] = focus_min_conversions
        if excluded_countries is not UNSET:
            field_dict["excluded_countries"] = excluded_countries
        if country_waste_mode is not UNSET:
            field_dict["country_waste_mode"] = country_waste_mode
        if country_cut_on is not UNSET:
            field_dict["country_cut_on"] = country_cut_on
        if country_cut_window_days is not UNSET:
            field_dict["country_cut_window_days"] = country_cut_window_days
        if country_cut_spend_minor is not UNSET:
            field_dict["country_cut_spend_minor"] = country_cut_spend_minor
        if country_cut_share_pct is not UNSET:
            field_dict["country_cut_share_pct"] = country_cut_share_pct
        if country_cut_rate_pct is not UNSET:
            field_dict["country_cut_rate_pct"] = country_cut_rate_pct
        if country_cut_keep is not UNSET:
            field_dict["country_cut_keep"] = country_cut_keep
        if business_type is not UNSET:
            field_dict["business_type"] = business_type
        if ladder_signals is not UNSET:
            field_dict["ladder_signals"] = ladder_signals
        if campaign_ladder is not UNSET:
            field_dict["campaign_ladder"] = campaign_ladder
        if rsa_tests is not UNSET:
            field_dict["rsa_tests"] = rsa_tests
        if rsa_test_confidence_pct is not UNSET:
            field_dict["rsa_test_confidence_pct"] = rsa_test_confidence_pct
        if rsa_test_min_impressions is not UNSET:
            field_dict["rsa_test_min_impressions"] = rsa_test_min_impressions
        if rsa_test_min_clicks is not UNSET:
            field_dict["rsa_test_min_clicks"] = rsa_test_min_clicks
        if rsa_test_min_days is not UNSET:
            field_dict["rsa_test_min_days"] = rsa_test_min_days
        if rsa_test_metric is not UNSET:
            field_dict["rsa_test_metric"] = rsa_test_metric
        if reach_min_searches is not UNSET:
            field_dict["reach_min_searches"] = reach_min_searches
        if reach_test_days is not UNSET:
            field_dict["reach_test_days"] = reach_test_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_build_market import AdsBuildMarket  # noqa: PLC0415
        from ..models.ads_campaign_ladder import AdsCampaignLadder  # noqa: PLC0415
        from ..models.ads_connection_settings_update_budget_raise_campaigns import (
            AdsConnectionSettingsUpdateBudgetRaiseCampaigns,  # noqa: PLC0415
        )
        from ..models.ads_connection_settings_update_modes import AdsConnectionSettingsUpdateModes  # noqa: PLC0415
        from ..models.ads_connection_settings_update_offer_profiles import AdsConnectionSettingsUpdateOfferProfiles  # noqa: PLC0415
        from ..models.ads_connection_settings_update_pacing_minimums import AdsConnectionSettingsUpdatePacingMinimums  # noqa: PLC0415
        from ..models.ads_ladder_signals import AdsLadderSignals  # noqa: PLC0415

        d = dict(src_dict)
        label = d.pop("label", UNSET)

        _status = d.pop("status", UNSET)
        status: AdsConnectionSettingsUpdateStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = AdsConnectionSettingsUpdateStatus(_status)

        _modes = d.pop("modes", UNSET)
        modes: AdsConnectionSettingsUpdateModes | Unset
        if isinstance(_modes, Unset):
            modes = UNSET
        else:
            modes = AdsConnectionSettingsUpdateModes.from_dict(_modes)

        def _parse_daily_ceiling_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        daily_ceiling_minor = _parse_daily_ceiling_minor(d.pop("daily_ceiling_minor", UNSET))

        def _parse_monthly_ceiling_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        monthly_ceiling_minor = _parse_monthly_ceiling_minor(d.pop("monthly_ceiling_minor", UNSET))

        ceiling_currency = d.pop("ceiling_currency", UNSET)

        hold_until_sale = d.pop("hold_until_sale", UNSET)

        def _parse_roas_target_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        roas_target_pct = _parse_roas_target_pct(d.pop("roas_target_pct", UNSET))

        _markets = d.pop("markets", UNSET)
        markets: list[AdsBuildMarket] | Unset = UNSET
        if _markets is not UNSET:
            markets = []
            for markets_item_data in _markets:
                markets_item = AdsBuildMarket.from_dict(markets_item_data)

                markets.append(markets_item)

        competitor_automation = d.pop("competitor_automation", UNSET)

        _collision_mode = d.pop("collision_mode", UNSET)
        collision_mode: AdsConnectionSettingsUpdateCollisionMode | Unset
        if isinstance(_collision_mode, Unset):
            collision_mode = UNSET
        else:
            collision_mode = AdsConnectionSettingsUpdateCollisionMode(_collision_mode)

        auto_new_countries = d.pop("auto_new_countries", UNSET)

        new_country_max_per_month = d.pop("new_country_max_per_month", UNSET)

        def _parse_new_country_budget_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        new_country_budget_minor = _parse_new_country_budget_minor(d.pop("new_country_budget_minor", UNSET))

        new_country_min_conversions = d.pop("new_country_min_conversions", UNSET)

        new_country_min_clicks = d.pop("new_country_min_clicks", UNSET)

        auto_cap_raise = d.pop("auto_cap_raise", UNSET)

        auto_bid_switch = d.pop("auto_bid_switch", UNSET)

        auto_push_tests = d.pop("auto_push_tests", UNSET)

        push_test_max_running = d.pop("push_test_max_running", UNSET)

        push_test_confidence_pct = d.pop("push_test_confidence_pct", UNSET)

        _budget_raise_mode = d.pop("budget_raise_mode", UNSET)
        budget_raise_mode: AdsBudgetRaiseMode | Unset
        if isinstance(_budget_raise_mode, Unset):
            budget_raise_mode = UNSET
        else:
            budget_raise_mode = AdsBudgetRaiseMode(_budget_raise_mode)

        _budget_raise_scope = d.pop("budget_raise_scope", UNSET)
        budget_raise_scope: AdsConnectionSettingsUpdateBudgetRaiseScope | Unset
        if isinstance(_budget_raise_scope, Unset):
            budget_raise_scope = UNSET
        else:
            budget_raise_scope = AdsConnectionSettingsUpdateBudgetRaiseScope(_budget_raise_scope)

        budget_raise_built = d.pop("budget_raise_built", UNSET)

        _budget_raise_campaigns = d.pop("budget_raise_campaigns", UNSET)
        budget_raise_campaigns: AdsConnectionSettingsUpdateBudgetRaiseCampaigns | Unset
        if isinstance(_budget_raise_campaigns, Unset):
            budget_raise_campaigns = UNSET
        else:
            budget_raise_campaigns = AdsConnectionSettingsUpdateBudgetRaiseCampaigns.from_dict(_budget_raise_campaigns)

        _pacing_mode = d.pop("pacing_mode", UNSET)
        pacing_mode: AdsPacingMode | Unset
        if isinstance(_pacing_mode, Unset):
            pacing_mode = UNSET
        else:
            pacing_mode = AdsPacingMode(_pacing_mode)

        pacing_deviation_pct = d.pop("pacing_deviation_pct", UNSET)

        def _parse_pacing_target_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        pacing_target_minor = _parse_pacing_target_minor(d.pop("pacing_target_minor", UNSET))

        _pacing_strategy = d.pop("pacing_strategy", UNSET)
        pacing_strategy: AdsPacingStrategy | Unset
        if isinstance(_pacing_strategy, Unset):
            pacing_strategy = UNSET
        else:
            pacing_strategy = AdsPacingStrategy(_pacing_strategy)

        pacing_change_cap_pct = d.pop("pacing_change_cap_pct", UNSET)

        pacing_rollover = d.pop("pacing_rollover", UNSET)

        pacing_pause_over = d.pop("pacing_pause_over", UNSET)

        _pacing_minimums = d.pop("pacing_minimums", UNSET)
        pacing_minimums: AdsConnectionSettingsUpdatePacingMinimums | Unset
        if isinstance(_pacing_minimums, Unset):
            pacing_minimums = UNSET
        else:
            pacing_minimums = AdsConnectionSettingsUpdatePacingMinimums.from_dict(_pacing_minimums)

        def _parse_tidy_paused_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        tidy_paused_days = _parse_tidy_paused_days(d.pop("tidy_paused_days", UNSET))

        def _parse_shield_min_clicks(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        shield_min_clicks = _parse_shield_min_clicks(d.pop("shield_min_clicks", UNSET))

        def _parse_shield_stale_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        shield_stale_days = _parse_shield_stale_days(d.pop("shield_stale_days", UNSET))

        def _parse_shield_waste_min_clicks(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        shield_waste_min_clicks = _parse_shield_waste_min_clicks(d.pop("shield_waste_min_clicks", UNSET))

        _tidy_paused_mode = d.pop("tidy_paused_mode", UNSET)
        tidy_paused_mode: AdsConnectionSettingsUpdateTidyPausedMode | Unset
        if isinstance(_tidy_paused_mode, Unset):
            tidy_paused_mode = UNSET
        else:
            tidy_paused_mode = AdsConnectionSettingsUpdateTidyPausedMode(_tidy_paused_mode)

        def _parse_conversion_lag_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        conversion_lag_days = _parse_conversion_lag_days(d.pop("conversion_lag_days", UNSET))

        cta_words = cast(list[str], d.pop("cta_words", UNSET))

        free_plan_campaigns = cast(list[str], d.pop("free_plan_campaigns", UNSET))

        _offer_profiles = d.pop("offer_profiles", UNSET)
        offer_profiles: AdsConnectionSettingsUpdateOfferProfiles | Unset
        if isinstance(_offer_profiles, Unset):
            offer_profiles = UNSET
        else:
            offer_profiles = AdsConnectionSettingsUpdateOfferProfiles.from_dict(_offer_profiles)

        def _parse_waste_threshold_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        waste_threshold_minor = _parse_waste_threshold_minor(d.pop("waste_threshold_minor", UNSET))

        def _parse_cluster_min_terms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cluster_min_terms = _parse_cluster_min_terms(d.pop("cluster_min_terms", UNSET))

        def _parse_focus_min_conversions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        focus_min_conversions = _parse_focus_min_conversions(d.pop("focus_min_conversions", UNSET))

        excluded_countries = cast(list[str], d.pop("excluded_countries", UNSET))

        _country_waste_mode = d.pop("country_waste_mode", UNSET)
        country_waste_mode: AdsConnectionSettingsUpdateCountryWasteMode | Unset
        if isinstance(_country_waste_mode, Unset):
            country_waste_mode = UNSET
        else:
            country_waste_mode = AdsConnectionSettingsUpdateCountryWasteMode(_country_waste_mode)

        country_cut_on = d.pop("country_cut_on", UNSET)

        country_cut_window_days = d.pop("country_cut_window_days", UNSET)

        def _parse_country_cut_spend_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        country_cut_spend_minor = _parse_country_cut_spend_minor(d.pop("country_cut_spend_minor", UNSET))

        country_cut_share_pct = d.pop("country_cut_share_pct", UNSET)

        country_cut_rate_pct = d.pop("country_cut_rate_pct", UNSET)

        country_cut_keep = cast(list[str], d.pop("country_cut_keep", UNSET))

        _business_type = d.pop("business_type", UNSET)
        business_type: AdsBusinessType | Unset
        if isinstance(_business_type, Unset):
            business_type = UNSET
        else:
            business_type = AdsBusinessType(_business_type)

        _ladder_signals = d.pop("ladder_signals", UNSET)
        ladder_signals: AdsLadderSignals | Unset
        if isinstance(_ladder_signals, Unset):
            ladder_signals = UNSET
        else:
            ladder_signals = AdsLadderSignals.from_dict(_ladder_signals)

        _campaign_ladder = d.pop("campaign_ladder", UNSET)
        campaign_ladder: AdsCampaignLadder | Unset
        if isinstance(_campaign_ladder, Unset):
            campaign_ladder = UNSET
        else:
            campaign_ladder = AdsCampaignLadder.from_dict(_campaign_ladder)

        rsa_tests = d.pop("rsa_tests", UNSET)

        rsa_test_confidence_pct = d.pop("rsa_test_confidence_pct", UNSET)

        rsa_test_min_impressions = d.pop("rsa_test_min_impressions", UNSET)

        rsa_test_min_clicks = d.pop("rsa_test_min_clicks", UNSET)

        rsa_test_min_days = d.pop("rsa_test_min_days", UNSET)

        _rsa_test_metric = d.pop("rsa_test_metric", UNSET)
        rsa_test_metric: AdsConnectionSettingsUpdateRsaTestMetric | Unset
        if isinstance(_rsa_test_metric, Unset):
            rsa_test_metric = UNSET
        else:
            rsa_test_metric = AdsConnectionSettingsUpdateRsaTestMetric(_rsa_test_metric)

        reach_min_searches = d.pop("reach_min_searches", UNSET)

        reach_test_days = d.pop("reach_test_days", UNSET)

        ads_connection_settings_update = cls(
            label=label,
            status=status,
            modes=modes,
            daily_ceiling_minor=daily_ceiling_minor,
            monthly_ceiling_minor=monthly_ceiling_minor,
            ceiling_currency=ceiling_currency,
            hold_until_sale=hold_until_sale,
            roas_target_pct=roas_target_pct,
            markets=markets,
            competitor_automation=competitor_automation,
            collision_mode=collision_mode,
            auto_new_countries=auto_new_countries,
            new_country_max_per_month=new_country_max_per_month,
            new_country_budget_minor=new_country_budget_minor,
            new_country_min_conversions=new_country_min_conversions,
            new_country_min_clicks=new_country_min_clicks,
            auto_cap_raise=auto_cap_raise,
            auto_bid_switch=auto_bid_switch,
            auto_push_tests=auto_push_tests,
            push_test_max_running=push_test_max_running,
            push_test_confidence_pct=push_test_confidence_pct,
            budget_raise_mode=budget_raise_mode,
            budget_raise_scope=budget_raise_scope,
            budget_raise_built=budget_raise_built,
            budget_raise_campaigns=budget_raise_campaigns,
            pacing_mode=pacing_mode,
            pacing_deviation_pct=pacing_deviation_pct,
            pacing_target_minor=pacing_target_minor,
            pacing_strategy=pacing_strategy,
            pacing_change_cap_pct=pacing_change_cap_pct,
            pacing_rollover=pacing_rollover,
            pacing_pause_over=pacing_pause_over,
            pacing_minimums=pacing_minimums,
            tidy_paused_days=tidy_paused_days,
            shield_min_clicks=shield_min_clicks,
            shield_stale_days=shield_stale_days,
            shield_waste_min_clicks=shield_waste_min_clicks,
            tidy_paused_mode=tidy_paused_mode,
            conversion_lag_days=conversion_lag_days,
            cta_words=cta_words,
            free_plan_campaigns=free_plan_campaigns,
            offer_profiles=offer_profiles,
            waste_threshold_minor=waste_threshold_minor,
            cluster_min_terms=cluster_min_terms,
            focus_min_conversions=focus_min_conversions,
            excluded_countries=excluded_countries,
            country_waste_mode=country_waste_mode,
            country_cut_on=country_cut_on,
            country_cut_window_days=country_cut_window_days,
            country_cut_spend_minor=country_cut_spend_minor,
            country_cut_share_pct=country_cut_share_pct,
            country_cut_rate_pct=country_cut_rate_pct,
            country_cut_keep=country_cut_keep,
            business_type=business_type,
            ladder_signals=ladder_signals,
            campaign_ladder=campaign_ladder,
            rsa_tests=rsa_tests,
            rsa_test_confidence_pct=rsa_test_confidence_pct,
            rsa_test_min_impressions=rsa_test_min_impressions,
            rsa_test_min_clicks=rsa_test_min_clicks,
            rsa_test_min_days=rsa_test_min_days,
            rsa_test_metric=rsa_test_metric,
            reach_min_searches=reach_min_searches,
            reach_test_days=reach_test_days,
        )

        ads_connection_settings_update.additional_properties = d
        return ads_connection_settings_update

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
