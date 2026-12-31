from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.runtime import Runtime
from ..models.site_deletion_state import SiteDeletionState
from ..models.site_enforcement_error import SiteEnforcementError
from ..models.site_migration_hold import SiteMigrationHold
from ..models.site_source import SiteSource
from ..models.site_status import SiteStatus
from ..models.site_status_reason import SiteStatusReason
from ..models.stack_type import StackType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_disk import SiteDisk
    from ..models.site_domain_pointing_type_0 import SiteDomainPointingType0
    from ..models.site_install_state import SiteInstallState
    from ..models.site_provider_refusal import SiteProviderRefusal
    from ..models.site_seo_summary import SiteSeoSummary
    from ..models.site_server import SiteServer
    from ..models.site_site_mode_type_0 import SiteSiteModeType0


T = TypeVar("T", bound="Site")


@_attrs_define
class Site:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str): Product line code this site belongs to. Example: footprint_free.
        source (SiteSource): Where a site's initial content came from.

            `blueprint` is a fresh site off one of our published stack recipes. `site_blueprint` is a copy of one of the
            **customer's own** built sites, restored from a template they captured (`GET /v1/site-blueprints`) — a different
            feature that unfortunately shares a word, so the two values are deliberately distinct. `migrate` and `wayback`
            are accepted on rows that already carry them but are only offered for creation where the import feature is
            enabled.
        primary_domain (str): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a real top-
            level domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also accepted).
            Example: acme.example.com.
        stack_type (StackType): The application stack a site runs.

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
        runtime (Runtime): The runtime the web server serves the site with. `node`, `python` and `ruby` are long-lived
            application processes the web server itself runs; `dotnet` is one the platform supervises and the web server
            proxies to.
        status (SiteStatus): A site's lifecycle state. A newly created site is `pending` until the provisioning workflow
            picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs — states a site is put into because of a
            signal about it, rather than points in its own lifecycle. A `restricted` site **is still serving**: it has lost
            outbound mail, cron and every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is offline **and**
            execution-disabled, with its files held as evidence — used for a confirmed compromise, and reached immediately
            for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: reverses quarantine after
            "cleanup **and review**", and the next clean scan completes the promotion.
        server (SiteServer): Which server the site runs on (D43). `kind` decides how to label it: `fleet` — our shared
            server, labelled from `region` + `number` ("Helsinki server 1"); `own` — the customer's own server, `name` is
            the label they gave it; `panel` — the customer's connected control panel, `name` is its label (or host); `edge`
            — our static edge network; `external` — hosted elsewhere and only watched; `unplaced` — not placed on a server
            yet; `managed` — managed hosting described by `deploy_target`. `key` is the value for `listSites?server=`.
        disk (SiteDisk): The newest stored disk reading against the site's effective allowance (base plus live grants).
            `used_mb` is null when the site has never been measured — never 0. `limit_mb` is null when the site has no disk
            allowance (unlimited).
        created_at (datetime.datetime):
        blueprint_not_started (bool | Unset): Only in the answer to creating a site with `site_blueprint_id`, and only
            when the blueprint could not be started. The site itself is created; put the blueprint on it again with `POST
            /v1/sites/{id}/site-blueprint-deploy`.
        blueprint_id (None | Unset | UUID): The exact blueprint version the site was built from; null for imports.
        subscription_id (None | Unset | UUID): The subscription entitling this site; null while unassigned.
        plan_code (None | str | Unset): Stable code of the plan behind this site's subscription (e.g. `pbn_25`); null
            when the site has no subscription. Use this, not `plan_name`, for filters, saved views and support references —
            the name is marketing copy and can change without the offer changing. Example: pbn_25.
        plan_name (None | str | Unset): Display name of the plan behind this site's subscription; null when the site has
            no subscription (a real state — a trial, an internal site, or a site provisioned before its order — not an
            error). Example: PBN 25.
        site_mode (None | SiteSiteModeType0 | Unset): The site is showing its coming-soon or maintenance page instead of
            the site. `null` when the site is live (and on responses that do not compute it, such as create). Filled for a
            whole list page in one query. The full settings are `GET /v1/sites/{siteId}/site-mode`.
        domain_pointing (None | SiteDomainPointingType0 | Unset): **Whether this site's domain actually reaches us** —
            the compact form, for the row. `null` means we have never measured it, which a client renders as no badge rather
            than a healthy one: a tick we have not earned is the defect this field exists to remove.

            The full answer, with the exact records or nameservers to set and what we observed, is `GET
            /v1/sites/{siteId}/domain-pointing`. It is not inlined here because a 50-row page must not carry a nameserver
            list.

            ⛔ Distinct from the domain's lifecycle `status`. `connected` means the customer brought their own domain; it has
            never meant a visitor arrives.
        seo (None | SiteSeoSummary | Unset): **This site's search-index status and authority metrics, on the list row.**

            The same readings `GET /v1/sites/{siteId}/index-check` and `/seo-metrics` return for one site, computed for a
            whole page at once so a customer can see which of their sites are not indexed without opening each one. Never
            triggers a provider lookup — both seams bill per call, so the list serves stored readings and freshness comes
            from the scheduled sweeps.

            ⛔ `null` means **this response did not compute a summary** (a create response), not "no data". `GET
            /v1/sites/{siteId}` computes it too (CONNECTED-SITES r5), so the detail page shows Ahrefs DR, Moz DA / PA / Spam
            Score and search traffic. "No data" is `index_state: never_checked` / `seo_state: never_fetched`. A client that
            renders null as "nothing yet" says the same thing about a page it failed to load.
        parent_site_id (None | Unset | UUID): The site this one is a standalone subdomain of (1105#32 C), or null. Site
            lists group a child under its parent from this field. Cleared when either site moves to another organisation or
            the parent is removed.
        preview_only (bool | Unset): True while the site answers only on a platform preview hostname. Paid per-site
            checks (SEO authority, index and AI visibility) start once the customer adds their own domain; the dashboard
            shows that instead of an empty panel. Same predicate the billed sweeps use.
        dns_not_pointed (bool | Unset): True when our serving check found that visitors to this site's domain do not
            reach our servers (the domain's DNS points somewhere else, or nowhere). The site itself is running; the
            dashboard shows "DNS not pointed to us" with the steps to fix it instead of a plain "Active".
        migration_hold (SiteMigrationHold | Unset): Why traffic for this site's domain is held back while it is the
            target of a move. `none` = not held. `move_in_progress` = a move is running; the switch-over publishes the
            domain. `moves_ended_points_elsewhere` = every move into this site has ended and the domain still points at the
            old host, so we do not take its traffic; point the domain at our nameservers or start a new move.
            `waits_for_your_switch` = the website is copied, but the domain publishes no MX record, so its email would move
            with the web address; `switchSiteAddress` goes ahead, and we switch by ourselves once the domain has an MX
            record.
        name (str | Unset): Human label for the site; defaults to the primary domain. Example: Acme Marketing Site.
        php_version (str | Unset): The PHP version this site is pinned to, or `""` when it follows the product line's
            current default. Echoed so a caller can confirm the choice it just made on create — without it, `POST /v1/sites`
            accepted a `php_version` that no response ever mentioned again. It is the **desired** state, not proof the box
            has switched; `GET /v1/sites/{siteId}/php-version` resolves the effective version (this value, or the line
            default) and lists what it may change to. Example: 8.4.
        status_reason (None | SiteStatusReason | Unset): Why the site is in that status. **Null on any healthy site**,
            and cleared the moment the site leaves `failed` — a reason that outlives its failure reads to the customer as
            current.
        failed_step (str | Unset): WHERE provisioning failed — the saga step that was running when it did, as a
            `SiteFailedStep` code the client localises, or `""` when the site is not `failed` (cleared in the same write
            that clears `status_reason`) or failed before this was recorded. Answers the customer's "how far did it get?"
            without a sentence composed in the engine. Example: dns.
        failed_activity (str | Unset): The activity that refused, by the name the worker registered it under
            (`create_dns_zone`, `verify_site_serving`). An identifier of ours, never the vendor's message, so it is safe on
            a customer response and is what an operator needs to open the right subsystem, which a row saying only
            `provisioning_failed` never could. `""` under the same rules as `failed_step`. Example: create_dns_zone.
        install (None | SiteInstallState | Unset): Row 45: what the installing screen may honestly say, and whether
            Retry is valid - the same answer `retrySiteProvisioning` enforces. `null` unless the site is `pending`,
            `provisioning` or `failed`.
        provider_refusal (None | SiteProviderRefusal | Unset): A DNS or CDN provider REFUSED this domain - normal, and
            the customer's to route around. `null` unless the site is `failed` on a refusal. The site shows "<network> would
            not accept <domain> - choose another network", lists the networks `getSiteProviderOptions` offers minus the
            refusing one, and one click calls `retrySiteProvisioning` with the chosen `cdn_vendor` / `dns_vendor`. Codes
            only, never the provider's text.
        provisioning_started_at (datetime.datetime | None | Unset): When the site last ENTERED `provisioning` - the
            start of the current build attempt, so a retried site's elapsed time and "taking longer than expected" count
            from the retry, not from `created_at`. A site's FIRST build that begins within 10 minutes of its create starts
            at `created_at`, so the clock a new site shows never moves backwards. `null` on a site that has not entered
            provisioning since this field was added; clients fall back to `created_at`.
        enforcement_error (SiteEnforcementError | Unset): Why the enforcement rung this site is on (suspended,
            restricted, quarantined, or a resume from one) was **not confirmed by its box**. `""` when the last rung change
            was confirmed. A stop the box did not confirm is still recorded as stopped, because enforcement fails safe
            towards not serving, and this field is what stops anyone reading that status as verified. It clears on the next
            change the box confirms. A code the client localises, never vendor text.
        region (str | Unset): Where the site is running. On our own fleet this is the region of the box the site is
            **placed on**, not the region asked for at create time — the two can disagree when placement moves (pool
            exhaustion, a re-place after a failure), and reporting the stored request told a customer their site was in
            Falkenstein while it served from Nuremberg. Empty until the site is placed, where the stored value is the
            customer's own request and is echoed instead. For a site on the resold range this is the **data centre code**
            the customer chose (`lhr`), which is why `createSite` accepts it and validates it against the locations
            `listHostingLocations` offers. Example: nbg1.
        cdn_vendor (str | Unset): The CDN vendor this site was pinned to, or `""` when the footprint balancer chooses
            (the default, and the only value on a managed line). This is the customer's own choice echoed back — never the
            resolved account, which stays undisclosed on a managed line. Example: bunnycdn.
        dns_vendor (str | Unset): The DNS vendor this site's zone was pinned to, or `""` when the footprint balancer
            chooses. Example: bunny_dns.
        deploy_target (str | Unset): Where the site actually runs — `fleet`, `cf_pages`, `own_cloud`, and so on (see
            `DeployTarget`). Empty when it has not been decided. A machine identifier the client localises, never rendered
            raw. It names a *kind* of platform rather than a box, so unlike the fleet worker it leaks no co-tenancy; the
            client needs it to know whether a site has a hosting control surface at all. Example: fleet.
        panel_connection_id (None | Unset | UUID): **Which control panel this site's subscription lives on** — the
            `PanelConnection` from `GET /v1/panels/connections`. Set only when `deploy_target` is `plesk`; **null for every
            other target**, which is almost every site on the platform.

            ⭐ Exposed because it is the only thing that makes a panel site *addressable*. A fleet site names its machine
            through the worker it is placed on and a resold site is found by a reseller-wide package search; a panel box is
            neither — it is one host among however many that organization has connected, reachable only by the credential
            stored against **this** connection. A client rendering a panel site's controls has to know which panel to send
            the customer to, and there is no second way to derive it.

            ⛔ It is an id, not a co-tenancy leak: it names a panel the caller's own organization already connected and can
            already list. It never names one of our fleet boxes — `worker_id` stays unexposed for the reason the schema
            comment above gives.
        deletion_state (SiteDeletionState | Unset): Whether this site is on its way out. The same five values as
            `SiteDeletion.state`, reused verbatim so a list chip and the danger zone cannot disagree inside one screen.

            ⛔ **An axis of its own — do NOT fold it into `status`.** `status: deleting` means a teardown workflow is
            running; `deletion_state: scheduled` means a request is armed and the site is **still serving**, for the
            remainder of its grace period. Measured on production 2026-08-21: eight sites read `status: deleting`, while two
            freshly-scheduled ones read `status: failed`. A renderer that treats the two as one axis is wrong in both
            directions.

            Before this field a scheduled site read `active` on every customer surface and then silently vanished at the end
            of its grace period; the only endpoint that knew was `GET /v1/sites/{siteId}/deletion`, and the only action that
            revealed it was a second `DELETE`, which errors. Example: scheduled.
        deletion_scheduled_for (datetime.datetime | None | Unset): When the teardown fires. Null unless a deletion is
            armed or running. Stored when the request is made rather than recomputed from the grace period, so a countdown
            already shown to a customer cannot move under them. Example: 2026-08-28T09:14:00Z.
        updated_at (datetime.datetime | Unset):
        compute_server_id (None | Unset | UUID): The customer's own server (`GET /v1/compute/servers/{serverId}`) this
            site runs on, or null for a site on shared hosting. On a managed server the site's email runs on that server
            (included, unlimited mailboxes, spam filtering), and staging and clones are built on it too.
        server_removed (bool | Unset): True when the cloud server this site ran on has been removed (destroyed by us,
            not a connected server). Nothing on such a site can be changed any more: every panel action answers `409
            SITE_SERVER_GONE`, and the site leaves with its usual deletion grace (`deletion_scheduled_for`). The dashboard
            says so on the site page and hides the actions that cannot work. False for a site on shared hosting.
        wordpress_removed (bool | Unset): True when the site was built as WordPress and our last reading proved that
            WordPress is no longer in its folder while the site itself answers: the customer removed it or put another
            application in its place. The dashboard then shows it as a PHP application and offers no WordPress login. False
            when the reading could not be taken. A restore of WordPress sets it back with the next reading, which the
            restore asks for.
        application_name (None | str | Unset): The application this site runs, by its proper name (`Joomla`, `Drupal`,
            `Node.js`, `WordPress`), or null where the stack names none (static HTML, plain PHP). A non-WordPress site on a
            line whose name says WordPress is shown under "Zinn® Managed <application_name>" (or "Zinn® Managed Hosting"
            when null), never under the WordPress line name.
    """

    id: UUID
    org_id: UUID
    product_line: str
    source: SiteSource
    primary_domain: str
    stack_type: StackType
    runtime: Runtime
    status: SiteStatus
    server: SiteServer
    disk: SiteDisk
    created_at: datetime.datetime
    blueprint_not_started: bool | Unset = UNSET
    blueprint_id: None | Unset | UUID = UNSET
    subscription_id: None | Unset | UUID = UNSET
    plan_code: None | str | Unset = UNSET
    plan_name: None | str | Unset = UNSET
    site_mode: None | SiteSiteModeType0 | Unset = UNSET
    domain_pointing: None | SiteDomainPointingType0 | Unset = UNSET
    seo: None | SiteSeoSummary | Unset = UNSET
    parent_site_id: None | Unset | UUID = UNSET
    preview_only: bool | Unset = UNSET
    dns_not_pointed: bool | Unset = UNSET
    migration_hold: SiteMigrationHold | Unset = UNSET
    name: str | Unset = UNSET
    php_version: str | Unset = UNSET
    status_reason: None | SiteStatusReason | Unset = UNSET
    failed_step: str | Unset = UNSET
    failed_activity: str | Unset = UNSET
    install: None | SiteInstallState | Unset = UNSET
    provider_refusal: None | SiteProviderRefusal | Unset = UNSET
    provisioning_started_at: datetime.datetime | None | Unset = UNSET
    enforcement_error: SiteEnforcementError | Unset = UNSET
    region: str | Unset = UNSET
    cdn_vendor: str | Unset = UNSET
    dns_vendor: str | Unset = UNSET
    deploy_target: str | Unset = UNSET
    panel_connection_id: None | Unset | UUID = UNSET
    deletion_state: SiteDeletionState | Unset = UNSET
    deletion_scheduled_for: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    compute_server_id: None | Unset | UUID = UNSET
    server_removed: bool | Unset = UNSET
    wordpress_removed: bool | Unset = UNSET
    application_name: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_domain_pointing_type_0 import SiteDomainPointingType0  # noqa: PLC0415
        from ..models.site_install_state import SiteInstallState  # noqa: PLC0415
        from ..models.site_provider_refusal import SiteProviderRefusal  # noqa: PLC0415
        from ..models.site_seo_summary import SiteSeoSummary  # noqa: PLC0415
        from ..models.site_site_mode_type_0 import SiteSiteModeType0  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        product_line = self.product_line

        source = self.source.value

        primary_domain = self.primary_domain

        stack_type = self.stack_type.value

        runtime = self.runtime.value

        status = self.status.value

        server = self.server.to_dict()

        disk = self.disk.to_dict()

        created_at = self.created_at.isoformat()

        blueprint_not_started = self.blueprint_not_started

        blueprint_id: None | str | Unset
        if isinstance(self.blueprint_id, Unset):
            blueprint_id = UNSET
        elif isinstance(self.blueprint_id, UUID):
            blueprint_id = str(self.blueprint_id)
        else:
            blueprint_id = self.blueprint_id

        subscription_id: None | str | Unset
        if isinstance(self.subscription_id, Unset):
            subscription_id = UNSET
        elif isinstance(self.subscription_id, UUID):
            subscription_id = str(self.subscription_id)
        else:
            subscription_id = self.subscription_id

        plan_code: None | str | Unset
        if isinstance(self.plan_code, Unset):
            plan_code = UNSET
        else:
            plan_code = self.plan_code

        plan_name: None | str | Unset
        if isinstance(self.plan_name, Unset):
            plan_name = UNSET
        else:
            plan_name = self.plan_name

        site_mode: dict[str, Any] | None | Unset
        if isinstance(self.site_mode, Unset):
            site_mode = UNSET
        elif isinstance(self.site_mode, SiteSiteModeType0):
            site_mode = self.site_mode.to_dict()
        else:
            site_mode = self.site_mode

        domain_pointing: dict[str, Any] | None | Unset
        if isinstance(self.domain_pointing, Unset):
            domain_pointing = UNSET
        elif isinstance(self.domain_pointing, SiteDomainPointingType0):
            domain_pointing = self.domain_pointing.to_dict()
        else:
            domain_pointing = self.domain_pointing

        seo: dict[str, Any] | None | Unset
        if isinstance(self.seo, Unset):
            seo = UNSET
        elif isinstance(self.seo, SiteSeoSummary):
            seo = self.seo.to_dict()
        else:
            seo = self.seo

        parent_site_id: None | str | Unset
        if isinstance(self.parent_site_id, Unset):
            parent_site_id = UNSET
        elif isinstance(self.parent_site_id, UUID):
            parent_site_id = str(self.parent_site_id)
        else:
            parent_site_id = self.parent_site_id

        preview_only = self.preview_only

        dns_not_pointed = self.dns_not_pointed

        migration_hold: str | Unset = UNSET
        if not isinstance(self.migration_hold, Unset):
            migration_hold = self.migration_hold.value

        name = self.name

        php_version = self.php_version

        status_reason: None | str | Unset
        if isinstance(self.status_reason, Unset):
            status_reason = UNSET
        elif isinstance(self.status_reason, SiteStatusReason):
            status_reason = self.status_reason.value
        else:
            status_reason = self.status_reason

        failed_step = self.failed_step

        failed_activity = self.failed_activity

        install: dict[str, Any] | None | Unset
        if isinstance(self.install, Unset):
            install = UNSET
        elif isinstance(self.install, SiteInstallState):
            install = self.install.to_dict()
        else:
            install = self.install

        provider_refusal: dict[str, Any] | None | Unset
        if isinstance(self.provider_refusal, Unset):
            provider_refusal = UNSET
        elif isinstance(self.provider_refusal, SiteProviderRefusal):
            provider_refusal = self.provider_refusal.to_dict()
        else:
            provider_refusal = self.provider_refusal

        provisioning_started_at: None | str | Unset
        if isinstance(self.provisioning_started_at, Unset):
            provisioning_started_at = UNSET
        elif isinstance(self.provisioning_started_at, datetime.datetime):
            provisioning_started_at = self.provisioning_started_at.isoformat()
        else:
            provisioning_started_at = self.provisioning_started_at

        enforcement_error: str | Unset = UNSET
        if not isinstance(self.enforcement_error, Unset):
            enforcement_error = self.enforcement_error.value

        region = self.region

        cdn_vendor = self.cdn_vendor

        dns_vendor = self.dns_vendor

        deploy_target = self.deploy_target

        panel_connection_id: None | str | Unset
        if isinstance(self.panel_connection_id, Unset):
            panel_connection_id = UNSET
        elif isinstance(self.panel_connection_id, UUID):
            panel_connection_id = str(self.panel_connection_id)
        else:
            panel_connection_id = self.panel_connection_id

        deletion_state: str | Unset = UNSET
        if not isinstance(self.deletion_state, Unset):
            deletion_state = self.deletion_state.value

        deletion_scheduled_for: None | str | Unset
        if isinstance(self.deletion_scheduled_for, Unset):
            deletion_scheduled_for = UNSET
        elif isinstance(self.deletion_scheduled_for, datetime.datetime):
            deletion_scheduled_for = self.deletion_scheduled_for.isoformat()
        else:
            deletion_scheduled_for = self.deletion_scheduled_for

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        compute_server_id: None | str | Unset
        if isinstance(self.compute_server_id, Unset):
            compute_server_id = UNSET
        elif isinstance(self.compute_server_id, UUID):
            compute_server_id = str(self.compute_server_id)
        else:
            compute_server_id = self.compute_server_id

        server_removed = self.server_removed

        wordpress_removed = self.wordpress_removed

        application_name: None | str | Unset
        if isinstance(self.application_name, Unset):
            application_name = UNSET
        else:
            application_name = self.application_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "product_line": product_line,
                "source": source,
                "primary_domain": primary_domain,
                "stack_type": stack_type,
                "runtime": runtime,
                "status": status,
                "server": server,
                "disk": disk,
                "created_at": created_at,
            }
        )
        if blueprint_not_started is not UNSET:
            field_dict["blueprint_not_started"] = blueprint_not_started
        if blueprint_id is not UNSET:
            field_dict["blueprint_id"] = blueprint_id
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if plan_name is not UNSET:
            field_dict["plan_name"] = plan_name
        if site_mode is not UNSET:
            field_dict["site_mode"] = site_mode
        if domain_pointing is not UNSET:
            field_dict["domain_pointing"] = domain_pointing
        if seo is not UNSET:
            field_dict["seo"] = seo
        if parent_site_id is not UNSET:
            field_dict["parent_site_id"] = parent_site_id
        if preview_only is not UNSET:
            field_dict["preview_only"] = preview_only
        if dns_not_pointed is not UNSET:
            field_dict["dns_not_pointed"] = dns_not_pointed
        if migration_hold is not UNSET:
            field_dict["migration_hold"] = migration_hold
        if name is not UNSET:
            field_dict["name"] = name
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if status_reason is not UNSET:
            field_dict["status_reason"] = status_reason
        if failed_step is not UNSET:
            field_dict["failed_step"] = failed_step
        if failed_activity is not UNSET:
            field_dict["failed_activity"] = failed_activity
        if install is not UNSET:
            field_dict["install"] = install
        if provider_refusal is not UNSET:
            field_dict["provider_refusal"] = provider_refusal
        if provisioning_started_at is not UNSET:
            field_dict["provisioning_started_at"] = provisioning_started_at
        if enforcement_error is not UNSET:
            field_dict["enforcement_error"] = enforcement_error
        if region is not UNSET:
            field_dict["region"] = region
        if cdn_vendor is not UNSET:
            field_dict["cdn_vendor"] = cdn_vendor
        if dns_vendor is not UNSET:
            field_dict["dns_vendor"] = dns_vendor
        if deploy_target is not UNSET:
            field_dict["deploy_target"] = deploy_target
        if panel_connection_id is not UNSET:
            field_dict["panel_connection_id"] = panel_connection_id
        if deletion_state is not UNSET:
            field_dict["deletion_state"] = deletion_state
        if deletion_scheduled_for is not UNSET:
            field_dict["deletion_scheduled_for"] = deletion_scheduled_for
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if compute_server_id is not UNSET:
            field_dict["compute_server_id"] = compute_server_id
        if server_removed is not UNSET:
            field_dict["server_removed"] = server_removed
        if wordpress_removed is not UNSET:
            field_dict["wordpress_removed"] = wordpress_removed
        if application_name is not UNSET:
            field_dict["application_name"] = application_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_disk import SiteDisk  # noqa: PLC0415
        from ..models.site_domain_pointing_type_0 import SiteDomainPointingType0  # noqa: PLC0415
        from ..models.site_install_state import SiteInstallState  # noqa: PLC0415
        from ..models.site_provider_refusal import SiteProviderRefusal  # noqa: PLC0415
        from ..models.site_seo_summary import SiteSeoSummary  # noqa: PLC0415
        from ..models.site_server import SiteServer  # noqa: PLC0415
        from ..models.site_site_mode_type_0 import SiteSiteModeType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        product_line = d.pop("product_line")

        source = SiteSource(d.pop("source"))

        primary_domain = d.pop("primary_domain")

        stack_type = StackType(d.pop("stack_type"))

        runtime = Runtime(d.pop("runtime"))

        status = SiteStatus(d.pop("status"))

        server = SiteServer.from_dict(d.pop("server"))

        disk = SiteDisk.from_dict(d.pop("disk"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        blueprint_not_started = d.pop("blueprint_not_started", UNSET)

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

        def _parse_plan_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan_code = _parse_plan_code(d.pop("plan_code", UNSET))

        def _parse_plan_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan_name = _parse_plan_name(d.pop("plan_name", UNSET))

        def _parse_site_mode(data: object) -> None | SiteSiteModeType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                site_mode_type_0 = SiteSiteModeType0.from_dict(data)

                return site_mode_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteSiteModeType0 | Unset, data)

        site_mode = _parse_site_mode(d.pop("site_mode", UNSET))

        def _parse_domain_pointing(data: object) -> None | SiteDomainPointingType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                domain_pointing_type_0 = SiteDomainPointingType0.from_dict(data)

                return domain_pointing_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteDomainPointingType0 | Unset, data)

        domain_pointing = _parse_domain_pointing(d.pop("domain_pointing", UNSET))

        def _parse_seo(data: object) -> None | SiteSeoSummary | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                seo_type_0 = SiteSeoSummary.from_dict(data)

                return seo_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteSeoSummary | Unset, data)

        seo = _parse_seo(d.pop("seo", UNSET))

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

        preview_only = d.pop("preview_only", UNSET)

        dns_not_pointed = d.pop("dns_not_pointed", UNSET)

        _migration_hold = d.pop("migration_hold", UNSET)
        migration_hold: SiteMigrationHold | Unset
        if isinstance(_migration_hold, Unset):
            migration_hold = UNSET
        else:
            migration_hold = SiteMigrationHold(_migration_hold)

        name = d.pop("name", UNSET)

        php_version = d.pop("php_version", UNSET)

        def _parse_status_reason(data: object) -> None | SiteStatusReason | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_reason_type_0 = SiteStatusReason(data)

                return status_reason_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteStatusReason | Unset, data)

        status_reason = _parse_status_reason(d.pop("status_reason", UNSET))

        failed_step = d.pop("failed_step", UNSET)

        failed_activity = d.pop("failed_activity", UNSET)

        def _parse_install(data: object) -> None | SiteInstallState | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                install_type_1 = SiteInstallState.from_dict(data)

                return install_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteInstallState | Unset, data)

        install = _parse_install(d.pop("install", UNSET))

        def _parse_provider_refusal(data: object) -> None | SiteProviderRefusal | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                provider_refusal_type_1 = SiteProviderRefusal.from_dict(data)

                return provider_refusal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteProviderRefusal | Unset, data)

        provider_refusal = _parse_provider_refusal(d.pop("provider_refusal", UNSET))

        def _parse_provisioning_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                provisioning_started_at_type_0 = datetime.datetime.fromisoformat(data)

                return provisioning_started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        provisioning_started_at = _parse_provisioning_started_at(d.pop("provisioning_started_at", UNSET))

        _enforcement_error = d.pop("enforcement_error", UNSET)
        enforcement_error: SiteEnforcementError | Unset
        if isinstance(_enforcement_error, Unset):
            enforcement_error = UNSET
        else:
            enforcement_error = SiteEnforcementError(_enforcement_error)

        region = d.pop("region", UNSET)

        cdn_vendor = d.pop("cdn_vendor", UNSET)

        dns_vendor = d.pop("dns_vendor", UNSET)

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

        _deletion_state = d.pop("deletion_state", UNSET)
        deletion_state: SiteDeletionState | Unset
        if isinstance(_deletion_state, Unset):
            deletion_state = UNSET
        else:
            deletion_state = SiteDeletionState(_deletion_state)

        def _parse_deletion_scheduled_for(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deletion_scheduled_for_type_0 = datetime.datetime.fromisoformat(data)

                return deletion_scheduled_for_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        deletion_scheduled_for = _parse_deletion_scheduled_for(d.pop("deletion_scheduled_for", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        def _parse_compute_server_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                compute_server_id_type_0 = UUID(data)

                return compute_server_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        compute_server_id = _parse_compute_server_id(d.pop("compute_server_id", UNSET))

        server_removed = d.pop("server_removed", UNSET)

        wordpress_removed = d.pop("wordpress_removed", UNSET)

        def _parse_application_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        application_name = _parse_application_name(d.pop("application_name", UNSET))

        site = cls(
            id=id,
            org_id=org_id,
            product_line=product_line,
            source=source,
            primary_domain=primary_domain,
            stack_type=stack_type,
            runtime=runtime,
            status=status,
            server=server,
            disk=disk,
            created_at=created_at,
            blueprint_not_started=blueprint_not_started,
            blueprint_id=blueprint_id,
            subscription_id=subscription_id,
            plan_code=plan_code,
            plan_name=plan_name,
            site_mode=site_mode,
            domain_pointing=domain_pointing,
            seo=seo,
            parent_site_id=parent_site_id,
            preview_only=preview_only,
            dns_not_pointed=dns_not_pointed,
            migration_hold=migration_hold,
            name=name,
            php_version=php_version,
            status_reason=status_reason,
            failed_step=failed_step,
            failed_activity=failed_activity,
            install=install,
            provider_refusal=provider_refusal,
            provisioning_started_at=provisioning_started_at,
            enforcement_error=enforcement_error,
            region=region,
            cdn_vendor=cdn_vendor,
            dns_vendor=dns_vendor,
            deploy_target=deploy_target,
            panel_connection_id=panel_connection_id,
            deletion_state=deletion_state,
            deletion_scheduled_for=deletion_scheduled_for,
            updated_at=updated_at,
            compute_server_id=compute_server_id,
            server_removed=server_removed,
            wordpress_removed=wordpress_removed,
            application_name=application_name,
        )

        site.additional_properties = d
        return site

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
