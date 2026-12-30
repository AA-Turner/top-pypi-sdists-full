from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.runtime import Runtime
from ..models.site_create_application_licence_source import SiteCreateApplicationLicenceSource
from ..models.site_create_canonical_host import SiteCreateCanonicalHost
from ..models.site_create_schedule import SiteCreateSchedule
from ..models.site_source import SiteSource
from ..models.stack_type import StackType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.set_site_mode_request import SetSiteModeRequest


T = TypeVar("T", bound="SiteCreate")


@_attrs_define
class SiteCreate:
    """Send `primary_domain`, or `temporary_domain: true` for a site with no domain yet (exactly one of the two).

    Attributes:
        product_line (str):  Example: footprint_free.
        org_id (None | Unset | UUID): The organization to create the site under. Defaults to the caller's org; the
            caller must hold `sites.create` in the target org.
        primary_domain (str | Unset): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a
            real top-level domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also
            accepted). Example: acme.example.com.
        parent_site_id (None | Unset | UUID): Create this site as a STANDALONE SUBDOMAIN of one of the organisation's
            own sites (master 1105#32 C, the V1 model). `primary_domain` must end in `.<parent primary_domain>`; the parent
            must be a live site in the same organisation and must not itself be a subdomain site (one level deep). It is a
            full site and uses one site slot; its DNS goes into the parent's zone. A subdomain added UNDER a site instead is
            `POST /v1/sites/{site_id}/subdomains`. A refusal is `422` naming `parent_site_id` or `primary_domain`.
        ai_build_id (None | Unset | UUID): A draft of the AI website builder to put online on this site as soon as the
            site is ready. Nothing has to stay open for it. The draft must belong to the same organisation, `stack_type`
            must be `static`, and the caller also needs `hosting.deploy.manage`. It only ever writes to an empty site. Read
            how it is going in `auto_publish` of `GET /v1/ai/site-builds/{siteBuildId}/publications`. A refusal is `422`
            naming `ai_build_id`, and no site is created.
        temporary_domain (bool | Unset): No domain yet: the platform gives the site a free address on its preview domain
            (`t-<12 hex>.zinnpreview.com`, HTTPS from the start) and returns it as `primary_domain`. The customer moves the
            site onto their own domain later with `POST /v1/sites/{site_id}/rename-domain` (the free address keeps
            redirecting). Not allowed together with `primary_domain`; one of the two is required.
        name (str | Unset):  Example: Acme Marketing Site.
        source (SiteSource | Unset): Where a site's initial content came from.

            `blueprint` is a fresh site off one of our published stack recipes. `site_blueprint` is a copy of one of the
            **customer's own** built sites, restored from a template they captured (`GET /v1/site-blueprints`) — a different
            feature that unfortunately shares a word, so the two values are deliberately distinct. `migrate` and `wayback`
            are accepted on rows that already carry them but are only offered for creation where the import feature is
            enabled.
        blueprint_id (None | Unset | UUID): A published blueprint version to build from. When given, `stack_type` and
            `runtime` are taken from the blueprint and must not be sent; when omitted, `stack_type` is required.
        site_blueprint_id (None | Unset | UUID): One of **your own** captured sites (`GET /v1/site-blueprints`) to build
            this one from. The new site is provisioned on that blueprint's stack and its archive is then restored onto it,
            so it comes up with the same content, plugins, theme and settings as the site it was captured from — and its
            stored web addresses are rewritten to this site's domain. ⛔ **Not the same field as `blueprint_id`**: that one
            names a stack recipe Zinn® publishes, this one names a template you made from a site you already built. Sending
            both is a `422`. When given, `source`, `stack_type` and `runtime` are all derived and must not be sent. A
            blueprint whose capture has not finished, or whose backup is no longer available, is a `422` at create time
            rather than a site that comes up empty an hour later.
        stack_type (StackType | Unset): The application stack a site runs.

            `nextcloud`, `owncloud`, `headless_cms` and `php_app` are **own-fleet only**: we install them ourselves from
            each project's own distribution, and the tuning that makes them work — PHP extensions through CloudLinux's
            selector, a per-account ini, LVE caps, a crontab, a Redis ACL user — has no equivalent on a resold package. A
            site on one of those stacks whose placement is not our fleet is refused rather than provisioned as an empty
            account.

            `php_app` and `one_click` are the two halves of "application hosting" and are not interchangeable. `one_click`
            installs from a resold platform's own catalogue and can only be built on a resold deploy target; `php_app`
            installs from the application project's own release onto the Zinn® fleet, tuned per application, and can only be
            built there. The applications each offers are read from different endpoints — `/v1/hosting/applications` for the
            first, `/v1/hosting/fleet-applications` for the second.
        runtime (Runtime | Unset): The runtime the web server serves the site with. `node`, `python` and `ruby` are
            long-lived application processes the web server itself runs; `dotnet` is one the platform supervises and the web
            server proxies to.
        php_version (str | Unset): The PHP version the site starts on, as a minor-version family. Must be a version
            offered on this product line (`GET /v1/catalog/php-versions`); anything else is a `422` naming what is
            available, never a silent fallback. Omit for the line's default. A `422` too on a stack that does not run PHP —
            a static site has no PHP handler to pin. Changeable afterwards via `PUT /v1/sites/{siteId}/php-version`.
            Example: 8.3.
        application (str | Unset): The application to build the site with. Accepted on the two stacks that ASK the
            customer what to install, and validated against a different catalogue for each:

            * `stack_type: one_click` — the `key` of an entry from `GET /v1/hosting/applications?product_line=…`, the
            vendor's live catalogue intersected with the line's rows. Omit it and a `one_click` site is created as a plain
            PHP account the customer can install onto later from the site's own panel — a real product, not a broken state.
            An application the product line does not offer is a `422` naming the line, never a silent drop.
            * `stack_type: headless_cms` — the `key` of a CMS we host on our own fleet (`payload`, `strapi`, or `custom` to
            bring your own), from `GET /v1/hosting/fleet-applications`. This stack exists **to** ask the question, so there
            is no default: a CMS we do not host is a `422` that names the choices.

            Naming an application on any other stack is a `422`, because that stack already decides what gets installed and
            the two would silently disagree — a `nextcloud` site installs Nextcloud. Example: payload.
        application_licence_key (str | Unset): The customer's own licence key for an application that cannot install
            without one (today `whmcs`). Required for such an application and a `422` (code `REQUIRED`) when absent; a `422`
            (code `INVALID`) for a key in the wrong shape or for an application that takes no key. Stored only in the secret
            store, used once by the installer, and never returned by any endpoint. Example: Owned-1a2b3c4d5e6f7g8h9i0j.
        application_licence_source (SiteCreateApplicationLicenceSource | Unset): Where a licensed application's licence
            comes from. `own` (the default) means `application_licence_key` is required. `zinn` means a licence from our
            reseller pool is assigned to the site and billed monthly at `FleetApplication.licence_offer`'s price;
            `application_licence_key` must then be absent. A `422` on this field (code `UNAVAILABLE`) when no licence can be
            supplied just now, (code `INVALID`) for an application that takes no licence. Example: zinn.
        subscription_id (None | Unset | UUID): The subscription entitling this site. Must belong to the org that will
            own the site; anything else is a `422` (never a `404`, so it cannot be used to probe which subscription ids
            exist elsewhere).

            **Required when the organization holds more than one plan with room on `product_line`**: omitted then, the
            create is refused `422` `PACKAGE_CHOICE_REQUIRED` (`refusal.hosting.packageChoiceRequired`) and the message
            lists every choice with its id. With exactly one, it defaults to that one. A named plan with no free slot of its
            own is `422` `PACKAGE_FULL` even when a sibling plan has room; one of an organization not in good standing is
            `422` `NOT_IN_GOOD_STANDING`. `GET /v1/sites/deployable-plans` lists the packages, one entry each.
        trial_id (None | Unset | UUID): The trial to create this site on, when the package chosen is a trial
            (`DeployablePlan.trial_id`). It must be the organization's own, live, and for `product_line`
            (`refusal.hosting.trialNotForLine`), and no paid plan may already cover that line
            (`refusal.hosting.trialCoveredByPlan`). Send at most one of `subscription_id` and `trial_id`.
        region (str | Unset): Pin placement to a data-residency region; any region when omitted. Validated on write
            against **one of two vocabularies**, chosen by the site's deploy target: a fleet site is checked against the
            regions we run (`engine.hosting.regions`), a vendor-hosted site against the data centres we have activated
            (`listHostingLocations`). A value in neither is refused with a `422` naming the choices — the refusal happens
            here rather than inside the provisioning workflow, where the only thing the customer would see is a site that
            failed. The stored value is lower-cased: worker regions and data-centre codes are lower-case and are matched
            exactly, so `NBG1` would otherwise be a value guaranteed to match nothing.

            A fleet region we run that has **no box able to take this site right now** is refused with error code
            `REGION_UNAVAILABLE` (`details[0].offered` lists the regions that can) — before the site row exists.
            `listHostingRegions` is the list to choose from. Example: nbg1.
        cdn_vendor (str | Unset): Which CDN vendor this site's edge runs on. **Footprint-Free only**: on that line omit
            it (or send `""`) to let the footprint balancer choose, or name a vendor returned by `GET /v1/sites/provider-
            options`. On every other line the platform chooses (the Zinn® edge network, Premium CDN or the customer's own
            CDN), so naming a vendor there is a `422` with `details[0].field` = `cdn_vendor`. Example: bunnycdn.
        dns_vendor (str | Unset): Which DNS vendor this site's zone is created on. **Footprint-Free only**: omit it to
            let the footprint balancer choose; on every other line (our nameservers or the customer's own DNS) naming a
            vendor is a `422` with `details[0].field` = `dns_vendor`. Only consulted when the zone has no placement yet: a
            name inside a zone this organization already holds adopts that zone's provider, because one zone cannot be
            served by two providers at once. Example: bunny_dns.
        use_own_dns (bool | Unset): Serve this site's DNS from **your own connected DNS account** rather than Zinn®'s
            pool (W20-G). Checked before anything is provisioned: when `true`, the read-only pre-flight (`preflightOwnDns`)
            must pass or the create is refused with 422 naming the fix. A managed or vector database line has no DNS at all,
            so `true` there is refused with 422 `DNS_NOT_ON_THIS_LINE`.

            ⛔ This is a different question from `dns_vendor`, and the two must not be confused: `dns_vendor` picks **which
            provider** inside our pool, this picks **whose account**. An organization can legitimately want Bunny from our
            pool, or Cloudflare from their own account, and only one of those is expressible as a vendor name.

            A **preference, not a demand**: if the organization has no usable DNS connection the site falls back to the
            pool, because a site that cannot be provisioned is a worse outcome than one provisioned on our account with the
            connection checklist saying why. Connect an account first at `POST /v1/connections/{provider}`.
        cdn_tier (str | Unset): The CDN tier this site starts on (W20-G — "deploy/select it at deployment time for the
            applicable lines").

            ⭐ Omit for the product line's own default, which is **not** the same as `off`: a Footprint-Free line defaults to
            Premium because the edge is what keeps the origin unreachable. `byo` requires an already-connected Cloudflare
            account (`NO_CLOUDFLARE_CONNECTION` otherwise).

            ⛔ A managed (Footprint-Free) line accepts only its own tier (`premium`), as a no-op, and refuses every other
            value with `FOOTPRINT_MANAGED`, **including `byo`** (and `premium` with a `cdn_account_id`). Moving such a site
            to your own account is allowed but only from the site's CDN tab, where the shared-footprint warning and its
            confirmation live — accepting it here would take a footprint decision the customer was never shown. Example:
            byo.
        cdn_account_id (str | Unset): **Which** of your own CDN accounts the site is created on — the half `cdn_tier`
            cannot express. List them with `listCdnTargetsForCreate`.

            ⛔ Only meaningful with `cdn_tier: byo`, and sending it with any other tier is **refused** rather than ignored:
            it would be stored nowhere and change nothing, so the request would appear to have been honoured while the site
            went onto whichever account the platform preferred.

            ⛔ The id must name an account of **your own organisation**. A platform pool account id is refused, not accepted
            — placing your site on shared infrastructure you do not own is exactly the linkage the account model exists to
            prevent.

            Omit it, or send an empty string, to use Zinn®'s pool.
        schedule (SiteCreateSchedule | Unset): `cleaner_schedule` only. How often each site is cleaned automatically;
            `off` stops it. A site without the cleaner add-on is skipped `needs_addon`.
        canonical_host (SiteCreateCanonicalHost | Unset): Which of the site's two hostnames serves; the other is
            published and permanently redirects to it, so the site is never reachable at two addresses at once. Chosen **at
            deploy** rather than corrected afterwards: the alias is attached and redirected as part of bringing the site up,
            and a later change republishes both.

            Omitted means the platform default, `apex`.
        create_mailbox (bool | Unset): "Create an email account" (G13). Read by the Footprint-Free line only, which
            forwards the domain's mail and gets a mailbox only when asked; the forward stays. Every other line gets its
            starter mailbox regardless. **Omitted means `false`.** A mailbox can be added later from the site's Email tab or
            the Email screen.
        site_title (str | Unset): The WordPress **Site Title** (V1 parity). Read for a WordPress stack only. Omitted or
            blank means the primary domain, as before. With `site_blueprint_id` it is the COPY's title instead, one line:
            omitted or blank means a fresh one is chosen, and ⛔ a copy never keeps the original site's title.
        site_tagline (str | Unset): The WordPress **Tagline** (`blogdescription`). Read for a WordPress stack only.
            Omitted or blank leaves WordPress's own tagline. With `site_blueprint_id` it is the COPY's tagline, one line:
            omitted or blank means a fresh one is chosen.
        site_mode (None | SetSiteModeRequest | Unset): COMINGSOON r1: "add a coming-soon page" on the deploy form, off
            by default. Same body as `setSiteMode`; validated before anything is created (a refused value is a 422), stored
            with the site and put on the box when the site first goes live. `mode: live` or omitted = no page.
        force_https (bool | Unset): Redirect http to https at the edge. **Omitted means `true`** — the insecure choice
            has to be asked for and is never reached by leaving the field out.
        plugins (list[str] | Unset): WordPress.org plugin slugs to install and activate while the site is built, on top
            of whatever the blueprint declares. WordPress stacks only; any other stack is a `422`.
        theme (str | Unset): A WordPress.org theme slug to install and activate while the site is built. Omitted or
            blank means WordPress's own default theme — the one that ships inside the release the site is built on, which is
            always the current stable release.

            A slug the theme directory does not know is a `422` naming it. If the directory cannot be reached the choice is
            accepted and installed during provisioning. WordPress stacks only. Example: astra.
        random_theme (bool | Unset): **Footprint-Free only.** Let the platform draw the theme from WordPress.org's
            popular themes. The draw happens once, when the site is created, and is stored — so a retried build installs the
            same theme. Refused (`422`) on any other product line, on a stack without WordPress, and alongside `theme`;
            `503` when the theme directory cannot be reached, because there is no honest fallback theme. `GET
            /v1/sites/provider-options` says which lines offer it (`wordpress_theme.modes`).
        wordpress_set_id (None | Unset | UUID): Build the site from one of the customer's saved plugin/theme sets
            (`/v1/wordpress/sets`). **Omitted means the org's default set** (`is_default`), if it has one; `null` means no
            set. The set's plugins are installed first and `plugins` are added on top; `theme` or `random_theme` wins over
            the set's theme. A set outside the site's org and the caller's readable orgs is a `422`
            `refusal.wpSets.notFound`; a plugin on the blocklist (from the set or from `plugins`) is a `422`
            `refusal.pluginGuard.blocked` naming it, before any site exists. WordPress stacks only: naming a set on another
            stack is a `422`; a default set is simply not applied there.
        wp_locale (str | Unset): WordPress install option. The language WordPress is installed in, as a WordPress locale
            (`de_DE`); one of `GET /v1/sites/provider-options` `wordpress_install.locales`. Omitted means the customer's own
            app language, as before. WordPress stacks only; any other stack is a `422`. Example: de_DE.
        wp_admin_username (str | Unset): WordPress install option. The first administrator's username. Omitted means a
            random per-site one. Common guessable names (`admin`, `administrator`, `root`, ...) are refused. WordPress
            stacks only.
        wp_admin_email (str | Unset): WordPress install option. The administrator's e-mail and the site's `admin_email`
            option. Omitted means the account owner's e-mail. An `.invalid` address is refused. WordPress stacks only.
        wp_table_prefix (str | Unset): WordPress install option. The database table prefix. Omitted means `wp_`.
            WordPress stacks only. Example: zq7_.
        wp_version (str | Unset): WordPress install option. The release to install: `latest`, or one of `GET
            /v1/sites/provider-options` `wordpress_install.versions`. Omitted means the release current when the site is
            built. WordPress stacks only. Example: 6.9.4.
        drupal_major (int | None | Unset): Staff and test accounts only. The Drupal major version to install and keep
            the site on (for example `12` before it becomes the default). Omitted means the current default major. A Drupal
            site only; anyone else, any other application or a major with no install path gets a 422 naming `drupal_major`.
            Example: 12.
        footprint_acknowledged (bool | Unset): Omitted means `false`. The customer accepted the shared-footprint warning
            for their own CDN account on a platform-managed line (Footprint-Free). With it, `cdn_tier: byo` plus a named
            `cdn_account_id` is accepted at create on that line; without it, refused (`422`).
        deploy_target (str | Unset): Deploy this site to **your own edge-host account** instead of to the platform your
            plan places it on. Omitted — the normal case — means the plan decides, and is what every site created before
            this field existed resolves to.

            Only a value from `getSiteProviderOptions`' `deploy_targets` with `available: true` is accepted, and the three
            conditions are checked on every create: the target is an edge host, this organization holds an **active
            connection** to it, and the `external_deploy_targets` allowance has room. Anything else is a `422` naming this
            field — including the targets that run on **our** platforms, which are real values your plan may already place
            you on and are still not yours to choose.

            ⛔ Which of **our** platforms a site runs on is not a request field and will not become one: `deploy_target`
            selects the provisioning driver and, through the DNS authority, the nameservers, so accepting an arbitrary value
            would let any caller holding `sites.create` provision on our reseller account without a plan that entitles them
            to it. An edge host is different in kind, which is why it is allowed: the site runs on **your** provider account
            and your bill, which is what the extra-externally-hosted-sites add-on sells. Example: netlify.
        panel_connection_id (None | Unset | UUID): **Which of your connected control panels to build this site on** — an
            id from `GET /v1/panels/connections`. Applies to a `plesk` site and to nothing else.

            ⛔ **Required when the resolved deploy target is `plesk`**, and the word *resolved* is the operative one: the
            target is usually decided by the plan you bought rather than by the `deploy_target` field above, so a create
            that names no target at all can still land on `plesk` and still needs this. Omitting it is a `400` with code
            `PANEL_CONNECTION_REQUIRED`, refused at the form rather than accepted and failed during provisioning — a panel
            site with no connection is not degraded, it is unreachable, and there is no fallback: a site whose panel is
            unknown cannot be resolved to the org's default hosting connection, because on this estate that is a different
            vendor's account entirely.

            ⛔ Sending it for **any other** target is a `400` with code `PANEL_CONNECTION_NOT_APPLICABLE`, never a silently
            ignored field. A caller who believes they are placing a site on their own panel and is quietly given a fleet
            site has been told the opposite of what happened.

            ⛔ The id must belong to **the organization the site is being created in** — not merely to somewhere in your
            account tree. One panel connection is admin over every other site on the same box, so accepting an id from a
            sibling organization would operate one client's site through another client's credential. A connection that is
            not this organization's is a `404` with the same wording as one that does not exist, so the endpoint cannot be
            used to learn which panel ids exist elsewhere.

            ⭐ `null` is accepted and means exactly what omitting it means — *no panel* — so a client that always sends the
            field can leave it empty for a fleet site without tripping the not-applicable refusal. Only a **present, non-
            null** id counts as asking for a panel.
    """

    product_line: str
    org_id: None | Unset | UUID = UNSET
    primary_domain: str | Unset = UNSET
    parent_site_id: None | Unset | UUID = UNSET
    ai_build_id: None | Unset | UUID = UNSET
    temporary_domain: bool | Unset = UNSET
    name: str | Unset = UNSET
    source: SiteSource | Unset = UNSET
    blueprint_id: None | Unset | UUID = UNSET
    site_blueprint_id: None | Unset | UUID = UNSET
    stack_type: StackType | Unset = UNSET
    runtime: Runtime | Unset = UNSET
    php_version: str | Unset = UNSET
    application: str | Unset = UNSET
    application_licence_key: str | Unset = UNSET
    application_licence_source: SiteCreateApplicationLicenceSource | Unset = UNSET
    subscription_id: None | Unset | UUID = UNSET
    trial_id: None | Unset | UUID = UNSET
    region: str | Unset = UNSET
    cdn_vendor: str | Unset = UNSET
    dns_vendor: str | Unset = UNSET
    use_own_dns: bool | Unset = UNSET
    cdn_tier: str | Unset = UNSET
    cdn_account_id: str | Unset = UNSET
    schedule: SiteCreateSchedule | Unset = UNSET
    canonical_host: SiteCreateCanonicalHost | Unset = UNSET
    create_mailbox: bool | Unset = UNSET
    site_title: str | Unset = UNSET
    site_tagline: str | Unset = UNSET
    site_mode: None | SetSiteModeRequest | Unset = UNSET
    force_https: bool | Unset = UNSET
    plugins: list[str] | Unset = UNSET
    theme: str | Unset = UNSET
    random_theme: bool | Unset = UNSET
    wordpress_set_id: None | Unset | UUID = UNSET
    wp_locale: str | Unset = UNSET
    wp_admin_username: str | Unset = UNSET
    wp_admin_email: str | Unset = UNSET
    wp_table_prefix: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    drupal_major: int | None | Unset = UNSET
    footprint_acknowledged: bool | Unset = UNSET
    deploy_target: str | Unset = UNSET
    panel_connection_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.set_site_mode_request import SetSiteModeRequest  # noqa: PLC0415

        product_line = self.product_line

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        primary_domain = self.primary_domain

        parent_site_id: None | str | Unset
        if isinstance(self.parent_site_id, Unset):
            parent_site_id = UNSET
        elif isinstance(self.parent_site_id, UUID):
            parent_site_id = str(self.parent_site_id)
        else:
            parent_site_id = self.parent_site_id

        ai_build_id: None | str | Unset
        if isinstance(self.ai_build_id, Unset):
            ai_build_id = UNSET
        elif isinstance(self.ai_build_id, UUID):
            ai_build_id = str(self.ai_build_id)
        else:
            ai_build_id = self.ai_build_id

        temporary_domain = self.temporary_domain

        name = self.name

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        blueprint_id: None | str | Unset
        if isinstance(self.blueprint_id, Unset):
            blueprint_id = UNSET
        elif isinstance(self.blueprint_id, UUID):
            blueprint_id = str(self.blueprint_id)
        else:
            blueprint_id = self.blueprint_id

        site_blueprint_id: None | str | Unset
        if isinstance(self.site_blueprint_id, Unset):
            site_blueprint_id = UNSET
        elif isinstance(self.site_blueprint_id, UUID):
            site_blueprint_id = str(self.site_blueprint_id)
        else:
            site_blueprint_id = self.site_blueprint_id

        stack_type: str | Unset = UNSET
        if not isinstance(self.stack_type, Unset):
            stack_type = self.stack_type.value

        runtime: str | Unset = UNSET
        if not isinstance(self.runtime, Unset):
            runtime = self.runtime.value

        php_version = self.php_version

        application = self.application

        application_licence_key = self.application_licence_key

        application_licence_source: str | Unset = UNSET
        if not isinstance(self.application_licence_source, Unset):
            application_licence_source = self.application_licence_source.value

        subscription_id: None | str | Unset
        if isinstance(self.subscription_id, Unset):
            subscription_id = UNSET
        elif isinstance(self.subscription_id, UUID):
            subscription_id = str(self.subscription_id)
        else:
            subscription_id = self.subscription_id

        trial_id: None | str | Unset
        if isinstance(self.trial_id, Unset):
            trial_id = UNSET
        elif isinstance(self.trial_id, UUID):
            trial_id = str(self.trial_id)
        else:
            trial_id = self.trial_id

        region = self.region

        cdn_vendor = self.cdn_vendor

        dns_vendor = self.dns_vendor

        use_own_dns = self.use_own_dns

        cdn_tier = self.cdn_tier

        cdn_account_id = self.cdn_account_id

        schedule: str | Unset = UNSET
        if not isinstance(self.schedule, Unset):
            schedule = self.schedule.value

        canonical_host: str | Unset = UNSET
        if not isinstance(self.canonical_host, Unset):
            canonical_host = self.canonical_host.value

        create_mailbox = self.create_mailbox

        site_title = self.site_title

        site_tagline = self.site_tagline

        site_mode: dict[str, Any] | None | Unset
        if isinstance(self.site_mode, Unset):
            site_mode = UNSET
        elif isinstance(self.site_mode, SetSiteModeRequest):
            site_mode = self.site_mode.to_dict()
        else:
            site_mode = self.site_mode

        force_https = self.force_https

        plugins: list[str] | Unset = UNSET
        if not isinstance(self.plugins, Unset):
            plugins = self.plugins

        theme = self.theme

        random_theme = self.random_theme

        wordpress_set_id: None | str | Unset
        if isinstance(self.wordpress_set_id, Unset):
            wordpress_set_id = UNSET
        elif isinstance(self.wordpress_set_id, UUID):
            wordpress_set_id = str(self.wordpress_set_id)
        else:
            wordpress_set_id = self.wordpress_set_id

        wp_locale = self.wp_locale

        wp_admin_username = self.wp_admin_username

        wp_admin_email = self.wp_admin_email

        wp_table_prefix = self.wp_table_prefix

        wp_version = self.wp_version

        drupal_major: int | None | Unset
        if isinstance(self.drupal_major, Unset):
            drupal_major = UNSET
        else:
            drupal_major = self.drupal_major

        footprint_acknowledged = self.footprint_acknowledged

        deploy_target = self.deploy_target

        panel_connection_id: None | str | Unset
        if isinstance(self.panel_connection_id, Unset):
            panel_connection_id = UNSET
        elif isinstance(self.panel_connection_id, UUID):
            panel_connection_id = str(self.panel_connection_id)
        else:
            panel_connection_id = self.panel_connection_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_line": product_line,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if primary_domain is not UNSET:
            field_dict["primary_domain"] = primary_domain
        if parent_site_id is not UNSET:
            field_dict["parent_site_id"] = parent_site_id
        if ai_build_id is not UNSET:
            field_dict["ai_build_id"] = ai_build_id
        if temporary_domain is not UNSET:
            field_dict["temporary_domain"] = temporary_domain
        if name is not UNSET:
            field_dict["name"] = name
        if source is not UNSET:
            field_dict["source"] = source
        if blueprint_id is not UNSET:
            field_dict["blueprint_id"] = blueprint_id
        if site_blueprint_id is not UNSET:
            field_dict["site_blueprint_id"] = site_blueprint_id
        if stack_type is not UNSET:
            field_dict["stack_type"] = stack_type
        if runtime is not UNSET:
            field_dict["runtime"] = runtime
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if application is not UNSET:
            field_dict["application"] = application
        if application_licence_key is not UNSET:
            field_dict["application_licence_key"] = application_licence_key
        if application_licence_source is not UNSET:
            field_dict["application_licence_source"] = application_licence_source
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if trial_id is not UNSET:
            field_dict["trial_id"] = trial_id
        if region is not UNSET:
            field_dict["region"] = region
        if cdn_vendor is not UNSET:
            field_dict["cdn_vendor"] = cdn_vendor
        if dns_vendor is not UNSET:
            field_dict["dns_vendor"] = dns_vendor
        if use_own_dns is not UNSET:
            field_dict["use_own_dns"] = use_own_dns
        if cdn_tier is not UNSET:
            field_dict["cdn_tier"] = cdn_tier
        if cdn_account_id is not UNSET:
            field_dict["cdn_account_id"] = cdn_account_id
        if schedule is not UNSET:
            field_dict["schedule"] = schedule
        if canonical_host is not UNSET:
            field_dict["canonical_host"] = canonical_host
        if create_mailbox is not UNSET:
            field_dict["create_mailbox"] = create_mailbox
        if site_title is not UNSET:
            field_dict["site_title"] = site_title
        if site_tagline is not UNSET:
            field_dict["site_tagline"] = site_tagline
        if site_mode is not UNSET:
            field_dict["site_mode"] = site_mode
        if force_https is not UNSET:
            field_dict["force_https"] = force_https
        if plugins is not UNSET:
            field_dict["plugins"] = plugins
        if theme is not UNSET:
            field_dict["theme"] = theme
        if random_theme is not UNSET:
            field_dict["random_theme"] = random_theme
        if wordpress_set_id is not UNSET:
            field_dict["wordpress_set_id"] = wordpress_set_id
        if wp_locale is not UNSET:
            field_dict["wp_locale"] = wp_locale
        if wp_admin_username is not UNSET:
            field_dict["wp_admin_username"] = wp_admin_username
        if wp_admin_email is not UNSET:
            field_dict["wp_admin_email"] = wp_admin_email
        if wp_table_prefix is not UNSET:
            field_dict["wp_table_prefix"] = wp_table_prefix
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if drupal_major is not UNSET:
            field_dict["drupal_major"] = drupal_major
        if footprint_acknowledged is not UNSET:
            field_dict["footprint_acknowledged"] = footprint_acknowledged
        if deploy_target is not UNSET:
            field_dict["deploy_target"] = deploy_target
        if panel_connection_id is not UNSET:
            field_dict["panel_connection_id"] = panel_connection_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.set_site_mode_request import SetSiteModeRequest  # noqa: PLC0415

        d = dict(src_dict)
        product_line = d.pop("product_line")

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        primary_domain = d.pop("primary_domain", UNSET)

        def _parse_parent_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                parent_site_id_type_0 = UUID(data)

                return parent_site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        parent_site_id = _parse_parent_site_id(d.pop("parent_site_id", UNSET))

        def _parse_ai_build_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ai_build_id_type_0 = UUID(data)

                return ai_build_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        ai_build_id = _parse_ai_build_id(d.pop("ai_build_id", UNSET))

        temporary_domain = d.pop("temporary_domain", UNSET)

        name = d.pop("name", UNSET)

        _source = d.pop("source", UNSET)
        source: SiteSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = SiteSource(_source)

        def _parse_blueprint_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blueprint_id_type_0 = UUID(data)

                return blueprint_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        blueprint_id = _parse_blueprint_id(d.pop("blueprint_id", UNSET))

        def _parse_site_blueprint_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_blueprint_id_type_0 = UUID(data)

                return site_blueprint_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_blueprint_id = _parse_site_blueprint_id(d.pop("site_blueprint_id", UNSET))

        _stack_type = d.pop("stack_type", UNSET)
        stack_type: StackType | Unset
        if isinstance(_stack_type, Unset):
            stack_type = UNSET
        else:
            stack_type = StackType(_stack_type)

        _runtime = d.pop("runtime", UNSET)
        runtime: Runtime | Unset
        if isinstance(_runtime, Unset):
            runtime = UNSET
        else:
            runtime = Runtime(_runtime)

        php_version = d.pop("php_version", UNSET)

        application = d.pop("application", UNSET)

        application_licence_key = d.pop("application_licence_key", UNSET)

        _application_licence_source = d.pop("application_licence_source", UNSET)
        application_licence_source: SiteCreateApplicationLicenceSource | Unset
        if isinstance(_application_licence_source, Unset):
            application_licence_source = UNSET
        else:
            application_licence_source = SiteCreateApplicationLicenceSource(_application_licence_source)

        def _parse_subscription_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subscription_id_type_0 = UUID(data)

                return subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        subscription_id = _parse_subscription_id(d.pop("subscription_id", UNSET))

        def _parse_trial_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_id_type_0 = UUID(data)

                return trial_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        trial_id = _parse_trial_id(d.pop("trial_id", UNSET))

        region = d.pop("region", UNSET)

        cdn_vendor = d.pop("cdn_vendor", UNSET)

        dns_vendor = d.pop("dns_vendor", UNSET)

        use_own_dns = d.pop("use_own_dns", UNSET)

        cdn_tier = d.pop("cdn_tier", UNSET)

        cdn_account_id = d.pop("cdn_account_id", UNSET)

        _schedule = d.pop("schedule", UNSET)
        schedule: SiteCreateSchedule | Unset
        if isinstance(_schedule, Unset):
            schedule = UNSET
        else:
            schedule = SiteCreateSchedule(_schedule)

        _canonical_host = d.pop("canonical_host", UNSET)
        canonical_host: SiteCreateCanonicalHost | Unset
        if isinstance(_canonical_host, Unset):
            canonical_host = UNSET
        else:
            canonical_host = SiteCreateCanonicalHost(_canonical_host)

        create_mailbox = d.pop("create_mailbox", UNSET)

        site_title = d.pop("site_title", UNSET)

        site_tagline = d.pop("site_tagline", UNSET)

        def _parse_site_mode(data: object) -> None | SetSiteModeRequest | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                site_mode_type_1 = SetSiteModeRequest.from_dict(data)

                return site_mode_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SetSiteModeRequest | Unset, data)

        site_mode = _parse_site_mode(d.pop("site_mode", UNSET))

        force_https = d.pop("force_https", UNSET)

        plugins = cast(list[str], d.pop("plugins", UNSET))

        theme = d.pop("theme", UNSET)

        random_theme = d.pop("random_theme", UNSET)

        def _parse_wordpress_set_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                wordpress_set_id_type_0 = UUID(data)

                return wordpress_set_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        wordpress_set_id = _parse_wordpress_set_id(d.pop("wordpress_set_id", UNSET))

        wp_locale = d.pop("wp_locale", UNSET)

        wp_admin_username = d.pop("wp_admin_username", UNSET)

        wp_admin_email = d.pop("wp_admin_email", UNSET)

        wp_table_prefix = d.pop("wp_table_prefix", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        def _parse_drupal_major(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        drupal_major = _parse_drupal_major(d.pop("drupal_major", UNSET))

        footprint_acknowledged = d.pop("footprint_acknowledged", UNSET)

        deploy_target = d.pop("deploy_target", UNSET)

        def _parse_panel_connection_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                panel_connection_id_type_0 = UUID(data)

                return panel_connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        panel_connection_id = _parse_panel_connection_id(d.pop("panel_connection_id", UNSET))

        site_create = cls(
            product_line=product_line,
            org_id=org_id,
            primary_domain=primary_domain,
            parent_site_id=parent_site_id,
            ai_build_id=ai_build_id,
            temporary_domain=temporary_domain,
            name=name,
            source=source,
            blueprint_id=blueprint_id,
            site_blueprint_id=site_blueprint_id,
            stack_type=stack_type,
            runtime=runtime,
            php_version=php_version,
            application=application,
            application_licence_key=application_licence_key,
            application_licence_source=application_licence_source,
            subscription_id=subscription_id,
            trial_id=trial_id,
            region=region,
            cdn_vendor=cdn_vendor,
            dns_vendor=dns_vendor,
            use_own_dns=use_own_dns,
            cdn_tier=cdn_tier,
            cdn_account_id=cdn_account_id,
            schedule=schedule,
            canonical_host=canonical_host,
            create_mailbox=create_mailbox,
            site_title=site_title,
            site_tagline=site_tagline,
            site_mode=site_mode,
            force_https=force_https,
            plugins=plugins,
            theme=theme,
            random_theme=random_theme,
            wordpress_set_id=wordpress_set_id,
            wp_locale=wp_locale,
            wp_admin_username=wp_admin_username,
            wp_admin_email=wp_admin_email,
            wp_table_prefix=wp_table_prefix,
            wp_version=wp_version,
            drupal_major=drupal_major,
            footprint_acknowledged=footprint_acknowledged,
            deploy_target=deploy_target,
            panel_connection_id=panel_connection_id,
        )

        site_create.additional_properties = d
        return site_create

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
