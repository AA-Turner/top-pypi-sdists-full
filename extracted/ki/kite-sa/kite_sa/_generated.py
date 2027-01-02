# Generated from src/lib/api-v1/openapi.v1.json (spec ea95b5da696eb1a5).
# Do not edit: run `python packages/sdk-python/scripts/generate.py`.
from __future__ import annotations

from typing import Any, Dict, Optional, Union
from urllib.parse import quote

JSON = Any
QueryValue = Any


def _idempotency_headers(key: Optional[str]) -> Optional[Dict[str, str]]:
    return {"Idempotency-Key": key} if key else None


class _Analytics:
    def __init__(self, client: Any) -> None:
        self._c = client

    def advertisers(self, **params: QueryValue) -> JSON:
        """
        List advertisers by matching listings. The advertisers behind the listings a
        search matches: one row per advertiser, with how many matching listings they
        hold, their price range and where they list
        """
        return self._c.request("GET", "/advertisers", params)

    def below_market(self, **params: QueryValue) -> JSON:
        """
        Find below-market listings. Residential listings asking noticeably less than
        similar listings nearby, biggest gap first
        """
        return self._c.request("GET", "/market/below-market", params)

    def deals(self, **params: QueryValue) -> JSON:
        """
        Find below-market listings (old path). **Deprecated:** use GET /market/below-
        market, which takes the same parameters and returns the same response
        """
        return self._c.request("GET", "/market/deals", params)

    def listing_comparables(self, id: Union[int, str], **params: QueryValue) -> JSON:
        """
        Get comparable listings. Active listings similar to this one, nearest first,
        with how each one differs. A comparable has the same city, listing type and
        property type, is within about 5 km, and has an area between 2/3 and 1.5 times
        this listing's (the comparison-approach caliper)
        """
        return self._c.request("GET", f"/listings/{quote(str(id))}/comparables", params)

    def listing_market_position(self, id: Union[int, str]) -> JSON:
        """
        Get a listing's market position. Where a listing's price sits in its market:
        percentile, quartiles and difference from the median, against like-for-like
        listings in its neighborhood and in its city. The cohort is listings with the
        same listing type, category and property type, and for residential listings the
        same bedroom count and the same kind of home (`home_kind`): a furnished home is
        compared with furnished homes, and a home in a rental compound with homes in
        rental compounds
        """
        return self._c.request("GET", f"/listings/{quote(str(id))}/market-position")

    def listing_price_band(self, id: Union[int, str]) -> JSON:
        """
        Get a listing's nearby asking-price band. The 25th percentile, median and 75th
        percentile of asking prices for comparable units near this listing, in SAR and
        per m², where this listing's price sits against them, and the cohort and
        stability behind the numbers
        """
        return self._c.request("GET", f"/listings/{quote(str(id))}/price-band")

    def neighborhoods_compare(self, **params: QueryValue) -> JSON:
        """
        Compare neighborhoods. Side-by-side profile of 2 to 5 neighborhoods: price
        quartiles, area, price per m², amenity shares, bedroom and property-type mix,
        and for rentals the gross yield against the same cohort's sale prices
        """
        return self._c.request("GET", "/market/neighborhoods/compare", params)

    def rental_yield(self, **params: QueryValue) -> JSON:
        """
        Get gross rental yield. Gross rental yield (yearly asking rent ÷ asking sale
        price) for one property type, over the whole city (or the requested
        neighborhoods) and per neighborhood, highest yield first. Homes for sale and for
        rent in one area are often different homes (new and small against older and
        larger), so the yield compares like with like: within each neighborhood and
        building-age band (new, 2-5 years, 6+, age not stated) with at least 5 listings
        on each side whose floor area passed Kite's area checks (rentals: let by the
        year and not furnished, as flats are sold), median yearly rent per m² ÷ median
        sale price per m²; the bands' yields are then averaged, weighted by their
        rentals (`yield_sample_size`)
        """
        return self._c.request("GET", "/market/rental-yield", params)

    def trends(self, **params: QueryValue) -> JSON:
        """
        Get price trends. Monthly asking prices over recent months (up to 36), for a
        city or for up to five neighborhoods (one series each): the median and quartiles
        for the price level
        """
        return self._c.request("GET", "/market/trends", params)


class _Auctions:
    def __init__(self, client: Any) -> None:
        self._c = client

    def lots(self, **params: QueryValue) -> JSON:
        """
        Upcoming and live auction lots. Real-estate lots announced or open for bidding
        now on five auction platforms: status, start and end times, opening price,
        deposit, bid increment, area, location, and `url`, the lot's page on its
        platform, where bidding happens
        """
        return self._c.request("GET", "/auctions/lots", params)

    def results(self, **params: QueryValue) -> JSON:
        """
        Search past auction results. What Saudi real-estate auctions closed at: one row
        per auctioned asset, with its opening price, the highest bid at the close, the
        outcome, bid count, area and location
        """
        return self._c.request("GET", "/auctions/results", params)

    def summary(self, **params: QueryValue) -> JSON:
        """
        Auction outcomes and prices for a city. How real-estate auctions in one city
        went over a period, per neighborhood or per property type, with the city's
        total: how many assets were auctioned, how many ended each way, the share that
        drew no bid, the median opening price per m², the median top bid per m², and the
        median top bid over the opening price
        """
        return self._c.request("GET", "/auctions/summary", params)


class _Exports:
    def __init__(self, client: Any) -> None:
        self._c = client

    def create(self, *, idempotency_key: Optional[str] = None, **body: Any) -> JSON:
        """
        Create an export. Starts an export of a whole dataset as files, for loading into
        a warehouse
        """
        return self._c.request("POST", "/exports", body=body, headers=_idempotency_headers(idempotency_key))

    def get(self, export_id: Union[int, str]) -> JSON:
        """
        Get an export. An export's status and, once `completed`, a signed download link
        for every file, valid for 60 minutes; call again for fresh links
        """
        return self._c.request("GET", f"/exports/{quote(str(export_id))}")

    def list(self, **params: QueryValue) -> JSON:
        """
        List exports. Your organization's exports, newest first, without download links
        (GET one export for those)
        """
        return self._c.request("GET", "/exports", params)


class _Listings:
    def __init__(self, client: Any) -> None:
        self._c = client

    def batch(self, **params: QueryValue) -> JSON:
        """Get listings by id. Up to 100 listings in one call, in the order requested"""
        return self._c.request("GET", "/listings/batch", params)

    def contact(self, id: Union[int, str]) -> JSON:
        """
        Get a listing's advertiser contact. The advertiser's phone number for one active
        listing
        """
        return self._c.request("GET", f"/listings/{quote(str(id))}/contact")

    def count(self, **params: QueryValue) -> JSON:
        """Count listings. How many listings match the same filters as search."""
        return self._c.request("GET", "/listings/count", params)

    def delisted(self, **params: QueryValue) -> JSON:
        """
        Search listings that left the market. Listings that were advertised and no
        longer are, in one city or region: what was asked, for how long, and every price
        change on the way
        """
        return self._c.request("GET", "/listings/delisted", params)

    def get(self, id: Union[int, str]) -> JSON:
        """Get a listing. One active listing"""
        return self._c.request("GET", f"/listings/{quote(str(id))}")

    def price_history(self, id: Union[int, str]) -> JSON:
        """
        Get a listing's price history. Every price change Kite recorded for an active
        listing, oldest first
        """
        return self._c.request("GET", f"/listings/{quote(str(id))}/price-history")

    def search(self, **params: QueryValue) -> JSON:
        """
        Search listings. Active, deduplicated listings in one city or region, quality-
        filtered like kite.sa
        """
        return self._c.request("GET", "/listings", params)


class _Market:
    def __init__(self, client: Any) -> None:
        self._c = client

    def absorption(self, **params: QueryValue) -> JSON:
        """
        Project absorption by area, developer or type. Month-by-month absorption pooled
        over projects: per city (the default), neighborhood, developer, property type or
        project type, the units on offer at the start and end of each month, units gone,
        released and re-added, the pooled and median absorption rate, and months of
        stock at the month's pace
        """
        return self._c.request("GET", "/market/absorption", params)

    def area_context(self, **params: QueryValue) -> JSON:
        """
        Places, population and landmarks around a point or in a neighborhood. What is
        around a location: mapped places by category, the resident population and how it
        changed over five years, and the nearest landmarks
        """
        return self._c.request("GET", "/market/area-context", params)

    def area_distribution(self, **params: QueryValue) -> JSON:
        """
        Area distribution. Histogram and percentiles of floor/plot area (m²) over
        listings in the sample that state an area (`without_area_count` did not)
        """
        return self._c.request("GET", "/market/area-distribution", params)

    def ask_to_deal(self, **params: QueryValue) -> JSON:
        """
        Registered sale price against the asking price. What plots advertised for sale
        went on to register at, as a share of what their ads were asking: a negotiation
        margin to set bids by
        """
        return self._c.request("GET", "/market/ask-to-deal", params)

    def business_licences(self, **params: QueryValue) -> JSON:
        """
        Active municipal business licences by activity and district. How many municipal
        trading licences are in force, per ISIC activity and per district: where
        warehouses, workshops, shops or offices actually operate, not only where space
        is advertised
        """
        return self._c.request("GET", "/market/business-licences", params)

    def business_operators(self, **params: QueryValue) -> JSON:
        """
        The companies holding the most licences of an activity. Who operates: the
        companies that hold active municipal licences of the activities in a city,
        grouped by the holder's unified commercial number (الرقم الموحد), with how many
        licensed sites each has, their total licensed area and the district most of them
        are in
        """
        return self._c.request("GET", "/market/business-operators", params)

    def commercial_register(self, **params: QueryValue) -> JSON:
        """
        Commercial registrations and new municipal licences. **Included from the Growth
        plan (0 units).** How many businesses exist and form, from the Ministry of
        Commerce and the Ministry of Municipalities and Housing
        """
        return self._c.request("GET", "/market/commercial-register", params)

    def commercial_rents(self, **params: QueryValue) -> JSON:
        """
        Commercial rent per m² by neighborhood. Asking rent per m² of commercial space
        (shops, offices, warehouses, commercial land and whole buildings) by
        neighborhood, with the city-wide figure for each type as a benchmark
        """
        return self._c.request("GET", "/market/commercial-rents", params)

    def industrial_land_sales(self, **params: QueryValue) -> JSON:
        """
        Registered sales of industrial and warehouse plots. **Free on every plan (0
        units).** Registered sales of plots whose official zoning is industrial
        (warehouses, workshops, light industry), per quarter, with the vacant plots'
        price per m²
        """
        return self._c.request("GET", "/market/industrial-land-sales", params)

    def land_prices(self, **params: QueryValue) -> JSON:
        """
        Land prices per m². Median registered price per m² of land plots, per quarter,
        for a city, for each of up to 20 neighborhoods (`neighborhood_id`), or for every
        neighborhood in the city in one call (`group_by=neighborhood` without
        `neighborhood_id`, over at most 12 quarters), with quarter-on-quarter and year-
        on-year change
        """
        return self._c.request("GET", "/market/land-prices", params)

    def land_resale(self, **params: QueryValue) -> JSON:
        """
        Plots for sale against their last registered sale. How the plots on the market
        compare with what they last sold for
        """
        return self._c.request("GET", "/market/land-resale", params)

    def launches(self, **params: QueryValue) -> JSON:
        """
        Launches ranked by pace since launch. A city's launches ranked by pace since
        launch: units taken a month since each project went on sale, with units taken,
        share sold, months on sale and the launch date with its basis
        """
        return self._c.request("GET", "/market/launches", params)

    def monthly_rent(self, **params: QueryValue) -> JSON:
        """
        Monthly rent: share and premium. How many rentals offer monthly rent, and what
        paying monthly costs over paying yearly
        """
        return self._c.request("GET", "/market/monthly-rent", params)

    def neighborhoods(self, **params: QueryValue) -> JSON:
        """
        Prices by neighborhood. Median and quartile price per neighborhood in a city,
        most expensive first
        """
        return self._c.request("GET", "/market/neighborhoods", params)

    def price_distribution(self, **params: QueryValue) -> JSON:
        """Price distribution. Histogram and percentiles of price"""
        return self._c.request("GET", "/market/price-distribution", params)

    def registered_commercial_rents(self, **params: QueryValue) -> JSON:
        """
        Registered commercial rents by city and district. **Included from the Growth
        plan (0 units).** What commercial leases were registered at on Ejar: shops,
        offices and showrooms (REGA publishes no warehouse rents)
        """
        return self._c.request("GET", "/market/registered-commercial-rents", params)

    def registered_commercial_sales(self, **params: QueryValue) -> JSON:
        """
        Registered sales of shops, offices, showrooms and warehouses. **Included from
        the Growth plan (0 units).** What commercial property sold for, by what it is
        and where: registered sales per type over the latest 8 complete quarters, for
        the city and per neighborhood, with the number of deals per quarter. -
        **Types.** `shop`, `office`, `showroom`, `warehouse`, `commercial_centre`
        (malls, centres, markets) and `hotel`, read from the deed's own description
        """
        return self._c.request("GET", "/market/registered-commercial-sales", params)

    def registered_yields(self, **params: QueryValue) -> JSON:
        """
        Gross rental yields from registered rents and sales. **Free on every plan (0
        units).** Gross rental yield per neighborhood from what was registered, not from
        asking prices: the mean rent per m² of the leases registered on Ejar (REGA's
        rent index) over the median price per m² of the registered sales, for flats or
        floors, highest yield first
        """
        return self._c.request("GET", "/market/registered-yields", params)

    def rent_coverage(self, **params: QueryValue) -> JSON:
        """
        Where a fair-rent figure can be relied on. Where GET /valuations/rent-range can
        be relied on in a city: for one home type, every neighbourhood with registered
        contracts or live asks, with REGA's newest registered quarter and its contracts,
        the live asks now and the newest one's age, and whether a "fair rent" figure is
        safe to show there (`badge_safe`), or what blocks it (`blockers`). A
        neighbourhood is `badge_safe` when, for the type, it has: - at least 30 live
        asks (junk-filtered, one per duplicate group), so a bedroom-and-size cohort can
        reach the asking engine's floor (`too_few_listings`); - a newest ask first seen
        within 7 days, so the asks are being refreshed (`no_recent_listing`); - a
        registered quarter (`no_registered_cell`) with at least 50 contracts
        (`too_few_contracts`), no more than 4 quarters behind today's
        (`registered_too_old`)
        """
        return self._c.request("GET", "/market/rent-coverage", params)

    def summary(self, **params: QueryValue) -> JSON:
        """
        Market summary. Headline numbers for a city (or neighborhoods): listing count,
        median and quartile price, median area and price per m², how recently listings
        were updated, and breakdowns by property type, top neighborhoods by volume, and
        source. Computed over the market sample: active, deduplicated listings updated
        in the last 30 days (`updated_at`), whose price passed Kite's checks (price
        models compare each ad with an estimate for homes, land or commercial space like
        it, and leave out one far from it)
        """
        return self._c.request("GET", "/market/summary", params)

    def supply(self, **params: QueryValue) -> JSON:
        """
        New supply. How many listings came onto the market recently: listings first seen
        in the last 7 days vs the 7 days before, and the last 30 days vs the 30 days
        before (rolling windows ending now)
        """
        return self._c.request("GET", "/market/supply", params)

    def supply_pipeline(self, **params: QueryValue) -> JSON:
        """
        Homes still to come, by year and source. A forward supply forecast: the homes
        expected to be handed over in a city, neighbourhoods or a radius, per year
        (2026–2030, plus `later`), per source line, each with its own confidence
        """
        return self._c.request("GET", "/market/supply-pipeline", params)

    def transactions(self, **params: QueryValue) -> JSON:
        """
        Registered deal statistics. Deal counts and median, 25th and 75th percentile
        price per m² and total price, per quarter and land-use class, for a city, a set
        of neighborhoods combined (`group_by=city` with `neighborhood_id`), or each
        neighborhood (`group_by=neighborhood`)
        """
        return self._c.request("GET", "/market/transactions", params)

    def vacancy(self, **params: QueryValue) -> JSON:
        """
        Vacancy indicator. How long listings in the sample have been on the market, as a
        proxy for vacancy (actual occupancy isn't observed)
        """
        return self._c.request("GET", "/market/vacancy", params)


class _Official:
    def __init__(self, client: Any) -> None:
        self._c = client

    def market_index(self, **params: QueryValue) -> JSON:
        """
        Kite Property Index. **Free on every plan (0 units).** Series built on Saudi
        open data are served under the Saudi Open Data License v2.0 with attribution:
        show `attribution.notice` wherever you display or pass on those figures
        """
        return self._c.request("GET", "/market/property-index", params)

    def registered_rents(self, **params: QueryValue) -> JSON:
        """
        Registered rents (REGA). **Free on every plan (0 units).** This is Saudi open
        data, served at no charge under the Saudi Open Data License v2.0 with
        attribution: show `attribution.notice` wherever you display or pass on the
        figures. Registered rents from REGA's quarterly rent index ("مؤشر الايجار",
        published on open.data.gov.sa): for each neighborhood and property type, the
        **mean** yearly rent of the residential leases registered on Ejar that quarter,
        the mean yearly rent per m², and the number of leases behind them. - **These are
        means, not medians.** REGA publishes the mean; a few large leases pull it up, so
        it usually sits above a median
        """
        return self._c.request("GET", "/market/registered-rents", params)


class _OrganizationAuditEvents:
    def __init__(self, client: Any) -> None:
        self._c = client

    def list(self, **params: QueryValue) -> JSON:
        """List audit events. Newest first, 50 per page"""
        return self._c.request("GET", "/organization/audit-events", params)


class _OrganizationKeys:
    def __init__(self, client: Any) -> None:
        self._c = client

    def create(self, *, idempotency_key: Optional[str] = None, **body: Any) -> JSON:
        """Create a data key. Creates a `dk_live_…` key"""
        return self._c.request("POST", "/organization/keys", body=body, headers=_idempotency_headers(idempotency_key))

    def list(self) -> JSON:
        """List data keys. Active data keys (`dk_live_…`)"""
        return self._c.request("GET", "/organization/keys")

    def revoke(self, key_id: Union[int, str], *, idempotency_key: Optional[str] = None) -> JSON:
        """Revoke a key. Requests with the key are rejected right away"""
        return self._c.request("POST", f"/organization/keys/{quote(str(key_id))}/revoke", headers=_idempotency_headers(idempotency_key))


class _OrganizationMembers:
    def __init__(self, client: Any) -> None:
        self._c = client

    def list(self) -> JSON:
        """
        List members and invitations. Everyone with access to this organization and
        every invitation not yet accepted, with each person's role.
        """
        return self._c.request("GET", "/organization/members")


class _OrganizationProjects:
    def __init__(self, client: Any) -> None:
        self._c = client

    def list(self) -> JSON:
        """List projects. The projects this organization's keys belong to"""
        return self._c.request("GET", "/organization/projects")


class _OrganizationRequestLogs:
    def __init__(self, client: Any) -> None:
        self._c = client

    def list(self, **params: QueryValue) -> JSON:
        """
        List request logs. Calls this organization made, newest first, within its
        retention window (7, 30 or 90 days, set on the Settings page)
        """
        return self._c.request("GET", "/organization/request-logs", params)


class _OrganizationWebhooks:
    def __init__(self, client: Any) -> None:
        self._c = client

    def create(self, *, idempotency_key: Optional[str] = None, **body: Any) -> JSON:
        """
        Create a webhook endpoint. Subscribes an HTTPS URL to listing, project or
        official-data events
        """
        return self._c.request("POST", "/organization/webhooks", body=body, headers=_idempotency_headers(idempotency_key))

    def delete(self, webhook_id: Union[int, str], *, idempotency_key: Optional[str] = None) -> JSON:
        """
        Delete a webhook endpoint. Stops delivery and removes the endpoint and its
        delivery history.
        """
        return self._c.request("POST", f"/organization/webhooks/{quote(str(webhook_id))}/delete", headers=_idempotency_headers(idempotency_key))

    def deliveries(self, webhook_id: Union[int, str], **params: QueryValue) -> JSON:
        """
        List deliveries. What was sent to this endpoint, newest first, with what it
        answered
        """
        return self._c.request("GET", f"/organization/webhooks/{quote(str(webhook_id))}/deliveries", params)

    def enable(self, webhook_id: Union[int, str], *, idempotency_key: Optional[str] = None) -> JSON:
        """
        Re-enable a webhook endpoint. Turns a disabled endpoint back on and resets its
        failure count
        """
        return self._c.request("POST", f"/organization/webhooks/{quote(str(webhook_id))}/enable", headers=_idempotency_headers(idempotency_key))

    def list(self) -> JSON:
        """List webhook endpoints. Every endpoint this organization has subscribed"""
        return self._c.request("GET", "/organization/webhooks")

    def replay(self, webhook_id: Union[int, str], delivery_id: Union[int, str], *, idempotency_key: Optional[str] = None) -> JSON:
        """
        Replay a delivery. Queues the same payload again, with its original `event_id`
        so a receiver that already handled it can recognise the repeat
        """
        return self._c.request("POST", f"/organization/webhooks/{quote(str(webhook_id))}/deliveries/{quote(str(delivery_id))}/replay", headers=_idempotency_headers(idempotency_key))

    def rotate_secret(self, webhook_id: Union[int, str], *, idempotency_key: Optional[str] = None, **body: Any) -> JSON:
        """
        Rotate a webhook signing secret. Issues a new signing secret, shown once in the
        response
        """
        return self._c.request("POST", f"/organization/webhooks/{quote(str(webhook_id))}/rotate-secret", body=body, headers=_idempotency_headers(idempotency_key))

    def test(self, webhook_id: Union[int, str], *, idempotency_key: Optional[str] = None, **body: Any) -> JSON:
        """
        Send a test event. Sends one event of `event_type` (default `listing.created`)
        to the endpoint now and returns what it answered
        """
        return self._c.request("POST", f"/organization/webhooks/{quote(str(webhook_id))}/test", body=body, headers=_idempotency_headers(idempotency_key))

    def update(self, webhook_id: Union[int, str], *, idempotency_key: Optional[str] = None, **body: Any) -> JSON:
        """
        Update a webhook endpoint. Changes the URL, event types, filters or description
        of an endpoint; send only what changes
        """
        return self._c.request("POST", f"/organization/webhooks/{quote(str(webhook_id))}/update", body=body, headers=_idempotency_headers(idempotency_key))


class _Organization:
    def __init__(self, client: Any) -> None:
        self._c = client
        self.audit_events = _OrganizationAuditEvents(client)
        self.keys = _OrganizationKeys(client)
        self.members = _OrganizationMembers(client)
        self.projects = _OrganizationProjects(client)
        self.request_logs = _OrganizationRequestLogs(client)
        self.webhooks = _OrganizationWebhooks(client)

    def get(self) -> JSON:
        """Get your organization. Name, plan and limits, and this month's usage."""
        return self._c.request("GET", "/organization")

    def usage(self, **params: QueryValue) -> JSON:
        """
        Daily usage. Requests and units per UTC day, key, endpoint and result class, for
        the last 7, 30 or 90 days.
        """
        return self._c.request("GET", "/organization/usage", params)


class _Plots:
    def __init__(self, client: Any) -> None:
        self._c = client

    def lookup(self, **params: QueryValue) -> JSON:
        """
        Look up a plot. Look up a mapped plot in Saudi Arabia for its boundary, area,
        streets, zoning, building limits and latest registered sale where available
        """
        return self._c.request("GET", "/plots/lookup", params)


class _Projects:
    def __init__(self, client: Any) -> None:
        self._c = client

    def absorption(self, id: Union[int, str], **params: QueryValue) -> JSON:
        """
        Get a project's absorption by month. How fast a project's offered units go, per
        calendar month: units on offer at the start and end, units gone, units re-added
        and released, the absorption rate (units gone ÷ units at the start), and months
        of stock left at that pace
        """
        return self._c.request("GET", f"/projects/{quote(str(id))}/absorption", params)

    def availability(self, id: Union[int, str], **params: QueryValue) -> JSON:
        """
        Get a project's unit availability over time. Daily snapshots of a project's unit
        count and the availability its source reports, as daily, weekly or monthly
        points, each with the units absorbed since the previous point. This is **listed
        availability**, not contracts: it comes from what the project's source page
        showed on the day, so a unit counts as absorbed when the source stops showing
        it, not when it is sold or leased
        """
        return self._c.request("GET", f"/projects/{quote(str(id))}/availability", params)

    def compound_operators(self, **params: QueryValue) -> JSON:
        """
        List compound operators. The companies that lease residential compounds (`kind`
        `compound` on GET /projects), largest first, each with its compounds: how many
        homes they have, what is on offer and at what rent, how often the rent may be
        paid, how many landlords letting single homes there take it monthly, who they
        are let to and, apart from the operator's own count, the units Ejar's property
        registry records on their land
        """
        return self._c.request("GET", "/compound-operators", params)

    def compound_rents(self, **params: QueryValue) -> JSON:
        """
        List compound rents by bedrooms. Residential compounds with their yearly asking
        rents by bedrooms and home type, one row per compound, most priced ads first:
        for comparing compounds like for like
        """
        return self._c.request("GET", "/compound-rents", params)

    def developers(self, **params: QueryValue) -> JSON:
        """List developers. Developers with active projects on Kite, most projects first"""
        return self._c.request("GET", "/developers", params)

    def get(self, id: Union[int, str]) -> JSON:
        """
        Get a project. One project with its description, boundary, amenities, financing
        banks and a summary of the units listed on Kite
        """
        return self._c.request("GET", f"/projects/{quote(str(id))}")

    def handovers(self, **params: QueryValue) -> JSON:
        """
        Compare published project handover timelines. Project and phase timelines with
        sources for published targets, revisions and reported handovers
        """
        return self._c.request("GET", "/project-handovers", params)

    def launch_premium(self, id: Union[int, str]) -> JSON:
        """
        Get a project's launch premium over registered deeds. How far above registered
        deeds launches of homes this project's size ask, and where this project sits:
        one number a fund, a bank or a developer can judge "+8% over deeds" against.
        **Peers** are the competitive set's like-for-like launches: projects with at
        least half of their published size range inside this project's widened to 0.8×
        its smallest size and 1.4× its largest, with a price, a point and at least 4
        units, of a home kind that doesn't clash (flats against flats), searched out
        through 3, 5, 8, 12 km until 8 are on sale with another developer
        (`peers.radius_km`)
        """
        return self._c.request("GET", f"/projects/{quote(str(id))}/launch-premium")

    def models(self, id: Union[int, str], **params: QueryValue) -> JSON:
        """
        List a project's unit models. The designs a project sells, one entry per model:
        its type, bedrooms, size, how many units there are and how many are still
        available, and the price range of the available ones, both the full price and
        the price for a buyer eligible for housing support
        """
        return self._c.request("GET", f"/projects/{quote(str(id))}/models", params)

    def registered_deals(self, id: Union[int, str], **params: QueryValue) -> JSON:
        """
        Registered sale deals on a project's land. What homes and plots on a development
        project's own land registered for, per property type, beside the project's
        asking prices: the deals GET /transactions serves (the Ministry of Justice's
        open data and Kite's own deals), narrowed to the official parcels the project
        stands on
        """
        return self._c.request("GET", f"/projects/{quote(str(id))}/registered-deals", params)

    def search(self, **params: QueryValue) -> JSON:
        """
        Search projects. Off-plan and newly built residential and commercial projects
        from Saudi developers and portals, one entry per project (copies from several
        sources are merged)
        """
        return self._c.request("GET", "/projects", params)

    def units(self, id: Union[int, str], **params: QueryValue) -> JSON:
        """
        List a project's units. Active listings on Kite linked to one project: units for
        sale (total price) and, for some projects, rentals (yearly rent)
        """
        return self._c.request("GET", f"/projects/{quote(str(id))}/units", params)

    def units_search(self, **params: QueryValue) -> JSON:
        """
        Search project units. Units across all projects: active listings linked to a
        project, filtered by the unit (bedrooms, price, area) and by its project (city,
        developer, status)
        """
        return self._c.request("GET", "/project-units", params)


class _PurchaseCost:
    def __init__(self, client: Any) -> None:
        self._c = client

    def estimate(self, **params: QueryValue) -> JSON:
        """
        Estimate what buying a home costs. The monthly instalment, the cash needed up
        front and the debt-burden check for one home purchase, from the price, the
        financing terms and, optionally, the buyer's income
        """
        return self._c.request("GET", "/purchase-cost", params)


class _Reference:
    def __init__(self, client: Any) -> None:
        self._c = client

    def cities(self) -> JSON:
        """List cities. Cities Kite covers"""
        return self._c.request("GET", "/cities")

    def coverage(self, **params: QueryValue) -> JSON:
        """
        What the API covers. What the API can answer, per city: active listings by
        listing type and kind of property, how many neighborhoods have at least 10 of
        them, the share with a published nearby price band, the listing sources, the
        projects and how many carry prices, handover dates, payment plans and model-
        level stock, the registered-deal history (open data, where it stops, and the
        deals from the registers), and the registered rents
        """
        return self._c.request("GET", "/coverage", params)

    def directions(self, city: Union[int, str]) -> JSON:
        """
        List city directions. Groupings of neighborhoods by part of the city (north,
        east, …)
        """
        return self._c.request("GET", f"/cities/{quote(str(city))}/directions")

    def enums(self) -> JSON:
        """List enumerated values. Allowed values for enumerated fields and filters"""
        return self._c.request("GET", "/enums")

    def limits(self) -> JSON:
        """
        Get this key's limits. The plan, rate limit, monthly quota, page size and paging
        depth that apply to the key making the request, and the APIs it can reach
        """
        return self._c.request("GET", "/limits")

    def neighborhoods(self, city: Union[int, str]) -> JSON:
        """
        List neighborhoods. Active neighborhoods in a city, with the official MOMAH
        district(s) each maps to (`official_districts`), for joining Kite data to data
        keyed by official districts
        """
        return self._c.request("GET", f"/cities/{quote(str(city))}/neighborhoods")

    def towns(self, city: Union[int, str]) -> JSON:
        """List towns. The towns a city is made of, for the `town` filter"""
        return self._c.request("GET", f"/cities/{quote(str(city))}/towns")


class _Transactions:
    def __init__(self, client: Any) -> None:
        self._c = client

    def search(self, **params: QueryValue) -> JSON:
        """
        Search registered deals. Individual registered sale deals in one city, or of one
        property: month, neighborhood, land-use class, area, price, price per m² and
        which property was sold
        """
        return self._c.request("GET", "/transactions", params)


class _Valuations:
    def __init__(self, client: Any) -> None:
        self._c = client

    def asking_range(self, **params: QueryValue) -> JSON:
        """
        Check the asking price for any home. The asking-price range for a home you
        describe, from the asking prices of similar homes nearby: like an appraiser's
        comparables, but for any unit, not just one listed on Kite
        """
        return self._c.request("GET", "/valuations/asking-range", params)

    def land_estimate(self, **params: QueryValue) -> JSON:
        """
        Estimate what a plot is worth. What a vacant residential plot is worth, from
        whichever of these you know
        """
        return self._c.request("GET", "/valuations/land-estimate", params)

    def rent_comparables(self, **params: QueryValue) -> JSON:
        """
        Rent comparables around a building on a past day. The rental ads that were on
        the market around a building on a given day, **taken-down ones included**, each
        at the asking rent it carried that day, and how each relates to the building: in
        it, in its block, or nearby
        """
        return self._c.request("GET", "/valuations/rent-comparables", params)

    def rent_range(self, **params: QueryValue) -> JSON:
        """
        Check the fair rent for any home. A fair yearly rent for a home to let that you
        describe, with what it rests on: REGA's registered rents for the neighbourhood,
        the asking rents of comparable homes now, the gap between the two, a range with
        its basis, a confidence grade and, at a price you give, the gross yield
        """
        return self._c.request("GET", "/valuations/rent-range", params)

    def unit_comparables(self, **params: QueryValue) -> JSON:
        """
        Value a flat or floor from registered comparables. What a flat or a floor is
        worth on the evidence of registered sales of homes like it, with every
        comparable deed behind the figure
        """
        return self._c.request("GET", "/valuations/unit-comparables", params)

    def unit_comparables_batch(self, *, idempotency_key: Optional[str] = None, **body: Any) -> JSON:
        """
        Value many flats or floors from registered comparables. Values up to 100 flats
        or floors in one call, each exactly as GET /valuations/unit-comparables values
        one: same inputs (as JSON), same rules, same result
        """
        return self._c.request("POST", "/valuations/unit-comparables/batch", body=body, headers=_idempotency_headers(idempotency_key))


def attach(client: Any) -> None:
    """Attaches every namespace in the spec to the client."""
    client.analytics = _Analytics(client)
    client.auctions = _Auctions(client)
    client.exports = _Exports(client)
    client.listings = _Listings(client)
    client.market = _Market(client)
    client.official = _Official(client)
    client.organization = _Organization(client)
    client.plots = _Plots(client)
    client.projects = _Projects(client)
    client.purchase_cost = _PurchaseCost(client)
    client.reference = _Reference(client)
    client.transactions = _Transactions(client)
    client.valuations = _Valuations(client)
