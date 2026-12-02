from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_account_connection_budget_raise_scope import AdsAccountConnectionBudgetRaiseScope
from ..models.ads_account_connection_collision_mode import AdsAccountConnectionCollisionMode
from ..models.ads_account_connection_country_waste_mode import AdsAccountConnectionCountryWasteMode
from ..models.ads_account_connection_meta_scopes_item import AdsAccountConnectionMetaScopesItem
from ..models.ads_account_connection_rsa_test_metric import AdsAccountConnectionRsaTestMetric
from ..models.ads_account_connection_status import AdsAccountConnectionStatus
from ..models.ads_account_connection_tidy_paused_mode import AdsAccountConnectionTidyPausedMode
from ..models.ads_budget_raise_mode import AdsBudgetRaiseMode
from ..models.ads_business_type import AdsBusinessType
from ..models.ads_pacing_mode import AdsPacingMode
from ..models.ads_pacing_strategy import AdsPacingStrategy
from ..models.ads_platform import AdsPlatform
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_account_connection_budget_raise_campaigns import AdsAccountConnectionBudgetRaiseCampaigns
    from ..models.ads_account_connection_linkedin_write_type_0 import AdsAccountConnectionLinkedinWriteType0
    from ..models.ads_account_connection_offer_profiles import AdsAccountConnectionOfferProfiles
    from ..models.ads_account_connection_pacing_minimums import AdsAccountConnectionPacingMinimums
    from ..models.ads_account_connection_pinterest_write_type_0 import AdsAccountConnectionPinterestWriteType0
    from ..models.ads_account_connection_shield_recommended import AdsAccountConnectionShieldRecommended
    from ..models.ads_account_connection_vendor_grants import AdsAccountConnectionVendorGrants
    from ..models.ads_build_market import AdsBuildMarket
    from ..models.ads_campaign_ladder import AdsCampaignLadder
    from ..models.ads_country_cut_recommended import AdsCountryCutRecommended
    from ..models.ads_ladder_signals import AdsLadderSignals
    from ..models.ads_modes import AdsModes
    from ..models.ads_reach_settings import AdsReachSettings
    from ..models.ads_rsa_test_settings import AdsRsaTestSettings


T = TypeVar("T", bound="AdsAccountConnection")


@_attrs_define
class AdsAccountConnection:
    """One of the organisation's connected ad accounts. The token is never served.

    Attributes:
        rsa_tests (bool): RSATEST (za-197) — RSA A/B tests in the daily audit: the two ads of an ad group rotate evenly,
            a winner is called only at `rsa_test_confidence_pct` with the minimum data, and the loser is replaced through
            the `ads` mode and the za-171 ad-quality gate. Recommended on.
        rsa_test_confidence_pct (int): RSATEST (za-197) — the confidence a winner needs (p below 1 - this/100).
            Recommended 95.
        rsa_test_min_impressions (int): RSATEST (za-197) — impressions EACH variant needs before any verdict.
            Recommended 1000.
        rsa_test_min_clicks (int): RSATEST (za-197) — clicks EACH variant needs before any verdict. Recommended 50.
        rsa_test_min_days (int): RSATEST (za-197) — days measured (from the day rotation is even) before any verdict.
            Recommended 14.
        rsa_test_metric (AdsAccountConnectionRsaTestMetric): RSATEST (za-197) — clicks per impression, or conversions
            per impression. Recommended `ctr`.
        rsa_test_recommended (AdsRsaTestSettings): RSATEST (za-197) — a connection's RSA A/B test settings (stored, or
            the Recommended).
        reach_min_searches (int): za-86 (PARITY86) — the measured monthly searches a phrase needs before it broadens a
            campaign that cannot enter the auction (added as a PHRASE keyword through the `keywords` mode). Recommended 10.
        reach_test_days (int): za-86 (PARITY86) — days of the reach test after a broadening; still no impression at the
            end → paused (Automatic `pauses`) or offered as one click (Ask me first). Recommended 14.
        reach_recommended (AdsReachSettings): za-86 (PARITY86) — a connection's reach settings for campaigns that cannot
            enter the auction (stored, or the Recommended).
        waste_threshold_minor (int | None): WASTEFIX r3 (za-79, owner 2026-10-30 "they should be able to edit all things
            like this with their own values and we honour it") — the spend, in minor units of the account currency, after
            which a search that never converted counts as waste (blocked or suggested). null = the recommended value, what
            one conversion costs on this account (`AdsAutopilot.own_values.waste_threshold_recommended_minor`), the default.
        cluster_min_terms (int | None): WASTEFIX r3 (za-79) — how many small searches that never converted must share a
            word before that word is blocked as a cluster negative. null = the recommended 5, the default.
        focus_min_conversions (int | None): ADSFOCUS-GUARD (za-258) — the conversions the account's enabled primary
            actions must record in 30 days before a Google campaign bidding for clicks is moved to Maximise conversions with
            no target. null = the recommended 15, the default.
        conversion_lag_days (int | None): PARITY-B (za-93) — the customer's own trial or sales window in days: a sales
            verdict waits for trials and leads still inside it (counted pending, never "no sale"). null = sales are judged
            at once, the default.
        cta_words (list[str]): PARITY-B (za-92) — the words a landing-page button must say ("Book a call"); an ad whose
            page has no button saying any of them is an `lp_cta_wrong` finding. [] = not checked, the default.
        free_plan_campaigns (list[str]): za-251 (NEGPLAN): the Google campaign ids whose product has a free plan or free
            listing — the customer's tickbox. Those campaigns get no "free" starter negatives and a "free" search there is
            not a waste class (judged on its spend like any other). [] = none, the default: "free" searches are blocked
            everywhere.
        offer_profiles (AdsAccountConnectionOfferProfiles): OFFERFIT (docs/1006.d/features/za-261-offerfit.md): per
            Google campaign id, what the campaign sells. `auto` is the profile the daily audit read from its ads, keywords
            and landing pages (null until the first audit); `edit` is the customer's own words, which win when present.
            Every search and own keyword is judged against the profile in force: a search judged off it is blocked EXACT
            from its first click, an off-offer keyword, a tighter match type and a PHRASE negative are one-click proposals.
        excluded_countries (list[str]): ZWASTE1 (za-175): countries this account never serves (ISO 3166-1 alpha-2). Each
            day every enabled campaign that does not already exclude one gets it as a negative location, through the
            `negatives` mode (approve-first unless Automatic).
        country_waste_mode (AdsAccountConnectionCountryWasteMode): ZWASTE1 (za-175 / za-176): countries that spent with
            no FIRST-PARTY outcome (an activation, a real install, a real domain live, a sale — never a platform sign-up or
            trial) over 60 days, while expected to have brought at least 2 at the account's own rate. `suggest` (the
            default) queues the exclusion for approval; `auto` makes it inside the `negatives` mode (a country in `markets`
            still waits for a person); `off` does not look. An account whose deeper signals recorded nothing is never
            judged.
        country_cut_on (bool): COUNTRYCUT (owner 2026-10-30, docs/1006 §COUNTRYCUT) — on by default. Inside an enabled
            campaign that serves several countries, a country with no sale is excluded from THAT campaign when, over
            `country_cut_window_days`, it spent at least `country_cut_spend_minor`, or it took more than
            `country_cut_share_pct` of the campaign's spend while converting below `country_cut_rate_pct` of the campaign's
            rate — once its clicks are enough to judge it. Applied on Automatic `negatives`, queued otherwise; every cut has
            the one-click Undo. Never the campaign's only target, never a pinned (`country_cut_keep`) country.
        country_cut_window_days (int): The customer's window; recommended 14.
        country_cut_spend_minor (int | None): Spend with no sale that cuts a country, in account-currency minor units.
            null = the recommended £25 converted at today's stored rate (`country_cut_recommended`).
        country_cut_share_pct (int): Share of the campaign's spend; recommended 30.
        country_cut_rate_pct (int): A country's conversion rate as a percentage of its campaign's; recommended 50
            (half).
        country_cut_keep (list[str]): Pinned countries (ISO 3166-1 alpha-2) — never cut.
        country_cut_recommended (AdsCountryCutRecommended): COUNTRYCUT — our recommended values, in the connection's
            currency.
        business_type (AdsBusinessType): BUILDL2 (za-153) — the kind of business the account sells for; it decides which
            conversion action is each signal-ladder stage's signal by default (by Google's conversion-action category) and
            how long the truth (stage 3) takes to arrive. `""` = not chosen (every category is read). Changes what is
            measured, never what is written.
        ladder_signals (AdsLadderSignals): BUILDL2 (za-153) — the customer's own choice of signal per stage: `"1"`
            (sign-up / lead), `"2"` (activation / qualified), `"3"` (paid) → conversion action resource names
            (`customers/<id>/conversionActions/<id>`), at most 50 each, an action on one stage only; a stage left out
            follows the business type. `422 badLadderSetting` otherwise.
        campaign_ladder (AdsCampaignLadder): BUILDL3 (gap a) — one account can sell two kinds of thing (hosting judged
            on a real domain going live, plugins on installs), so a campaign can carry its own `business_type` and/or
            `signals` (the `AdsLadderSignals` shape); the account's choice fills whatever it does not set, and a campaign
            not listed follows the account. Keyed by the network's campaign id (digits), at most 500; an empty entry is
            dropped. `422 badLadderSetting` otherwise.
        pacing_mode (AdsPacingMode): za-N17 — when the month-end spend forecast drifts beyond `pacing_deviation_pct`
            from the target: `auto` corrects the daily budgets by itself (at most `pacing_change_cap_pct`, default 30%, a
            step, once a week per budget, inside the spend ceiling, with the 30-day Undo; needs autopilot, Starter and
            above), `suggest` (the default) queues the correction for approval, `off` only warns.
        pacing_deviation_pct (int): za-N17: how far (percent) the month-end spend forecast may drift from the target
            before it is a warning (default 10).
        pacing_target_minor (int | None): za-N17: the month's spend target in minor units of the account's currency;
            null = what the enabled daily budgets plan for the month, never above the monthly ceiling.
        pacing_strategy (AdsPacingStrategy): za-199 (BUDGETMV1) — how the month's money is spread over its days: `even`
            (the same each day), `day_of_week` (the account's own weekday pattern over the last 28 days; the forecast runs
            on it too), `front_loaded` (each day weighted by the days left, the 1st heaviest). The correction scales the
            budgets to today's share of what is left.
        pacing_change_cap_pct (int): za-199 — the most one pacing run changes a budget, percent (default 30).
        pacing_rollover (bool): za-199 — carry last month's unspent spend target into this month (an explicit
            `pacing_target_minor` only, never chained, never past the monthly ceiling).
        pacing_pause_over (bool): za-199 — once the month has spent its monthly ceiling, pause the campaigns that spend
            (through the `pauses` mode, with Undo) and resume them on the 1st. Off by default: under the ceiling the budgets
            are trimmed and the account is never paused.
        pacing_minimums (AdsAccountConnectionPacingMinimums): za-199 — Google campaign id → minimum daily budget in
            minor units; a pacing cut never takes the campaign under it.
        tidy_paused_days (int | None): ADMGMT1 "Tidy paused ads after N days": an ad paused this many days (counted from
            the day Zinn® Ads first saw it paused) is deleted, keeping its snapshot and Rebuild. null = off, the default for
            every account.
        shield_min_clicks (int | None): IPROTATE (za-59): suspected clicks from one address before the click shield
            proposes excluding it. null = our recommended value (`shield_recommended`).
        shield_stale_days (int | None): An exclusion whose source cost money within this many days is never rotated out
            at Google's 500-per-campaign cap. null = recommended.
        shield_waste_min_clicks (int | None): Clicks with cost and no conversion (30 days) before a placement or
            audience segment is proposed for exclusion. null = recommended.
        shield_recommended (AdsAccountConnectionShieldRecommended): Our recommended value of each shield threshold
            (shown as "Recommended").
        tidy_paused_mode (AdsAccountConnectionTidyPausedMode): `suggest` (the default) queues each delete for approval;
            `auto` deletes it inside the `ads` mode (`off` still wins; a plan without autopilot queues it instead).
        auto_bid_switch (bool): LADDERFIX (owner 2026-11-03): "Let Zinn® Ads switch bidding automatically when there's
            enough data". Default `false`: a move onto Maximise conversions, target CPA, Maximise conversion value or target
            ROAS needs at least 15 of the campaign's OWN primary conversions in 30 days (with values for a value strategy)
            and then waits as a pending `bids` change for a person; `true` lets the ladder send it itself (inside the `bids`
            mode and the plan's autopilot). Never a switch without the data either way.
        auto_cap_raise (bool): AUTO3 (za-141, owner 2026-10-21: "Auto ON by default"): a converting campaign losing
            auctions on price gets its CPC cap raised by itself (+20%, once a week, at most twice the cap it started at,
            never while the month is projected at or over the spend ceiling, with its 30-day Undo) — the one exception to
            approve-first. `bids` set to `off` still wins; a plan without autopilot queues it for approval instead.
        auto_push_tests (bool): za-110 (docs/1006 §69a, default on): the autopilot's push tests. A campaign on its own
            budget that loses at least 20% of its searches to budget (14 days, at least 30 clicks) gets a dated budget test:
            +25% for 14 days, judged on the end day (keep, revert or 7 more days). It follows the `budgets` mode: approve-
            first queues it for a person, `auto` starts it (unless "hold until a sale" or the ROAS target holds it), `off`
            writes nothing. A campaign is not tested again within 90 days of its last test.
        push_test_max_running (int): Push tests waiting or running at once on the account (default 2).
        push_test_confidence_pct (int): PUSHTESTS (za-16, docs/1006 §82) — the confidence a budget test's result needs:
            a test is called worse only when its results per click moved with p below 1 - this/100. Recommended 90
            (`push_test_confidence_recommended`).
        push_test_confidence_recommended (int): PUSHTESTS (za-16) — the Recommended `push_test_confidence_pct` ("Reset
            to recommended").
        budget_raise_mode (AdsBudgetRaiseMode): za-144 — a converting campaign held back by its budget (≥50% of
            impressions lost to budget at a cost per conversion at or below the account's, 7 days): `auto` raises it +25% by
            itself, `suggest` (the default) queues the raise for approval, `off` only flags it (za-142). Never a budget
            changed in the last 7 days; the spend ceiling always wins.
        budget_raise_scope (AdsAccountConnectionBudgetRaiseScope): za-144: `all` — `budget_raise_mode` for every
            campaign; `campaigns` — only the campaigns in `budget_raise_campaigns`, each with its own mode (the rest are
            flagged).
        budget_raise_campaigns (AdsAccountConnectionBudgetRaiseCampaigns): Google campaign id → its budget-raise mode
            (used when the scope is `campaigns`).
        budget_raise_built (bool): za-111 (default on): a campaign Zinn® Ads built for this account (an applied, not
            undone, campaign create) is raised by itself while the autopilot is on; the account's own campaigns keep
            `budget_raise_mode`. An explicit per-campaign choice, `off`, the spend ceiling, good standing, the geo hold-out
            and the 7-day guard still win. Counted from the moment it was turned on — no older flag is raised by it.
        warm_start_until (datetime.datetime | None): za-264: the end of a NEW Google connection's learning period (14
            days from connect; `null` for an account connected before za-264, or one whose learning was ended). Until then
            an automatic bid, budget, pause or keyword change is proposed for a person instead of sent (a person's approval
            still sends it); a guarded automatic negative still applies by itself (owner rule); and no bid-strategy switch
            is proposed or sent by itself. End it early with `endAdsWarmStart`.
        hold_until_sale (bool): "Hold until a sale" (default on): the autopilot never raises a budget by itself while
            the account had no conversion in the last 30 days; the raise waits for approval.
        roas_target_pct (int | None): The 30-day return (conversion value per unit of spend, as a percentage: 400 =
            4.0x) the autopilot needs before it raises a budget by itself; null = no target.
        markets (list[AdsBuildMarket]): Where new campaigns may run; empty = no limit. Launch skips the rest.
        competitor_automation (bool): Competitor campaigns are launched only while this is on AND the plan includes
            competitor groups (Pro and above).
        collision_mode (AdsAccountConnectionCollisionMode): za-70: what happens to a negative keyword or keyword the
            collision simulator says would block this account's own keywords or the searches that bring results. `approve`
            (default): never sent by itself — it waits for a person with the collisions shown
            (`AdsChange.summary.collision`). `refuse`: never sent, whoever asked (`error` `collides`). Every such change is
            replayed either way.
        auto_new_countries (bool): AUTO1 (za-105): when a country brings enough conversions cheaply inside campaigns
            that are not its own, propose it a campaign of its own (excluded from its parents in the same change). Goes
            through the `campaigns` mode — approve-first by default.
        new_country_max_per_month (int): At most this many new-country campaigns proposed (or made) per calendar month.
        new_country_budget_minor (int | None): Starting daily budget in minor units of the account currency; null = five
            whole units, raised to the country's measured spend before the split.
        new_country_min_conversions (int): The trigger — conversions the country brought in 30 days.
        new_country_min_clicks (int): The trigger — clicks those conversions came from (30 days).
        id (UUID):
        org_id (UUID):
        platform (AdsPlatform): An advertising platform (docs/1006 §4.1).
        external_id (str):
        login_external_id (str): The manager account it is reached through.
        label (str):
        status (AdsAccountConnectionStatus):
        modes (AdsModes): The mode per action class. A class the account never set reads `approve`, except `negatives`,
            which reads `auto`: the audit blocks clear waste (searches that spent the money of a sale or the account's
            clicks with no conversion, off-intent consumer searches and wasteful clusters whose negatives pass the collision
            guard) by itself, each with its 30-day Undo (owner 2026-10-30, WASTEFIX, docs/1006 §36.10a). A stored mode is
            kept.
        daily_ceiling_minor (int | None):
        monthly_ceiling_minor (int | None):
        ceiling_currency (str):
        account_currency (str): The ad account's own ISO 4217 currency.
        datamanager_granted (bool): DMAPI2: this connection's conversions can be uploaded through the Data Manager API —
            the Google sign-in its token came from granted the `auth/datamanager` scope, or (za-238) it is the platform's
            own Google account, whose uploads run on the platform credential rather than a sign-in. Always false for
            Microsoft, Meta and X connections.
        uploads_need_reconnect (bool): DMAPI2: show "reconnect to enable conversion uploads" — a live Google connection
            whose grant lacks `auth/datamanager` while Connect asks for that scope. Signing in again and picking the same
            account replaces its token.
        needs_reconnect (bool): ADSUI1 (za-243): the connection DROPPED — its latest finished read with its own token
            (the daily audit; for Meta the campaigns read) failed because the customer's credential was revoked or expired,
            or the token is gone or refused at refresh. Only a new sign-in fixes it: signing in again and picking the same
            account replaces its token (settings and history stay). Clears by itself on the next successful read.
        grant_ref (str): ADSUI1 (za-246): the sign-in (OAuth grant) this connection's token came from. Accounts picked
            from one sign-in share it, so the dashboard groups accounts by network, then by sign-in. Empty for the house
            connection.
        pending_changes (int):
        created_at (datetime.datetime):
        disconnected_at (datetime.datetime | None):
        meta_scopes (list[AdsAccountConnectionMetaScopesItem] | Unset): METABUILD: the extended Meta permissions this
            connection's sign-in granted, each checked on its own (`ads_read` is always granted on a connection). Empty for
            every other network and for a Meta sign-in made before they were asked for.
        meta_needs_reconnect (bool | Unset): METABUILD: show "Reconnect Meta Ads" — a live Meta connection lacking one
            of the extended permissions while Connect asks for them (`ZINN_ADS_META_EXTENDED_SCOPES`). Signing in again and
            picking the same account replaces its token and its permissions.
        vendor_grants (AdsAccountConnectionVendorGrants | Unset): TTFULL: what this connection's grant may do, MEASURED
            from the network's own answers (never typed). TikTok keys: `writes` (campaign, ad group, ad and negative keyword
            changes), `audiences` (audience exclusions), `diagnosis` (TikTok's own ad group diagnosis). A key that is absent
            was never measured (the daily audit measures it); `false` means the network refused it for this grant. Empty for
            a network that does not measure its grant.
        grants_missing (list[str] | Unset): TTFULL: the `vendor_grants` keys the network refused for this grant. Non-
            empty: show "Reconnect" — signing in again and picking the same account replaces the token, and TikTok grants
            every permission the Zinn® Ads app now holds.
        linkedin_write (AdsAccountConnectionLinkedinWriteType0 | None | Unset): LIFULL: on a LinkedIn connection,
            whether its sign-in granted `rw_ads` (LinkedIn's own answer on the grant, never a typed flag), so an approved
            change can be sent; `null` on every other network. `needs_reconnect` true = a read-only grant: show the LinkedIn
            Reconnect prompt so approved changes can be sent. LinkedIn's Standard Tier (granted 2026-11-27) allows changes
            on every ad account; a change LinkedIn still refuses (the member lacks an editing role) fails with
            `linkedinWriteNotAllowed` on the change itself.
        pinterest_write (AdsAccountConnectionPinterestWriteType0 | None | Unset): PINFULL: on a Pinterest connection,
            whether its sign-in granted `ads:write` (read from Pinterest's own token answer, never typed) so approved
            changes can be sent, and whether the card offers "Reconnect Pinterest Ads" to add it. On Trial access Pinterest
            lets only the app creator's own account grant it. `null` for every other network.
    """

    rsa_tests: bool
    rsa_test_confidence_pct: int
    rsa_test_min_impressions: int
    rsa_test_min_clicks: int
    rsa_test_min_days: int
    rsa_test_metric: AdsAccountConnectionRsaTestMetric
    rsa_test_recommended: AdsRsaTestSettings
    reach_min_searches: int
    reach_test_days: int
    reach_recommended: AdsReachSettings
    waste_threshold_minor: int | None
    cluster_min_terms: int | None
    focus_min_conversions: int | None
    conversion_lag_days: int | None
    cta_words: list[str]
    free_plan_campaigns: list[str]
    offer_profiles: AdsAccountConnectionOfferProfiles
    excluded_countries: list[str]
    country_waste_mode: AdsAccountConnectionCountryWasteMode
    country_cut_on: bool
    country_cut_window_days: int
    country_cut_spend_minor: int | None
    country_cut_share_pct: int
    country_cut_rate_pct: int
    country_cut_keep: list[str]
    country_cut_recommended: AdsCountryCutRecommended
    business_type: AdsBusinessType
    ladder_signals: AdsLadderSignals
    campaign_ladder: AdsCampaignLadder
    pacing_mode: AdsPacingMode
    pacing_deviation_pct: int
    pacing_target_minor: int | None
    pacing_strategy: AdsPacingStrategy
    pacing_change_cap_pct: int
    pacing_rollover: bool
    pacing_pause_over: bool
    pacing_minimums: AdsAccountConnectionPacingMinimums
    tidy_paused_days: int | None
    shield_min_clicks: int | None
    shield_stale_days: int | None
    shield_waste_min_clicks: int | None
    shield_recommended: AdsAccountConnectionShieldRecommended
    tidy_paused_mode: AdsAccountConnectionTidyPausedMode
    auto_bid_switch: bool
    auto_cap_raise: bool
    auto_push_tests: bool
    push_test_max_running: int
    push_test_confidence_pct: int
    push_test_confidence_recommended: int
    budget_raise_mode: AdsBudgetRaiseMode
    budget_raise_scope: AdsAccountConnectionBudgetRaiseScope
    budget_raise_campaigns: AdsAccountConnectionBudgetRaiseCampaigns
    budget_raise_built: bool
    warm_start_until: datetime.datetime | None
    hold_until_sale: bool
    roas_target_pct: int | None
    markets: list[AdsBuildMarket]
    competitor_automation: bool
    collision_mode: AdsAccountConnectionCollisionMode
    auto_new_countries: bool
    new_country_max_per_month: int
    new_country_budget_minor: int | None
    new_country_min_conversions: int
    new_country_min_clicks: int
    id: UUID
    org_id: UUID
    platform: AdsPlatform
    external_id: str
    login_external_id: str
    label: str
    status: AdsAccountConnectionStatus
    modes: AdsModes
    daily_ceiling_minor: int | None
    monthly_ceiling_minor: int | None
    ceiling_currency: str
    account_currency: str
    datamanager_granted: bool
    uploads_need_reconnect: bool
    needs_reconnect: bool
    grant_ref: str
    pending_changes: int
    created_at: datetime.datetime
    disconnected_at: datetime.datetime | None
    meta_scopes: list[AdsAccountConnectionMetaScopesItem] | Unset = UNSET
    meta_needs_reconnect: bool | Unset = UNSET
    vendor_grants: AdsAccountConnectionVendorGrants | Unset = UNSET
    grants_missing: list[str] | Unset = UNSET
    linkedin_write: AdsAccountConnectionLinkedinWriteType0 | None | Unset = UNSET
    pinterest_write: AdsAccountConnectionPinterestWriteType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_account_connection_linkedin_write_type_0 import AdsAccountConnectionLinkedinWriteType0  # noqa: PLC0415
        from ..models.ads_account_connection_pinterest_write_type_0 import AdsAccountConnectionPinterestWriteType0  # noqa: PLC0415

        rsa_tests = self.rsa_tests

        rsa_test_confidence_pct = self.rsa_test_confidence_pct

        rsa_test_min_impressions = self.rsa_test_min_impressions

        rsa_test_min_clicks = self.rsa_test_min_clicks

        rsa_test_min_days = self.rsa_test_min_days

        rsa_test_metric = self.rsa_test_metric.value

        rsa_test_recommended = self.rsa_test_recommended.to_dict()

        reach_min_searches = self.reach_min_searches

        reach_test_days = self.reach_test_days

        reach_recommended = self.reach_recommended.to_dict()

        waste_threshold_minor: int | None
        waste_threshold_minor = self.waste_threshold_minor

        cluster_min_terms: int | None
        cluster_min_terms = self.cluster_min_terms

        focus_min_conversions: int | None
        focus_min_conversions = self.focus_min_conversions

        conversion_lag_days: int | None
        conversion_lag_days = self.conversion_lag_days

        cta_words = self.cta_words

        free_plan_campaigns = self.free_plan_campaigns

        offer_profiles = self.offer_profiles.to_dict()

        excluded_countries = self.excluded_countries

        country_waste_mode = self.country_waste_mode.value

        country_cut_on = self.country_cut_on

        country_cut_window_days = self.country_cut_window_days

        country_cut_spend_minor: int | None
        country_cut_spend_minor = self.country_cut_spend_minor

        country_cut_share_pct = self.country_cut_share_pct

        country_cut_rate_pct = self.country_cut_rate_pct

        country_cut_keep = self.country_cut_keep

        country_cut_recommended = self.country_cut_recommended.to_dict()

        business_type = self.business_type.value

        ladder_signals = self.ladder_signals.to_dict()

        campaign_ladder = self.campaign_ladder.to_dict()

        pacing_mode = self.pacing_mode.value

        pacing_deviation_pct = self.pacing_deviation_pct

        pacing_target_minor: int | None
        pacing_target_minor = self.pacing_target_minor

        pacing_strategy = self.pacing_strategy.value

        pacing_change_cap_pct = self.pacing_change_cap_pct

        pacing_rollover = self.pacing_rollover

        pacing_pause_over = self.pacing_pause_over

        pacing_minimums = self.pacing_minimums.to_dict()

        tidy_paused_days: int | None
        tidy_paused_days = self.tidy_paused_days

        shield_min_clicks: int | None
        shield_min_clicks = self.shield_min_clicks

        shield_stale_days: int | None
        shield_stale_days = self.shield_stale_days

        shield_waste_min_clicks: int | None
        shield_waste_min_clicks = self.shield_waste_min_clicks

        shield_recommended = self.shield_recommended.to_dict()

        tidy_paused_mode = self.tidy_paused_mode.value

        auto_bid_switch = self.auto_bid_switch

        auto_cap_raise = self.auto_cap_raise

        auto_push_tests = self.auto_push_tests

        push_test_max_running = self.push_test_max_running

        push_test_confidence_pct = self.push_test_confidence_pct

        push_test_confidence_recommended = self.push_test_confidence_recommended

        budget_raise_mode = self.budget_raise_mode.value

        budget_raise_scope = self.budget_raise_scope.value

        budget_raise_campaigns = self.budget_raise_campaigns.to_dict()

        budget_raise_built = self.budget_raise_built

        warm_start_until: None | str
        if isinstance(self.warm_start_until, datetime.datetime):
            warm_start_until = self.warm_start_until.isoformat()
        else:
            warm_start_until = self.warm_start_until

        hold_until_sale = self.hold_until_sale

        roas_target_pct: int | None
        roas_target_pct = self.roas_target_pct

        markets = []
        for markets_item_data in self.markets:
            markets_item = markets_item_data.to_dict()
            markets.append(markets_item)

        competitor_automation = self.competitor_automation

        collision_mode = self.collision_mode.value

        auto_new_countries = self.auto_new_countries

        new_country_max_per_month = self.new_country_max_per_month

        new_country_budget_minor: int | None
        new_country_budget_minor = self.new_country_budget_minor

        new_country_min_conversions = self.new_country_min_conversions

        new_country_min_clicks = self.new_country_min_clicks

        id = str(self.id)

        org_id = str(self.org_id)

        platform = self.platform.value

        external_id = self.external_id

        login_external_id = self.login_external_id

        label = self.label

        status = self.status.value

        modes = self.modes.to_dict()

        daily_ceiling_minor: int | None
        daily_ceiling_minor = self.daily_ceiling_minor

        monthly_ceiling_minor: int | None
        monthly_ceiling_minor = self.monthly_ceiling_minor

        ceiling_currency = self.ceiling_currency

        account_currency = self.account_currency

        datamanager_granted = self.datamanager_granted

        uploads_need_reconnect = self.uploads_need_reconnect

        needs_reconnect = self.needs_reconnect

        grant_ref = self.grant_ref

        pending_changes = self.pending_changes

        created_at = self.created_at.isoformat()

        disconnected_at: None | str
        if isinstance(self.disconnected_at, datetime.datetime):
            disconnected_at = self.disconnected_at.isoformat()
        else:
            disconnected_at = self.disconnected_at

        meta_scopes: list[str] | Unset = UNSET
        if not isinstance(self.meta_scopes, Unset):
            meta_scopes = []
            for meta_scopes_item_data in self.meta_scopes:
                meta_scopes_item = meta_scopes_item_data.value
                meta_scopes.append(meta_scopes_item)

        meta_needs_reconnect = self.meta_needs_reconnect

        vendor_grants: dict[str, Any] | Unset = UNSET
        if not isinstance(self.vendor_grants, Unset):
            vendor_grants = self.vendor_grants.to_dict()

        grants_missing: list[str] | Unset = UNSET
        if not isinstance(self.grants_missing, Unset):
            grants_missing = self.grants_missing

        linkedin_write: dict[str, Any] | None | Unset
        if isinstance(self.linkedin_write, Unset):
            linkedin_write = UNSET
        elif isinstance(self.linkedin_write, AdsAccountConnectionLinkedinWriteType0):
            linkedin_write = self.linkedin_write.to_dict()
        else:
            linkedin_write = self.linkedin_write

        pinterest_write: dict[str, Any] | None | Unset
        if isinstance(self.pinterest_write, Unset):
            pinterest_write = UNSET
        elif isinstance(self.pinterest_write, AdsAccountConnectionPinterestWriteType0):
            pinterest_write = self.pinterest_write.to_dict()
        else:
            pinterest_write = self.pinterest_write

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rsa_tests": rsa_tests,
                "rsa_test_confidence_pct": rsa_test_confidence_pct,
                "rsa_test_min_impressions": rsa_test_min_impressions,
                "rsa_test_min_clicks": rsa_test_min_clicks,
                "rsa_test_min_days": rsa_test_min_days,
                "rsa_test_metric": rsa_test_metric,
                "rsa_test_recommended": rsa_test_recommended,
                "reach_min_searches": reach_min_searches,
                "reach_test_days": reach_test_days,
                "reach_recommended": reach_recommended,
                "waste_threshold_minor": waste_threshold_minor,
                "cluster_min_terms": cluster_min_terms,
                "focus_min_conversions": focus_min_conversions,
                "conversion_lag_days": conversion_lag_days,
                "cta_words": cta_words,
                "free_plan_campaigns": free_plan_campaigns,
                "offer_profiles": offer_profiles,
                "excluded_countries": excluded_countries,
                "country_waste_mode": country_waste_mode,
                "country_cut_on": country_cut_on,
                "country_cut_window_days": country_cut_window_days,
                "country_cut_spend_minor": country_cut_spend_minor,
                "country_cut_share_pct": country_cut_share_pct,
                "country_cut_rate_pct": country_cut_rate_pct,
                "country_cut_keep": country_cut_keep,
                "country_cut_recommended": country_cut_recommended,
                "business_type": business_type,
                "ladder_signals": ladder_signals,
                "campaign_ladder": campaign_ladder,
                "pacing_mode": pacing_mode,
                "pacing_deviation_pct": pacing_deviation_pct,
                "pacing_target_minor": pacing_target_minor,
                "pacing_strategy": pacing_strategy,
                "pacing_change_cap_pct": pacing_change_cap_pct,
                "pacing_rollover": pacing_rollover,
                "pacing_pause_over": pacing_pause_over,
                "pacing_minimums": pacing_minimums,
                "tidy_paused_days": tidy_paused_days,
                "shield_min_clicks": shield_min_clicks,
                "shield_stale_days": shield_stale_days,
                "shield_waste_min_clicks": shield_waste_min_clicks,
                "shield_recommended": shield_recommended,
                "tidy_paused_mode": tidy_paused_mode,
                "auto_bid_switch": auto_bid_switch,
                "auto_cap_raise": auto_cap_raise,
                "auto_push_tests": auto_push_tests,
                "push_test_max_running": push_test_max_running,
                "push_test_confidence_pct": push_test_confidence_pct,
                "push_test_confidence_recommended": push_test_confidence_recommended,
                "budget_raise_mode": budget_raise_mode,
                "budget_raise_scope": budget_raise_scope,
                "budget_raise_campaigns": budget_raise_campaigns,
                "budget_raise_built": budget_raise_built,
                "warm_start_until": warm_start_until,
                "hold_until_sale": hold_until_sale,
                "roas_target_pct": roas_target_pct,
                "markets": markets,
                "competitor_automation": competitor_automation,
                "collision_mode": collision_mode,
                "auto_new_countries": auto_new_countries,
                "new_country_max_per_month": new_country_max_per_month,
                "new_country_budget_minor": new_country_budget_minor,
                "new_country_min_conversions": new_country_min_conversions,
                "new_country_min_clicks": new_country_min_clicks,
                "id": id,
                "org_id": org_id,
                "platform": platform,
                "external_id": external_id,
                "login_external_id": login_external_id,
                "label": label,
                "status": status,
                "modes": modes,
                "daily_ceiling_minor": daily_ceiling_minor,
                "monthly_ceiling_minor": monthly_ceiling_minor,
                "ceiling_currency": ceiling_currency,
                "account_currency": account_currency,
                "datamanager_granted": datamanager_granted,
                "uploads_need_reconnect": uploads_need_reconnect,
                "needs_reconnect": needs_reconnect,
                "grant_ref": grant_ref,
                "pending_changes": pending_changes,
                "created_at": created_at,
                "disconnected_at": disconnected_at,
            }
        )
        if meta_scopes is not UNSET:
            field_dict["meta_scopes"] = meta_scopes
        if meta_needs_reconnect is not UNSET:
            field_dict["meta_needs_reconnect"] = meta_needs_reconnect
        if vendor_grants is not UNSET:
            field_dict["vendor_grants"] = vendor_grants
        if grants_missing is not UNSET:
            field_dict["grants_missing"] = grants_missing
        if linkedin_write is not UNSET:
            field_dict["linkedin_write"] = linkedin_write
        if pinterest_write is not UNSET:
            field_dict["pinterest_write"] = pinterest_write

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_account_connection_budget_raise_campaigns import AdsAccountConnectionBudgetRaiseCampaigns  # noqa: PLC0415
        from ..models.ads_account_connection_linkedin_write_type_0 import AdsAccountConnectionLinkedinWriteType0  # noqa: PLC0415
        from ..models.ads_account_connection_offer_profiles import AdsAccountConnectionOfferProfiles  # noqa: PLC0415
        from ..models.ads_account_connection_pacing_minimums import AdsAccountConnectionPacingMinimums  # noqa: PLC0415
        from ..models.ads_account_connection_pinterest_write_type_0 import AdsAccountConnectionPinterestWriteType0  # noqa: PLC0415
        from ..models.ads_account_connection_shield_recommended import AdsAccountConnectionShieldRecommended  # noqa: PLC0415
        from ..models.ads_account_connection_vendor_grants import AdsAccountConnectionVendorGrants  # noqa: PLC0415
        from ..models.ads_build_market import AdsBuildMarket  # noqa: PLC0415
        from ..models.ads_campaign_ladder import AdsCampaignLadder  # noqa: PLC0415
        from ..models.ads_country_cut_recommended import AdsCountryCutRecommended  # noqa: PLC0415
        from ..models.ads_ladder_signals import AdsLadderSignals  # noqa: PLC0415
        from ..models.ads_modes import AdsModes  # noqa: PLC0415
        from ..models.ads_reach_settings import AdsReachSettings  # noqa: PLC0415
        from ..models.ads_rsa_test_settings import AdsRsaTestSettings  # noqa: PLC0415

        d = dict(src_dict)
        rsa_tests = d.pop("rsa_tests")

        rsa_test_confidence_pct = d.pop("rsa_test_confidence_pct")

        rsa_test_min_impressions = d.pop("rsa_test_min_impressions")

        rsa_test_min_clicks = d.pop("rsa_test_min_clicks")

        rsa_test_min_days = d.pop("rsa_test_min_days")

        rsa_test_metric = AdsAccountConnectionRsaTestMetric(d.pop("rsa_test_metric"))

        rsa_test_recommended = AdsRsaTestSettings.from_dict(d.pop("rsa_test_recommended"))

        reach_min_searches = d.pop("reach_min_searches")

        reach_test_days = d.pop("reach_test_days")

        reach_recommended = AdsReachSettings.from_dict(d.pop("reach_recommended"))

        def _parse_waste_threshold_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        waste_threshold_minor = _parse_waste_threshold_minor(d.pop("waste_threshold_minor"))

        def _parse_cluster_min_terms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cluster_min_terms = _parse_cluster_min_terms(d.pop("cluster_min_terms"))

        def _parse_focus_min_conversions(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        focus_min_conversions = _parse_focus_min_conversions(d.pop("focus_min_conversions"))

        def _parse_conversion_lag_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        conversion_lag_days = _parse_conversion_lag_days(d.pop("conversion_lag_days"))

        cta_words = cast(list[str], d.pop("cta_words"))

        free_plan_campaigns = cast(list[str], d.pop("free_plan_campaigns"))

        offer_profiles = AdsAccountConnectionOfferProfiles.from_dict(d.pop("offer_profiles"))

        excluded_countries = cast(list[str], d.pop("excluded_countries"))

        country_waste_mode = AdsAccountConnectionCountryWasteMode(d.pop("country_waste_mode"))

        country_cut_on = d.pop("country_cut_on")

        country_cut_window_days = d.pop("country_cut_window_days")

        def _parse_country_cut_spend_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        country_cut_spend_minor = _parse_country_cut_spend_minor(d.pop("country_cut_spend_minor"))

        country_cut_share_pct = d.pop("country_cut_share_pct")

        country_cut_rate_pct = d.pop("country_cut_rate_pct")

        country_cut_keep = cast(list[str], d.pop("country_cut_keep"))

        country_cut_recommended = AdsCountryCutRecommended.from_dict(d.pop("country_cut_recommended"))

        business_type = AdsBusinessType(d.pop("business_type"))

        ladder_signals = AdsLadderSignals.from_dict(d.pop("ladder_signals"))

        campaign_ladder = AdsCampaignLadder.from_dict(d.pop("campaign_ladder"))

        pacing_mode = AdsPacingMode(d.pop("pacing_mode"))

        pacing_deviation_pct = d.pop("pacing_deviation_pct")

        def _parse_pacing_target_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        pacing_target_minor = _parse_pacing_target_minor(d.pop("pacing_target_minor"))

        pacing_strategy = AdsPacingStrategy(d.pop("pacing_strategy"))

        pacing_change_cap_pct = d.pop("pacing_change_cap_pct")

        pacing_rollover = d.pop("pacing_rollover")

        pacing_pause_over = d.pop("pacing_pause_over")

        pacing_minimums = AdsAccountConnectionPacingMinimums.from_dict(d.pop("pacing_minimums"))

        def _parse_tidy_paused_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        tidy_paused_days = _parse_tidy_paused_days(d.pop("tidy_paused_days"))

        def _parse_shield_min_clicks(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        shield_min_clicks = _parse_shield_min_clicks(d.pop("shield_min_clicks"))

        def _parse_shield_stale_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        shield_stale_days = _parse_shield_stale_days(d.pop("shield_stale_days"))

        def _parse_shield_waste_min_clicks(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        shield_waste_min_clicks = _parse_shield_waste_min_clicks(d.pop("shield_waste_min_clicks"))

        shield_recommended = AdsAccountConnectionShieldRecommended.from_dict(d.pop("shield_recommended"))

        tidy_paused_mode = AdsAccountConnectionTidyPausedMode(d.pop("tidy_paused_mode"))

        auto_bid_switch = d.pop("auto_bid_switch")

        auto_cap_raise = d.pop("auto_cap_raise")

        auto_push_tests = d.pop("auto_push_tests")

        push_test_max_running = d.pop("push_test_max_running")

        push_test_confidence_pct = d.pop("push_test_confidence_pct")

        push_test_confidence_recommended = d.pop("push_test_confidence_recommended")

        budget_raise_mode = AdsBudgetRaiseMode(d.pop("budget_raise_mode"))

        budget_raise_scope = AdsAccountConnectionBudgetRaiseScope(d.pop("budget_raise_scope"))

        budget_raise_campaigns = AdsAccountConnectionBudgetRaiseCampaigns.from_dict(d.pop("budget_raise_campaigns"))

        budget_raise_built = d.pop("budget_raise_built")

        def _parse_warm_start_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                warm_start_until_type_0 = datetime.datetime.fromisoformat(data)

                return warm_start_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        warm_start_until = _parse_warm_start_until(d.pop("warm_start_until"))

        hold_until_sale = d.pop("hold_until_sale")

        def _parse_roas_target_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        roas_target_pct = _parse_roas_target_pct(d.pop("roas_target_pct"))

        markets = []
        _markets = d.pop("markets")
        for markets_item_data in _markets:
            markets_item = AdsBuildMarket.from_dict(markets_item_data)

            markets.append(markets_item)

        competitor_automation = d.pop("competitor_automation")

        collision_mode = AdsAccountConnectionCollisionMode(d.pop("collision_mode"))

        auto_new_countries = d.pop("auto_new_countries")

        new_country_max_per_month = d.pop("new_country_max_per_month")

        def _parse_new_country_budget_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        new_country_budget_minor = _parse_new_country_budget_minor(d.pop("new_country_budget_minor"))

        new_country_min_conversions = d.pop("new_country_min_conversions")

        new_country_min_clicks = d.pop("new_country_min_clicks")

        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        platform = AdsPlatform(d.pop("platform"))

        external_id = d.pop("external_id")

        login_external_id = d.pop("login_external_id")

        label = d.pop("label")

        status = AdsAccountConnectionStatus(d.pop("status"))

        modes = AdsModes.from_dict(d.pop("modes"))

        def _parse_daily_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        daily_ceiling_minor = _parse_daily_ceiling_minor(d.pop("daily_ceiling_minor"))

        def _parse_monthly_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_ceiling_minor = _parse_monthly_ceiling_minor(d.pop("monthly_ceiling_minor"))

        ceiling_currency = d.pop("ceiling_currency")

        account_currency = d.pop("account_currency")

        datamanager_granted = d.pop("datamanager_granted")

        uploads_need_reconnect = d.pop("uploads_need_reconnect")

        needs_reconnect = d.pop("needs_reconnect")

        grant_ref = d.pop("grant_ref")

        pending_changes = d.pop("pending_changes")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_disconnected_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                disconnected_at_type_0 = datetime.datetime.fromisoformat(data)

                return disconnected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        disconnected_at = _parse_disconnected_at(d.pop("disconnected_at"))

        _meta_scopes = d.pop("meta_scopes", UNSET)
        meta_scopes: list[AdsAccountConnectionMetaScopesItem] | Unset = UNSET
        if _meta_scopes is not UNSET:
            meta_scopes = []
            for meta_scopes_item_data in _meta_scopes:
                meta_scopes_item = AdsAccountConnectionMetaScopesItem(meta_scopes_item_data)

                meta_scopes.append(meta_scopes_item)

        meta_needs_reconnect = d.pop("meta_needs_reconnect", UNSET)

        _vendor_grants = d.pop("vendor_grants", UNSET)
        vendor_grants: AdsAccountConnectionVendorGrants | Unset
        if isinstance(_vendor_grants, Unset):
            vendor_grants = UNSET
        else:
            vendor_grants = AdsAccountConnectionVendorGrants.from_dict(_vendor_grants)

        grants_missing = cast(list[str], d.pop("grants_missing", UNSET))

        def _parse_linkedin_write(data: object) -> AdsAccountConnectionLinkedinWriteType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                linkedin_write_type_0 = AdsAccountConnectionLinkedinWriteType0.from_dict(data)

                return linkedin_write_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAccountConnectionLinkedinWriteType0 | None | Unset, data)

        linkedin_write = _parse_linkedin_write(d.pop("linkedin_write", UNSET))

        def _parse_pinterest_write(data: object) -> AdsAccountConnectionPinterestWriteType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                pinterest_write_type_0 = AdsAccountConnectionPinterestWriteType0.from_dict(data)

                return pinterest_write_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAccountConnectionPinterestWriteType0 | None | Unset, data)

        pinterest_write = _parse_pinterest_write(d.pop("pinterest_write", UNSET))

        ads_account_connection = cls(
            rsa_tests=rsa_tests,
            rsa_test_confidence_pct=rsa_test_confidence_pct,
            rsa_test_min_impressions=rsa_test_min_impressions,
            rsa_test_min_clicks=rsa_test_min_clicks,
            rsa_test_min_days=rsa_test_min_days,
            rsa_test_metric=rsa_test_metric,
            rsa_test_recommended=rsa_test_recommended,
            reach_min_searches=reach_min_searches,
            reach_test_days=reach_test_days,
            reach_recommended=reach_recommended,
            waste_threshold_minor=waste_threshold_minor,
            cluster_min_terms=cluster_min_terms,
            focus_min_conversions=focus_min_conversions,
            conversion_lag_days=conversion_lag_days,
            cta_words=cta_words,
            free_plan_campaigns=free_plan_campaigns,
            offer_profiles=offer_profiles,
            excluded_countries=excluded_countries,
            country_waste_mode=country_waste_mode,
            country_cut_on=country_cut_on,
            country_cut_window_days=country_cut_window_days,
            country_cut_spend_minor=country_cut_spend_minor,
            country_cut_share_pct=country_cut_share_pct,
            country_cut_rate_pct=country_cut_rate_pct,
            country_cut_keep=country_cut_keep,
            country_cut_recommended=country_cut_recommended,
            business_type=business_type,
            ladder_signals=ladder_signals,
            campaign_ladder=campaign_ladder,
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
            shield_recommended=shield_recommended,
            tidy_paused_mode=tidy_paused_mode,
            auto_bid_switch=auto_bid_switch,
            auto_cap_raise=auto_cap_raise,
            auto_push_tests=auto_push_tests,
            push_test_max_running=push_test_max_running,
            push_test_confidence_pct=push_test_confidence_pct,
            push_test_confidence_recommended=push_test_confidence_recommended,
            budget_raise_mode=budget_raise_mode,
            budget_raise_scope=budget_raise_scope,
            budget_raise_campaigns=budget_raise_campaigns,
            budget_raise_built=budget_raise_built,
            warm_start_until=warm_start_until,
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
            id=id,
            org_id=org_id,
            platform=platform,
            external_id=external_id,
            login_external_id=login_external_id,
            label=label,
            status=status,
            modes=modes,
            daily_ceiling_minor=daily_ceiling_minor,
            monthly_ceiling_minor=monthly_ceiling_minor,
            ceiling_currency=ceiling_currency,
            account_currency=account_currency,
            datamanager_granted=datamanager_granted,
            uploads_need_reconnect=uploads_need_reconnect,
            needs_reconnect=needs_reconnect,
            grant_ref=grant_ref,
            pending_changes=pending_changes,
            created_at=created_at,
            disconnected_at=disconnected_at,
            meta_scopes=meta_scopes,
            meta_needs_reconnect=meta_needs_reconnect,
            vendor_grants=vendor_grants,
            grants_missing=grants_missing,
            linkedin_write=linkedin_write,
            pinterest_write=pinterest_write,
        )

        ads_account_connection.additional_properties = d
        return ads_account_connection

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
