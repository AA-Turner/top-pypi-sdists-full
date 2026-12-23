from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_operation import BulkOperation
from ..models.bulk_selector import BulkSelector

if TYPE_CHECKING:
    from ..models.bulk_job_preview_site import BulkJobPreviewSite


T = TypeVar("T", bound="BulkJobPreview")


@_attrs_define
class BulkJobPreview:
    """
    Attributes:
        operation (BulkOperation): What a bulk job does to each of its sites.

            ⛔ One job model with an operation discriminator, not eight job models. A selection, a frozen work-list, a
            durable pass and a per-site report is the same machine for all of them; eight models would give the estate eight
            previews, eight confirmations and eight report screens that could each drift from the others.

            **Platform reach differs by operation, and the difference is not cosmetic.** `featured_image_backfill` draws a
            featured image for every published post that has none and attaches it. ⛔ It is the only operation here that
            spends money **per item**: each image is a billed vendor call, so it asks whether the account may be spent on
            before it starts, counts the sites it skipped, and is bounded per site per run. That bound is a cost control —
            the remainder is reached by the next run, because a post that gains an image stops matching "posts with no
            featured image".

            `stack_apply`, `blueprint_apply`, `application_install`, `plugin_install`, `plugin_update` and `theme_install`
            need `wp-cli`, which exists only on Zinn®'s own fleet — a site on a resold managed package has no shell and
            records `unsupported`, not `failed`, because nothing went wrong and no retry can help. `plugin_activate`,
            `plugin_deactivate`, `plugin_remove`, `core_update` and `wp_search_replace` work on managed hosting and on the
            fleet alike.

            `wp_search_replace` rewrites every occurrence of a string across each selected site's WordPress database —
            serialised options, post meta and post content alike. ⛔ It is the only operation here that **nothing on this
            platform can undo**: a removed plugin can be reinstalled, a rewritten database can be restored only from the
            customer's own backup. It therefore always requires the typed confirmation, however few sites are selected, and
            the caller should tell the customer to take a backup first. `search` must not be empty — an empty term's
            behaviour is undefined and its blast radius is every row — while an empty `replace` is accepted, because
            deleting a string across the estate ("strip this tracking snippet out of every site") is a real instruction and
            not a missing argument.

            `application_install` installs WordPress itself onto sites that have an account but no application, so a batch
            of bare sites comes up serving. It is safe to re-run: both fleet drivers short-circuit on `wp core is-
            installed`, so a site that is already serving is left exactly as it is. ⛔ It is fenced to the fleet for that
            reason and not merely for wp-cli — the platform's one-click installer is POSTed to unconditionally and what it
            does to a package that already has WordPress on it has never been measured here. It always requires the typed
            confirmation, however few sites are selected, because the act creates a database and an administrator account on
            every site it touches.

            `wp_auto_updates` sets WordPress's own automatic updates on every selected WordPress site through the same
            update-policy service `PUT /v1/sites/{id}/wordpress/update-policy` uses, so the bulk path stores, applies and
            re-reads exactly like one site at a time.

            `hardening_apply` applies the Security card's one-click measures on every selected WordPress site through the
            same service `POST /v1/sites/{siteId}/wordpress/hardening-batch` uses: it reads each site first, applies only
            what the site still lacks (optionally narrowed to `params.measures`) and records what each measure overwrote, so
            `hardening_revert` puts back exactly that and undoes only measures applied from this panel. Both need
            `sites.panel_access`, run on our own fleet only (`unsupported_platform` elsewhere) and always ask for the typed
            confirmation. The preview rows carry the score kept from each site's last Security read: `current` `X/Y` and
            `will_be` `(X+fixable)/Y` (`unknown` when never read), and for revert the count of measures applied from this
            panel and `0`.

            **Site actions (V1 parity, row 122) work on every product line, not only WordPress.** Each is the per-site
            control the customer already has, run over a selection by this same durable job, and each demands exactly the
            permission(s) its single-site endpoint demands — `country_lock` needs both `hosting.cdn.manage` and
            `sites.panel_access`, as `SiteGeoRestrictionView` does. `site_delete` schedules deletion with the normal grace
            period (cancellable from the deleted-sites list) and always requires the typed confirmation; so do
            `country_lock` and `malware_clean`. `site_keep` cancels each site's scheduled deletion, exactly as `DELETE
            /v1/sites/{siteId}/deletion` does (same `sites.delete` key, no typed confirmation): a stopped delete job is
            undone in one go, and a site with no deletion scheduled is already kept (`not_scheduled`, a final answer that is
            not retried). `php_version` switches PHP sites to one of the line's allowed versions (`not_php` otherwise; a
            site whose line does not offer the chosen version is `php_not_offered` at preview and is never enrolled, unless
            it already runs that version); `force_https` and `canonical_www` set the canonical-host plan; `cdn_purge` clears
            the CDN cache (`no_cdn` when the site has none); `clear_ip_blocks` removes every blocked IP address from each
            site, needs `sites.restart` and always asks for the typed confirmation; `malware_scan` queues a scan and
            `malware_clean` a clean (`needs_addon` when the cleaner add-on is not held).

            `cdn_move` and `dns_move` start the same move the site's CDN tab (`POST /v1/sites/{siteId}/cdn/swap`) and DNS
            tab (`POST /v1/sites/{siteId}/dns/move`) start, through the same guards. `cdn_move` takes `params.to_kind`
            `platform` (optionally `params.to_vendor`, one pool network) or `own` with `params.to_account_id`, plus
            `params.footprint_acknowledged`; `passthrough` is not offered in bulk because its target differs per site.
            `dns_move` takes `params.to_vendor`, a free provider only (a paid provider needs its purchase). An item succeeds
            when the move has started; a site already there is `already_set`; any refusal of the single-site door is
            `refused` with its sentence. `redirect_add` (`hosting.cdn.manage`) adds one redirect, shaped like the Redirects
            card's rule: `params.path` (starts with /), `params.target`, `params.match` `exact` | `prefix`, `params.status`
            301 | 302 | 307 | 308, `params.keep_query`; a site on our edge gets it at the edge zone, any other in its origin
            `.htaccess`. `error_page_set` (`hosting.php.manage`) sets one custom error page: `params.code` (400, 401, 403,
            404, 500, 502 or 503) and `params.path` (a page inside the site). A bad value is refused
            `refusal.bulk.redirectInvalid` / `refusal.bulk.errorPageInvalid`; a site that already has it is `already_set`.
            Page Rules have no bulk create on purpose (Cloudflare is retiring them). `scheduled_task_add`
            (`sites.panel_access`) adds one scheduled task, shaped like the Scheduled tasks card's body: `params.name`,
            `params.kind` `command` | `php` | `url` | `wpcron`, `params.target` (not needed for `wpcron`), `params.schedule`
            (five cron fields), `params.email_output` (optional) and `params.enabled`. A bad shape is refused
            `refusal.bulk.scheduledTaskInvalid`; a site that refuses it (plan, kind not offered, too often, a limit reached)
            is `refused` with the card's own sentence; a site that already has the same task (name, kind and target) is
            `already_set`. `surge_boost_set` (`sites.panel_access` and `billing.payment.manage`, the surge boost card's PUT)
            sets up surge boost on every selected site: `params.enabled` (boolean), `params.level` (1, 2 or 3) and
            `params.monthly_cap_usd_cents` (integer). A bad shape is refused `refusal.bulk.surgeBoostInvalid`; a site not
            offered boost or a cap outside the approved range is `refused` with the card's sentence; a site already set up
            the same way is `already_set`. Nothing is charged by the set-up. `storage_pack_buy` (`billing.payment.manage`,
            typed confirmation, the storage card's buy) adds one storage pack to every selected site: `params.pack_code`,
            `params.currency` and `params.expected_totals` (site id -> the integer first charge in minor units the reader
            was shown). A site whose first charge moved since the preview is `refused` `refusal.commerce.totalChanged`
            before any order is placed; a site whose account cannot pay unattended is `refused`
            `refusal.apiDefault.storagePackPaymentRequired` and nothing is charged. `build_env_update`
            (`hosting.deploy.manage`, the Build variables card's write) sets or removes build variables on every selected
            site: `params.set` (name -> value) and `params.remove` (names). The VALUES are staged in the secret store when
            the job is created and deleted when it finishes; the job's stored `params` hold only `names`, `remove` and an
            opaque `stage_ref`, so no read ever returns a value. A name not given is left untouched. Bad names or values are
            refused `refusal.bulk.buildEnvInvalid`; a site that has no build variables (not edge-hosted, not an application
            on our servers) is skipped `not_buildable`. Not undoable, and a finished job cannot be retried
            (`refusal.bulk.buildEnvStagedGone`): start a new one. Example: plugin_install.
        selector (BulkSelector): Which sites a job targets.

            ⛔ There is no `all`. A job belongs to exactly one organization and `all` would span every tenant on the
            platform; the fleet-wide act is a staff operation and stays on `startPluginRollout`. `product_line`, `org` and
            `group` are resolved **server-side**, which is the honest way to say "everything matching" — a client-side
            "select all" can only ever mean the rows it has loaded.

            ⭐ `group` is a customer's own segment of their network (`/v1/site-groups`), and it is the selector a footprint-
            free operator actually thinks in: at PBN scale nobody acts on *a site*, they act on a segment. Resolving it here
            rather than in the client is what makes a group of any size actionable — a caller that had to enumerate the
            membership first is bounded by `listSiteGroupSites`' own page cap, and would silently cover a prefix of a large
            group.

            ⭐ `filter` is *"select all N sites matching this list filter"*: `selector_value` is the `GET /v1/sites` query
            string (`status`, `product_line`, `group`, `server`, `search`, `org_id`; anything else, such as `ordering` or a
            cursor, is dropped). It is resolved server-side by the very function the list uses, so the job acts on the set
            the screen counted. A canonical filter longer than 200 characters is refused, never truncated — a truncated
            search is a different set of sites. Example: sites.
        footprint_free_eligible (int): How many of the eligible sites are on the Footprint-Free Hosting product line,
            counted over the whole selection. Example: 0.
        footprint_warning (bool): True when the operation installs the same plugin, theme, blueprint or stack on 5 or
            more Footprint-Free sites: an identical install across a network is a footprint. The job still runs (each
            footprint-free item waits a random 0-90 s first); the dashboard warns before the customer confirms. Example:
            False.
        selector_value (str):
        matched (int): How many sites the selection resolves to, **counted over the whole selection**. Example: 12.
        eligible (int): How many of those the operation can actually run on — the number that will be enrolled. Counted
            over the whole selection, never over the listed sample: a truncated count is worse than no count, because it is
            a smaller number that looks authoritative. Example: 6.
        already_set (int): How many of the eligible sites already have what the job sets (a `php_version`,
            `force_https`, `canonical_www` or `country_lock` that would change nothing), counted over the whole selection.
            Always 0 for other operations. Example: 2.
        listed (int): How many rows are in `sites` (capped at 200); `matched` is the real total. Example: 12.
        max_sites (int): How many sites one request may name in an explicit `site_ids` list. It guards the request size
            and does not limit a job (r133). A longer list is a `422`, never a silent truncation. A job covers every site
            its selection matches, however many there are. An org, product-line or group selector has no limit, and
            concurrency paces the work without ever cutting it. Example: 50000.
        confirmation_required (bool):
        confirmation_phrase (None | str): The exact phrase to send as `confirm`; `null` when none is needed. It names
            the act and the number of eligible sites, singular or plural (`DELETE 1 SITE`, `UPDATE WORDPRESS ON 14 SITES`).
            Example: DELETE 2 SITES.
        restore_days (int | None): For `site_delete`, the days each deleted site stays restorable (the live deletion
            grace period, 7 by default); its plan slot is free at once. `null` for every other operation. Example: 7.
        sites (list[BulkJobPreviewSite]):
    """

    operation: BulkOperation
    selector: BulkSelector
    footprint_free_eligible: int
    footprint_warning: bool
    selector_value: str
    matched: int
    eligible: int
    already_set: int
    listed: int
    max_sites: int
    confirmation_required: bool
    confirmation_phrase: None | str
    restore_days: int | None
    sites: list[BulkJobPreviewSite]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        operation = self.operation.value

        selector = self.selector.value

        footprint_free_eligible = self.footprint_free_eligible

        footprint_warning = self.footprint_warning

        selector_value = self.selector_value

        matched = self.matched

        eligible = self.eligible

        already_set = self.already_set

        listed = self.listed

        max_sites = self.max_sites

        confirmation_required = self.confirmation_required

        confirmation_phrase: None | str
        confirmation_phrase = self.confirmation_phrase

        restore_days: int | None
        restore_days = self.restore_days

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "operation": operation,
                "selector": selector,
                "footprint_free_eligible": footprint_free_eligible,
                "footprint_warning": footprint_warning,
                "selector_value": selector_value,
                "matched": matched,
                "eligible": eligible,
                "already_set": already_set,
                "listed": listed,
                "max_sites": max_sites,
                "confirmation_required": confirmation_required,
                "confirmation_phrase": confirmation_phrase,
                "restore_days": restore_days,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_job_preview_site import BulkJobPreviewSite  # noqa: PLC0415

        d = dict(src_dict)
        operation = BulkOperation(d.pop("operation"))

        selector = BulkSelector(d.pop("selector"))

        footprint_free_eligible = d.pop("footprint_free_eligible")

        footprint_warning = d.pop("footprint_warning")

        selector_value = d.pop("selector_value")

        matched = d.pop("matched")

        eligible = d.pop("eligible")

        already_set = d.pop("already_set")

        listed = d.pop("listed")

        max_sites = d.pop("max_sites")

        confirmation_required = d.pop("confirmation_required")

        def _parse_confirmation_phrase(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        confirmation_phrase = _parse_confirmation_phrase(d.pop("confirmation_phrase"))

        def _parse_restore_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        restore_days = _parse_restore_days(d.pop("restore_days"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = BulkJobPreviewSite.from_dict(sites_item_data)

            sites.append(sites_item)

        bulk_job_preview = cls(
            operation=operation,
            selector=selector,
            footprint_free_eligible=footprint_free_eligible,
            footprint_warning=footprint_warning,
            selector_value=selector_value,
            matched=matched,
            eligible=eligible,
            already_set=already_set,
            listed=listed,
            max_sites=max_sites,
            confirmation_required=confirmation_required,
            confirmation_phrase=confirmation_phrase,
            restore_days=restore_days,
            sites=sites,
        )

        bulk_job_preview.additional_properties = d
        return bulk_job_preview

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
