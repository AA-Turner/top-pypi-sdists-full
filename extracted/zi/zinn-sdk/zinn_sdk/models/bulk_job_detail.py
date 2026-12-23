from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_job_status import BulkJobStatus
from ..models.bulk_operation import BulkOperation
from ..models.bulk_selector import BulkSelector
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.bulk_job_counts import BulkJobCounts
    from ..models.bulk_job_item import BulkJobItem
    from ..models.bulk_job_params import BulkJobParams
    from ..models.bulk_job_progress import BulkJobProgress
    from ..models.bulk_job_reason import BulkJobReason


T = TypeVar("T", bound="BulkJobDetail")


@_attrs_define
class BulkJobDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        params (BulkJobParams): The operation's arguments. Which keys are read depends on `operation`: `plugin_install`
            takes `slugs` + `activate`; `plugin_activate`, `plugin_deactivate` and `plugin_remove` take a single `slug`;
            `plugin_update` takes `slugs` and treats an empty list as *"everything with an update waiting"*, which is what a
            bulk update means in practice; `theme_install` takes `slug` + `activate`; `blueprint_apply` takes
            `blueprint_id`; `wp_search_replace` takes `search` + `replace`; `stack_apply`, `core_update` and
            `application_install` take nothing. ⛔ `application_install` deliberately accepts no `admin_email` or title: they
            come from the site's own blueprint and plan, exactly as they do for a single-site provision, because a bulk
            field for them is an account-takeover primitive with a form in front of it.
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
        selector_value (str):
        status (BulkJobStatus): ⛔ `partial` is a real outcome, not a rounding of the other two. A job where 4 of 900
            sites failed is neither a success nor a failure, and reporting it as either is how a bulk action gets believed —
            the number to act on is *which* four. `completed` only when every site got it (a search's "no such file" is an
            answer and counts as done); a site that was skipped or is unsupported makes the job `partial`, and a job where
            no site got it is `failed`. A settled job's status is read from its items by that one rule. `paused` and
            `cancelled` (shown as "Stopped") are the customer's own decision (`pauseBulkJob` / `cancelBulkJob`): a held item
            makes the job `paused`, a cancelled item makes it `cancelled`. Example: partial.
        requested_by (str): Who asked for it.
        note (str):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        settled_at (datetime.datetime | None): When the job finished; `null` while it is still running.
        counts (BulkJobCounts):
        progress (BulkJobProgress): How far along a job is, how fast it is going and how much longer it has.

            ⛔⛔ **Every estimate here is nullable, and a `null` must never be rendered as `0`.** `rate_per_minute: 0` says
            the run has stalled; `null` says no rate has been established yet. They are opposite operational facts, and a
            client that coalesces one into the other has replaced "I cannot tell you" with a confident wrong answer — the
            reassuring member of an ambiguous pair, which is the direction that gets acted on by doing nothing.

            ⭐ The clock runs from the moment the **first item settled**, not from `created_at`. A job waits in Temporal's
            queue for however long the workers are busy, and folding that wait into the rate makes every job look slow at
            first and then impossibly fast — an estimate that walks backwards.
        waiting_for_slot (bool): `true` while the job is accepted but has not started because the organization's other
            jobs hold both of its concurrent-job slots. It starts by itself.
        reasons (list[BulkJobReason]): Why the sites that did not get it did not: one entry per (outcome, machine code),
            most sites first. Empty when every site got it. The screen renders `error_code` through its own catalogue; no
            vendor text crosses here.
        items (list[BulkJobItem]):
        delete_refusal (None | str): For a `find_file` job: the refusal key (e.g. `refusal.bulk.fileProtected`) a
            `delete_file` of the same path would get, so a report never offers a delete the engine will refuse. `null` when
            the delete is allowed, and for every other operation.
        run_at (datetime.datetime | None | Unset): When a scheduled (`pending`) job will start; null for one that
            started at once.
        undo_of (None | Unset | UUID): Set on a job that is the Undo of another job.
        undone_by (None | Unset | UUID): The Undo job that already reversed this job, else `null`.
        undoable_count (int | Unset): How many sites "Undo this job" would put back (succeeded, with a recorded previous
            value). `0` while the job runs, once undone, or for an operation that keeps no previous value.
    """

    id: UUID
    org_id: UUID
    operation: BulkOperation
    params: BulkJobParams
    selector: BulkSelector
    selector_value: str
    status: BulkJobStatus
    requested_by: str
    note: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    settled_at: datetime.datetime | None
    counts: BulkJobCounts
    progress: BulkJobProgress
    waiting_for_slot: bool
    reasons: list[BulkJobReason]
    items: list[BulkJobItem]
    delete_refusal: None | str
    run_at: datetime.datetime | None | Unset = UNSET
    undo_of: None | Unset | UUID = UNSET
    undone_by: None | Unset | UUID = UNSET
    undoable_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        operation = self.operation.value

        params = self.params.to_dict()

        selector = self.selector.value

        selector_value = self.selector_value

        status = self.status.value

        requested_by = self.requested_by

        note = self.note

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        settled_at: None | str
        if isinstance(self.settled_at, datetime.datetime):
            settled_at = self.settled_at.isoformat()
        else:
            settled_at = self.settled_at

        counts = self.counts.to_dict()

        progress = self.progress.to_dict()

        waiting_for_slot = self.waiting_for_slot

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()
            reasons.append(reasons_item)

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        delete_refusal: None | str
        delete_refusal = self.delete_refusal

        run_at: None | str | Unset
        if isinstance(self.run_at, Unset):
            run_at = UNSET
        elif isinstance(self.run_at, datetime.datetime):
            run_at = self.run_at.isoformat()
        else:
            run_at = self.run_at

        undo_of: None | str | Unset
        if isinstance(self.undo_of, Unset):
            undo_of = UNSET
        elif isinstance(self.undo_of, UUID):
            undo_of = str(self.undo_of)
        else:
            undo_of = self.undo_of

        undone_by: None | str | Unset
        if isinstance(self.undone_by, Unset):
            undone_by = UNSET
        elif isinstance(self.undone_by, UUID):
            undone_by = str(self.undone_by)
        else:
            undone_by = self.undone_by

        undoable_count = self.undoable_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "operation": operation,
                "params": params,
                "selector": selector,
                "selector_value": selector_value,
                "status": status,
                "requested_by": requested_by,
                "note": note,
                "created_at": created_at,
                "updated_at": updated_at,
                "settled_at": settled_at,
                "counts": counts,
                "progress": progress,
                "waiting_for_slot": waiting_for_slot,
                "reasons": reasons,
                "items": items,
                "delete_refusal": delete_refusal,
            }
        )
        if run_at is not UNSET:
            field_dict["run_at"] = run_at
        if undo_of is not UNSET:
            field_dict["undo_of"] = undo_of
        if undone_by is not UNSET:
            field_dict["undone_by"] = undone_by
        if undoable_count is not UNSET:
            field_dict["undoable_count"] = undoable_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_job_counts import BulkJobCounts  # noqa: PLC0415
        from ..models.bulk_job_item import BulkJobItem  # noqa: PLC0415
        from ..models.bulk_job_params import BulkJobParams  # noqa: PLC0415
        from ..models.bulk_job_progress import BulkJobProgress  # noqa: PLC0415
        from ..models.bulk_job_reason import BulkJobReason  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        operation = BulkOperation(d.pop("operation"))

        params = BulkJobParams.from_dict(d.pop("params"))

        selector = BulkSelector(d.pop("selector"))

        selector_value = d.pop("selector_value")

        status = BulkJobStatus(d.pop("status"))

        requested_by = d.pop("requested_by")

        note = d.pop("note")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        def _parse_settled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                settled_at_type_0 = datetime.datetime.fromisoformat(data)

                return settled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        settled_at = _parse_settled_at(d.pop("settled_at"))

        counts = BulkJobCounts.from_dict(d.pop("counts"))

        progress = BulkJobProgress.from_dict(d.pop("progress"))

        waiting_for_slot = d.pop("waiting_for_slot")

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = BulkJobReason.from_dict(reasons_item_data)

            reasons.append(reasons_item)

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = BulkJobItem.from_dict(items_item_data)

            items.append(items_item)

        def _parse_delete_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        delete_refusal = _parse_delete_refusal(d.pop("delete_refusal"))

        def _parse_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                run_at_type_0 = datetime.datetime.fromisoformat(data)

                return run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        run_at = _parse_run_at(d.pop("run_at", UNSET))

        def _parse_undo_of(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_of_type_0 = UUID(data)

                return undo_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        undo_of = _parse_undo_of(d.pop("undo_of", UNSET))

        def _parse_undone_by(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undone_by_type_0 = UUID(data)

                return undone_by_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        undone_by = _parse_undone_by(d.pop("undone_by", UNSET))

        undoable_count = d.pop("undoable_count", UNSET)

        bulk_job_detail = cls(
            id=id,
            org_id=org_id,
            operation=operation,
            params=params,
            selector=selector,
            selector_value=selector_value,
            status=status,
            requested_by=requested_by,
            note=note,
            created_at=created_at,
            updated_at=updated_at,
            settled_at=settled_at,
            counts=counts,
            progress=progress,
            waiting_for_slot=waiting_for_slot,
            reasons=reasons,
            items=items,
            delete_refusal=delete_refusal,
            run_at=run_at,
            undo_of=undo_of,
            undone_by=undone_by,
            undoable_count=undoable_count,
        )

        bulk_job_detail.additional_properties = d
        return bulk_job_detail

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
